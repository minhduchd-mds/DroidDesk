package com.droiddesk.workspace

import android.app.Activity
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PixelFormat
import android.graphics.Rect
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.PointerIcon
import android.view.View
import android.view.WindowManager
import android.widget.FrameLayout
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicReference
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** Một cửa sổ ứng dụng Android đang mở trên màn hình Desktop. */
/** [bounds] là kích thước NHÌN THẤY; [corner] = bán kính bo góc MIUI vẽ quanh cửa sổ (px, 0 nếu không có). */
internal data class AppTask(val id: Int, val bounds: Rect, val mode: Int, val visible: Boolean, val pkg: String, val corner: Int = 0) {
    /** Cửa sổ đã giấu phần bo trên ra sau thanh tiêu đề: [bounds] chỉ còn phần nằm dưới thanh. */
    fun tucked() = copy(bounds = Rect(bounds.left, bounds.top + corner, bounds.right, bounds.bottom))
}

/** Kênh tới WmHelper (chạy bằng quyền shell, do DroidDesk trên máy tính khởi động). */
internal interface WmLink { fun request(line: String): List<String>; fun close() }

/**
 * Kênh tới WmHelper qua hàng đợi trong tiến trình: WmHelper (uid shell) hỏi lệnh qua ContentProvider.
 * Không dùng socket: trên điện thoại thật SELinux chặn ứng dụng nối tới tiến trình shell.
 */
internal class ProviderWmLink(private val queue: WmQueue = WmQueue.shared) : WmLink {
    override fun request(line: String): List<String> = queue.request(line)
    override fun close() = Unit
}

/**
 * Khung DroidDesk cho cửa sổ ứng dụng Android: một thanh tiêu đề nổi ngay trên mỗi cửa sổ,
 * kéo để di chuyển, nhấn đúp để phóng to, nút Thu nhỏ / Phóng to / Đóng — giống cửa sổ Ứng dụng, Tập tin, Cài đặt.
 * Android (nhất là MIUI) không vẽ thanh kéo được cho ứng dụng trên màn hình máy tính, nên DroidDesk tự vẽ.
 */
internal class AppFrames(
    private val act: Activity,
    private val displayId: Int,
    private val windowsStyle: () -> Boolean,
    private val dark: () -> Boolean,
    private val workArea: () -> Rect,
    private val onTasks: (List<AppTask>) -> Unit,
    private val note: (String) -> Unit,
    private val link: WmLink = ProviderWmLink(),
    private val io: ExecutorService = Executors.newSingleThreadExecutor(),
    /** Công tắc "Kéo giãn cửa sổ ứng dụng" trong Cài đặt › Hiển thị. */
    private val resizable: () -> Boolean = { true },
    private val guide: GuideLayer? = null,
    /** Một cửa sổ ứng dụng vừa được đưa lên trước: cửa sổ DroidDesk đang nổi phải lùi xuống. */
    private val onRaise: () -> Unit = {},
) {
    private val main = Handler(Looper.getMainLooper())
    private val bars = LinkedHashMap<Int, FrameLayout>()
    private val saved = HashMap<Int, Rect>()
    private val nudged = HashSet<Int>()
    /** Mỗi cửa sổ: 4 dải kéo dãn (trên, dưới, trái, phải) + 2 miếng lấp góc trên. */
    private val edges = HashMap<Int, List<View>>()
    private val pendingMove = AtomicReference<Pair<Int, Rect>?>(null)
    private var dragging = -1
    /** Cửa sổ đang được kéo đi: thanh tiêu đề tạm mang luôn hai miếng lấp góc, 6 cửa sổ phụ còn lại ẩn, nên mỗi bước chỉ dời một cửa sổ. */
    private var gliding = -1
    private val pendingLayout = AtomicReference<Pair<Int, Rect>?>(null)
    private var running = false
    private var lastTap = 0L
    var tasks: List<AppTask> = emptyList(); private set
    /** true khi đã nói chuyện được với bộ điều khiển trên điện thoại. */
    var connected = false; private set
    private var warned = false
    private var lockNoted = false
    private val wm: WindowManager by lazy {
        val ctx: Context = if (Build.VERSION.SDK_INT >= 30) act.createWindowContext(WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, null) else act
        ctx.getSystemService(WindowManager::class.java)
    }
    private fun dp(n: Int) = Ui.dp(act, n)
    /** Thanh tiêu đề phải cao ít nhất bằng phần bo mà nó che. */
    private val barH get() = maxOf(dp(MX.header(windowsStyle())), if (tucked.isEmpty()) 0 else cornerPx)
    private var cornerPx = 0
    /** Cửa sổ đã giấu được phần bo trên; không hỗ trợ thì nằm trong [plain] và dùng miếng lấp góc. */
    private val tucked: MutableSet<Int> = java.util.Collections.synchronizedSet(HashSet())
    private val plain = HashSet<Int>()

    private val poll = object : Runnable {
        override fun run() {
            if (!running) return
            refresh()
            main.postDelayed(this, 700)
        }
    }

    private fun refresh() {
        if (dragging >= 0 || !running || io.isShutdown) return
        io.execute {
            val result = runCatching { parse(link.request("list $displayId")) }
            main.post { if (running && dragging < 0) result.onSuccess { connected = true; apply(it) }.onFailure { connected = false; if (bars.isNotEmpty()) apply(emptyList()) } }
        }
    }

    fun start() { if (running) return; running = true; main.post(poll) }
    fun stop() {
        running = false; main.removeCallbacks(poll)
        bars.values.toList().forEach { removeBar(it) }; bars.clear()
        edges.values.flatten().forEach { removeBar(it) }; edges.clear()
        io.execute { link.close() }; io.shutdown()
    }

    /** Ứng dụng của gói này đang có cửa sổ? Trả về cửa sổ trên cùng. */
    fun taskFor(pkg: String): AppTask? = open.firstOrNull { it.pkg == pkg }
    /** Mọi cửa sổ ứng dụng đang mở, kể cả đang thu nhỏ. */
    var open: List<AppTask> = emptyList(); private set
    private val wanted = HashMap<String, Rect>()
    /** Cỡ mong muốn khi vừa mở. MIUI thu nhỏ cửa sổ lúc vẽ nên phải đặt lại theo kích thước nhìn thấy. */
    fun want(pkg: String, bounds: Rect) { wanted[pkg] = Rect(bounds) }
    fun focus(task: AppTask) { onRaise(); send("focus $displayId ${task.id}") }
    /** Cho test: thanh tiêu đề của một cửa sổ. */
    internal fun chromeFor(id: Int): View? = bars[id]?.getChildAt(0)
    fun minimizeAll() = tasks.forEach { send("min $displayId ${it.id}", NO_MIN) }

    internal fun parse(lines: List<String>): List<AppTask> = lines.mapNotNull { l ->
        val p = l.split(' ')
        if (p.size < 9 || p[0] != "task") return@mapNotNull null
        val n = p.subList(1, 8).map { it.toIntOrNull() ?: return@mapNotNull null }
        AppTask(n[0], Rect(n[1], n[2], n[3], n[4]), n[5], n[6] == 1, p[8], p.getOrNull(9)?.toIntOrNull()?.coerceIn(0, 200) ?: 0)
    }

    /** Đồng bộ thanh tiêu đề với danh sách cửa sổ (trên cùng trước). */
    internal fun apply(raw: List<AppTask>) {
        cornerPx = raw.maxOfOrNull { it.corner } ?: 0
        tucked.retainAll(raw.map { it.id }.toSet()); plain.retainAll(raw.map { it.id }.toSet())
        raw.filter { it.mode == 5 && it.corner > 0 && it.pkg != act.packageName && it.id !in tucked && it.id !in plain }.forEach { askTuck(it.id) }
        val list = raw.map { if (it.id in tucked) it.tucked() else it }
        val windowsApps = list.filter { it.mode == 5 && it.visible && it.pkg != act.packageName && it.bounds.width() > 0 }
        tasks = windowsApps
        open = list.filter { it.mode == 5 && it.pkg != act.packageName }
        onTasks(open)
        if (!Settings.canDrawOverlays(act)) {
            if (windowsApps.isNotEmpty() && !warned) { warned = true; note("Chưa có quyền hiện thanh tiêu đề trên ứng dụng. Bấm \"Bật đa nhiệm\" trong Cài đặt › Hiển thị để cấp lại.") }
            return
        }
        val locked = act.getSystemService(android.app.KeyguardManager::class.java)?.isKeyguardLocked == true
        if (locked && !lockNoted && windowsApps.isNotEmpty()) note("Điện thoại đang khóa nên thanh tiêu đề bị ẩn. Mở khóa điện thoại để dùng tiếp.")
        lockNoted = locked && windowsApps.isNotEmpty()
        bars.keys.filter { id -> windowsApps.none { it.id == id } }.forEach { id ->
            bars.remove(id)?.let { removeBar(it) }; edges.remove(id)?.forEach { removeBar(it) }; saved.remove(id)
        }
        windowsApps.forEachIndexed { i, t ->
            val barRect = Rect(t.bounds.left, t.bounds.top - barH, t.bounds.right, t.bounds.top)
            // Cửa sổ nằm trên (kể cả thanh tiêu đề của nó): phần khung của cửa sổ dưới bị che thì ẩn, để không chặn chạm.
            val above = windowsApps.take(i).map { Rect(it.bounds.left, it.bounds.top - barH, it.bounds.right, it.bounds.bottom) }
            val covered = above.any { Rect.intersects(it, barRect) }
            val bar = bars[t.id] ?: addBar(t)
            val active = i == 0
            if (bar.tag != "${t.pkg}|$active|${windowsStyle()}|${dark()}") rebuild(bar, t, active)
            bar.visibility = if (covered) View.GONE else View.VISIBLE
            val e = edges[t.id] ?: addEdges(t)
            val fill = DeskPalette(dark()).barEdge(active)
            e.subList(4, 6).forEach { (it as CornerFill).color = fill }
            if (dragging != t.id) layout(t.id, t.bounds, t.corner)
            e.take(4).forEach { v ->
                val lp = v.layoutParams as WindowManager.LayoutParams
                val r = Rect(lp.x, lp.y, lp.x + lp.width, lp.y + lp.height)
                v.visibility = if (!resizable() || above.any { Rect.intersects(it, r) }) View.GONE else View.VISIBLE
            }
            e.subList(4, 6).forEach { it.visibility = if (covered || t.corner <= 0 || t.id in tucked) View.GONE else View.VISIBLE }
            e.subList(6, 8).forEach { v -> val lp = v.layoutParams as WindowManager.LayoutParams; v.visibility = if (t.corner <= 0 || above.any { Rect.intersects(it, Rect(lp.x, lp.y, lp.x + lp.width, lp.y + lp.height)) }) View.GONE else View.VISIBLE }
            // Cửa sổ mở sát mép trên (vd top=82 < thanh 88) -> thanh bị khuất: đẩy cửa sổ xuống một lần cho đủ chỗ.
            if (dragging != t.id && nudged.add(t.id)) {
                val fit = clampRect(wanted.remove(t.pkg) ?: t.bounds)
                if (fit != t.bounds) moveTo(t.id, fit)
            }
        }
        nudged.retainAll(windowsApps.map { it.id }.toSet())
    }

    /** Xin ứng dụng chừa chỗ cho thanh tiêu đề để giấu phần bo. Trả lời xong mới đổi cách vẽ. */
    private fun askTuck(id: Int) {
        plain += id   // trong lúc chờ: vẽ như cửa sổ thường, không hỏi lại
        if (io.isShutdown) return
        io.execute {
            val ok = runCatching { link.request("tuck $displayId $id") }.isSuccess
            main.post { if (ok && running) { plain -= id; tucked += id; nudged -= id; bars[id]?.tag = null; refresh() } }
        }
    }

    private fun addBar(t: AppTask): FrameLayout {
        val bar = FrameLayout(act)
        val lp = WindowManager.LayoutParams(t.bounds.width(), barH, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT).apply { gravity = Gravity.TOP or Gravity.START; title = "DroidDesk frame ${t.id}" }
        bar.layoutParams = lp
        runCatching { wm.addView(bar, lp) }.onFailure { note("Không hiện được thanh tiêu đề: ${it.javaClass.simpleName}") }
        bars[t.id] = bar
        return bar
    }

    private fun removeBar(bar: View) { runCatching { wm.removeView(bar) } }

    private fun overlay(w: Int, h: Int, title: String) = WindowManager.LayoutParams(w, h, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
        WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
        PixelFormat.TRANSLUCENT).apply { gravity = Gravity.TOP or Gravity.START; this.title = title }

    /** 4 dải kéo dãn trong suốt nằm ngoài mép cửa sổ + 2 miếng lấp góc trên (MIUI bo góc cửa sổ, thanh tiêu đề thì vuông đáy). */
    private fun addEdges(t: AppTask): List<View> {
        // Miếng lấp góc nhận chạm như thanh tiêu đề: cửa sổ nổi không nhận chạm bị Android ép mờ 80%, lộ khe xám ở góc.
        val views = WindowResize.SIDES.map { side -> EdgeStrip(act, side, dp(EDGE_CORNER)).also { resize(it, t.id) { e -> it.edgesAt(e.x, e.y) }; guide?.watch(it) } } +
            listOf(CornerFill(act, left = true), CornerFill(act, left = false)).onEach { drag(it, t.id) } +
            // Góc dưới: MIUI bo rất to; tô thêm bằng màu đen của dải dưới cùng để còn bo nhỏ như cửa sổ DroidDesk.
            listOf(CornerFill(act, left = true, round = dp(MX.R_WIN_MAC)), CornerFill(act, left = false, round = dp(MX.R_WIN_MAC))).onEachIndexed { i, v ->
                v.color = Color.BLACK; resize(v, t.id) { _ -> WindowResize.BOTTOM or if (i == 0) WindowResize.LEFT else WindowResize.RIGHT } }
        views.forEachIndexed { i, v ->
            val lp = overlay(1, 1, "DroidDesk ${if (i < 4) "edge" else "corner"} ${t.id}")
            v.layoutParams = lp
            runCatching { wm.addView(v, lp) }
        }
        edges[t.id] = views
        return views
    }

    private fun put(v: View, x: Int, y: Int, w: Int, h: Int) {
        val lp = v.layoutParams as? WindowManager.LayoutParams ?: return
        if (lp.x == x && lp.y == y && lp.width == w && lp.height == h) return
        lp.x = x; lp.y = y; lp.width = maxOf(w, 1); lp.height = maxOf(h, 1)
        runCatching { wm.updateViewLayout(v, lp) }
    }

    /** Đặt thanh tiêu đề, dải kéo dãn và miếng lấp góc theo cửa sổ [r] (kích thước nhìn thấy). */
    private fun layout(id: Int, r: Rect, corner: Int) {
        bars[id]?.let { place(it, r, if (gliding == id && id !in tucked) corner else 0) }
        val e = edges[id] ?: return
        val round = minOf(corner, r.width() / 2, r.height() / 2)
        put(e[6], r.left, r.bottom - round, round, round); put(e[7], r.right - round, r.bottom - round, round, round)
        if (gliding == id) return
        val win = intArrayOf(r.left, r.top, r.right, r.bottom)
        WindowResize.strips(win, barH, dp(EDGE)).forEachIndexed { i, s -> put(e[i], s[0], s[1], s[2] - s[0], s[3] - s[1]) }
        val c = minOf(corner, r.width() / 2, r.height() / 2)
        put(e[4], r.left, r.top, c, c)
        put(e[5], r.right - c, r.top, c, c)
    }

    /** Kéo dải ở mép / góc để đổi cỡ cửa sổ (Figma C7): khung nét đứt đi theo chuột, thả ra ứng dụng mới đổi cỡ. */
    private fun resize(strip: View, id: Int, side: (MotionEvent) -> Int) {
        var sx = 0f; var sy = 0f; var start = IntArray(4); var which = 0; var last: Rect? = null
        strip.setOnTouchListener { _, e ->
            val t = tasks.firstOrNull { it.id == id } ?: return@setOnTouchListener false
            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    dragging = id; sx = e.rawX; sy = e.rawY
                    start = intArrayOf(t.bounds.left, t.bounds.top, t.bounds.right, t.bounds.bottom)
                    which = side(e); last = null
                    onRaise(); send("focus $displayId $id")
                }
                MotionEvent.ACTION_MOVE -> {
                    val a = workArea()
                    val n = WindowResize.apply(start, which, (e.rawX - sx).toInt(), (e.rawY - sy).toInt(),
                        dp(MIN_W), dp(MIN_H), intArrayOf(a.left, a.top, a.right, a.bottom), barH)
                    last = Rect(n[0], n[1], n[2], n[3])
                    guide?.drag(Rect(n[0], n[1] - barH, n[2], n[3]), e.rawX, e.rawY, which)
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    dragging = -1; guide?.hide()
                    val r = last
                    if (r != null && e.actionMasked == MotionEvent.ACTION_UP) { saved.remove(id); moveTo(id, r) }
                }
            }
            true
        }
    }

    private fun rebuild(bar: FrameLayout, t: AppTask, active: Boolean) {
        bar.removeAllViews()
        val windows = windowsStyle()
        val pal = DeskPalette(dark())
        val label = runCatching { act.packageManager.getApplicationLabel(act.packageManager.getApplicationInfo(t.pkg, 0)).toString() }.getOrDefault(t.pkg)
        val icon = runCatching { act.packageManager.getApplicationIcon(t.pkg) }.getOrNull()
        val chrome = windowChrome(act, windows, pal, label, icon, active,
            onClose = { send("close $displayId ${t.id}") },
            onMin = { send("min $displayId ${t.id}", NO_MIN) },
            onMax = { toggleMax(t.id) })
        chrome.background = pal.bar(act, MX.windowRadius(windows), active)
        chrome.contentDescription = label
        drag(chrome, t.id)
        bar.addView(chrome, FrameLayout.LayoutParams(-1, barH))
        if (t.corner > 0 && t.id !in tucked) for (left in listOf(true, false)) bar.addView(CornerFill(act, left).apply { color = pal.barEdge(active); visibility = if (gliding == t.id) View.VISIBLE else View.GONE },
            FrameLayout.LayoutParams(t.corner, t.corner, if (left) Gravity.START else Gravity.END).apply { topMargin = barH })
        bar.tag = "${t.pkg}|$active|$windows|${dark()}"
    }

    private fun place(bar: FrameLayout, b: Rect, extra: Int) {
        val lp = bar.layoutParams as? WindowManager.LayoutParams ?: return
        val y = b.top - barH
        if (lp.x == b.left && lp.y == y && lp.width == b.width() && lp.height == barH + extra) return
        lp.x = b.left; lp.y = y; lp.width = b.width(); lp.height = barH + extra
        runCatching { wm.updateViewLayout(bar, lp) }
    }

    private fun glide(id: Int, on: Boolean) {
        if (on == (gliding == id)) return
        gliding = if (on) id else -1
        bars[id]?.let { bar -> for (i in 1 until bar.childCount) bar.getChildAt(i).visibility = if (on) View.VISIBLE else View.GONE }
        val t = tasks.firstOrNull { it.id == id } ?: return
        if (!on) layout(id, t.bounds, t.corner)
        edges[id]?.take(6)?.forEachIndexed { i, v -> v.visibility = if (on || (i < 4 && !resizable()) || (i >= 4 && (t.corner <= 0 || id in tucked))) View.GONE else View.VISIBLE }
    }

    /** Giới hạn: thanh tiêu đề luôn nằm trong vùng làm việc, chừa ít nhất 96dp để kéo lại. */
    internal fun clampRect(r: Rect): Rect {
        val area = workArea(); val keep = dp(96)
        val dx = when { r.right < area.left + keep -> area.left + keep - r.right; r.left > area.right - keep -> area.right - keep - r.left; else -> 0 }
        val minTop = area.top + barH
        val dy = when { r.top < minTop -> minTop - r.top; r.top > area.bottom - dp(MX.S6) -> area.bottom - dp(MX.S6) - r.top; else -> 0 }
        return Rect(r).apply { offset(dx, dy) }
    }

    private fun drag(chrome: View, id: Int) {
        var sx = 0f; var sy = 0f; var start = Rect(); var moved = false
        chrome.setOnTouchListener { _, e ->
            val t = tasks.firstOrNull { it.id == id } ?: return@setOnTouchListener false
            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> { dragging = id; sx = e.rawX; sy = e.rawY; start = Rect(t.bounds); moved = false; onRaise(); send("focus $displayId $id") }
                MotionEvent.ACTION_MOVE -> {
                    val dx = (e.rawX - sx).toInt(); val dy = (e.rawY - sy).toInt()
                    if (!moved && abs(dx) < dp(MX.S1) && abs(dy) < dp(MX.S1)) return@setOnTouchListener true
                    moved = true; glide(id, true)
                    moveTo(id, clampRect(Rect(start).apply { offset(dx, dy) }))
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    dragging = -1; glide(id, false)
                    if (!moved && e.actionMasked == MotionEvent.ACTION_UP) {
                        if (e.eventTime - lastTap < 400) toggleMax(id)
                        lastTap = e.eventTime
                    }
                }
            }
            true
        }
    }

    /**
     * Gộp các lệnh di chuyển: chỉ gửi vị trí mới nhất, không xếp hàng. Thanh tiêu đề chỉ dời sau khi ứng dụng đã dời,
     * để hai phần đi cùng nhau như một cửa sổ (trước đây thanh chạy trước, ứng dụng giật theo sau).
     */
    private fun moveTo(id: Int, r: Rect) {
        tasks = tasks.map { if (it.id == id) it.copy(bounds = Rect(r)) else it }
        if (io.isShutdown || pendingMove.getAndSet(id to Rect(r)) != null) return
        io.execute {
            val (tid, rect) = pendingMove.getAndSet(null) ?: return@execute
            // Gửi kích thước thật của ứng dụng, gồm cả phần nấp sau thanh tiêu đề.
            val hidden = if (tid in tucked) tasks.firstOrNull { it.id == tid }?.corner ?: 0 else 0
            val ok = runCatching { link.request("move $displayId $tid ${rect.left} ${rect.top - hidden} ${rect.right} ${rect.bottom}") }.isSuccess
            // Chỉ giữ vị trí mới nhất: luồng giao diện bận thì bỏ qua bước cũ, thanh tiêu đề không tụt lại phía sau.
            if (ok && pendingLayout.getAndSet(tid to rect) == null) main.post {
                val (i, r) = pendingLayout.getAndSet(null) ?: return@post
                if (running) layout(i, r, tasks.firstOrNull { it.id == i }?.corner ?: 0)
            }
        }
    }

    internal fun toggleMax(id: Int) {
        val t = tasks.firstOrNull { it.id == id } ?: return
        val before = saved.remove(id)
        val target = if (before != null) before else { saved[id] = Rect(t.bounds); val a = workArea(); Rect(a.left, a.top + barH, a.right, a.bottom) }
        moveTo(id, target)
    }

    private companion object {
        const val NO_MIN = "Máy này chưa cho thu nhỏ cửa sổ ứng dụng."
        const val EDGE = 12         // dp, độ dày dải kéo dãn (nằm ngoài cửa sổ)
        const val EDGE_CORNER = 24  // dp, hai đầu dải = vùng kéo góc
        const val MIN_W = 200       // dp, cửa sổ nhỏ nhất khi kéo dãn
        const val MIN_H = 140
    }

    private fun send(line: String, failure: String? = null) {
        if (io.isShutdown) return
        io.execute {
            val ok = runCatching { link.request(line) }.isSuccess
            if (!ok) main.post { note(failure ?: "Chưa điều khiển được cửa sổ. Mở Desktop từ DroidDesk trên máy tính (bản 0.22+).") }
            else main.post { refresh() }
        }
    }
}

/** Dải trong suốt ở một mép cửa sổ ứng dụng: kéo để đổi cỡ; hai đầu dải là góc. Con trỏ chuột đổi theo hướng kéo. */
internal class EdgeStrip(c: Context, private val side: Int, private val corner: Int) : View(c) {
    init { importantForAccessibility = IMPORTANT_FOR_ACCESSIBILITY_NO }

    fun edgesAt(x: Float, y: Float): Int {
        val vertical = side == WindowResize.LEFT || side == WindowResize.RIGHT
        return WindowResize.edgesAt(side, (if (vertical) y else x).toInt(), if (vertical) height else width, corner)
    }

    override fun onResolvePointerIcon(event: MotionEvent, pointerIndex: Int): PointerIcon {
        val e = edgesAt(event.getX(pointerIndex), event.getY(pointerIndex))
        val type = when (e) {
            WindowResize.LEFT, WindowResize.RIGHT -> PointerIcon.TYPE_HORIZONTAL_DOUBLE_ARROW
            WindowResize.TOP, WindowResize.BOTTOM -> PointerIcon.TYPE_VERTICAL_DOUBLE_ARROW
            WindowResize.TOP or WindowResize.LEFT, WindowResize.BOTTOM or WindowResize.RIGHT -> PointerIcon.TYPE_TOP_LEFT_DIAGONAL_DOUBLE_ARROW
            else -> PointerIcon.TYPE_TOP_RIGHT_DIAGONAL_DOUBLE_ARROW
        }
        return PointerIcon.getSystemIcon(context, type)
    }
}

/**
 * Lấp khe ở góc trên giữa thanh tiêu đề (đáy vuông) và cửa sổ MIUI (bo góc): vẽ phần hình vuông nằm ngoài cung tròn
 * bằng màu đáy thanh tiêu đề. Chỉ phủ chỗ MIUI đã cắt bỏ nên không che nội dung ứng dụng.
 * [round] > 0: góc DƯỚI, tô phần bị cắt nhưng chừa lại góc bo nhỏ bán kính [round].
 */
internal class CornerFill(c: Context, private val left: Boolean, private val round: Int = 0) : View(c) {
    var color: Int = 0
        set(v) { if (field != v) { field = v; invalidate() } }
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val path = Path()

    init { importantForAccessibility = IMPORTANT_FOR_ACCESSIBILITY_NO }

    override fun onDraw(canvas: Canvas) {
        val r = minOf(width, height).toFloat()
        if (r <= 0f) return
        val q = round.toFloat().coerceAtMost(r)
        val square = Path().apply {
            if (round <= 0) addRect(0f, 0f, r, r, Path.Direction.CW)
            else addRoundRect(0f, 0f, r, r, if (left) floatArrayOf(0f, 0f, 0f, 0f, 0f, 0f, q, q) else floatArrayOf(0f, 0f, 0f, 0f, q, q, 0f, 0f), Path.Direction.CW)
        }
        val circle = Path().apply { addCircle(if (left) r else 0f, if (round > 0) 0f else r, r, Path.Direction.CW) }
        path.reset(); path.op(square, circle, Path.Op.DIFFERENCE)
        paint.color = color
        canvas.drawPath(path, paint)
    }
}
