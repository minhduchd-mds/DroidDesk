package com.droiddesk.workspace

import android.app.Activity
import android.content.Context
import android.graphics.PixelFormat
import android.graphics.Rect
import android.net.LocalSocket
import android.net.LocalSocketAddress
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.FrameLayout
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.PrintWriter
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicReference
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** Một cửa sổ ứng dụng Android đang mở trên màn hình Desktop. */
internal data class AppTask(val id: Int, val bounds: Rect, val mode: Int, val visible: Boolean, val pkg: String)

/** Kênh tới WmHelper (chạy bằng quyền shell, do DroidDesk trên máy tính khởi động). */
internal interface WmLink { fun request(line: String): List<String>; fun close() }

internal class SocketWmLink : WmLink {
    private var socket: LocalSocket? = null
    private var reader: BufferedReader? = null
    private var writer: PrintWriter? = null

    @Synchronized override fun request(line: String): List<String> {
        repeat(2) { attempt ->
            try {
                if (socket == null) open()
                writer!!.println(line)
                val out = mutableListOf<String>()
                while (true) {
                    val l = reader!!.readLine() ?: throw java.io.IOException("closed")
                    if (l == "ok") return out
                    if (l.startsWith("err")) throw IllegalStateException(l)
                    out += l
                }
            } catch (e: java.io.IOException) { close(); if (attempt == 1) throw e }
        }
        throw java.io.IOException("unreachable")
    }

    private fun open() {
        val s = LocalSocket()
        s.connect(LocalSocketAddress(WmHelper.SOCKET, LocalSocketAddress.Namespace.ABSTRACT))
        s.soTimeout = 2000
        // Chỉ tin bộ điều khiển chạy bằng uid shell (2000) do máy tính khởi động, không tin ứng dụng khác giữ tên socket.
        val uid = runCatching { s.peerCredentials.uid }.getOrDefault(-1)
        if (uid != 2000 && uid != 0) { runCatching { s.close() }; throw java.io.IOException("untrusted helper uid $uid") }
        socket = s; reader = BufferedReader(InputStreamReader(s.inputStream)); writer = PrintWriter(s.outputStream, true)
    }

    @Synchronized override fun close() { runCatching { socket?.close() }; socket = null; reader = null; writer = null }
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
    private val link: WmLink = SocketWmLink(),
    private val io: ExecutorService = Executors.newSingleThreadExecutor(),
) {
    private val main = Handler(Looper.getMainLooper())
    private val bars = LinkedHashMap<Int, FrameLayout>()
    private val saved = HashMap<Int, Rect>()
    private val pendingMove = AtomicReference<Pair<Int, Rect>?>(null)
    private var dragging = -1
    private var running = false
    private var lastTap = 0L
    var tasks: List<AppTask> = emptyList(); private set
    /** true khi đã nói chuyện được với bộ điều khiển trên điện thoại. */
    var connected = false; private set
    private var warned = false
    private val wm: WindowManager by lazy {
        val ctx: Context = if (Build.VERSION.SDK_INT >= 30) act.createWindowContext(WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, null) else act
        ctx.getSystemService(WindowManager::class.java)
    }
    private fun dp(n: Int) = Ui.dp(act, n)
    private val barH get() = dp(MX.header(windowsStyle()))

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
        io.execute { link.close() }; io.shutdown()
    }

    /** Ứng dụng của gói này đang có cửa sổ? Trả về cửa sổ trên cùng. */
    fun taskFor(pkg: String): AppTask? = tasks.firstOrNull { it.pkg == pkg }
    fun focus(task: AppTask) = send("focus $displayId ${task.id}")
    /** Cho test: thanh tiêu đề của một cửa sổ. */
    internal fun chromeFor(id: Int): View? = bars[id]?.getChildAt(0)
    fun minimizeAll() = tasks.forEach { send("min $displayId ${it.id}") }

    internal fun parse(lines: List<String>): List<AppTask> = lines.mapNotNull { l ->
        val p = l.split(' ')
        if (p.size < 9 || p[0] != "task") return@mapNotNull null
        val n = p.subList(1, 8).map { it.toIntOrNull() ?: return@mapNotNull null }
        AppTask(n[0], Rect(n[1], n[2], n[3], n[4]), n[5], n[6] == 1, p[8])
    }

    /** Đồng bộ thanh tiêu đề với danh sách cửa sổ (trên cùng trước). */
    internal fun apply(list: List<AppTask>) {
        val windowsApps = list.filter { it.mode == 5 && it.visible && it.pkg != act.packageName && it.bounds.width() > 0 }
        tasks = windowsApps
        onTasks(windowsApps)
        if (!Settings.canDrawOverlays(act)) {
            if (windowsApps.isNotEmpty() && !warned) { warned = true; note("Chưa có quyền hiện thanh tiêu đề trên ứng dụng. Bấm \"Bật đa nhiệm\" trong Cài đặt › Hiển thị để cấp lại.") }
            return
        }
        bars.keys.filter { id -> windowsApps.none { it.id == id } }.forEach { id -> bars.remove(id)?.let { removeBar(it) }; saved.remove(id) }
        windowsApps.forEachIndexed { i, t ->
            val barRect = Rect(t.bounds.left, t.bounds.top - barH, t.bounds.right, t.bounds.top)
            val covered = windowsApps.take(i).any { Rect.intersects(it.bounds, barRect) }
            val bar = bars[t.id] ?: addBar(t)
            if (bar.tag != "${t.pkg}|${i == 0}|${windowsStyle()}|${dark()}") rebuild(bar, t, active = i == 0)
            bar.visibility = if (covered) View.GONE else View.VISIBLE
            if (dragging != t.id) place(bar, t.bounds)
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

    private fun rebuild(bar: FrameLayout, t: AppTask, active: Boolean) {
        bar.removeAllViews()
        val windows = windowsStyle()
        val pal = DeskPalette(dark())
        val label = runCatching { act.packageManager.getApplicationLabel(act.packageManager.getApplicationInfo(t.pkg, 0)).toString() }.getOrDefault(t.pkg)
        val icon = runCatching { act.packageManager.getApplicationIcon(t.pkg) }.getOrNull()
        val chrome = windowChrome(act, windows, pal, label, icon, active,
            onClose = { send("close $displayId ${t.id}") },
            onMin = { send("min $displayId ${t.id}", "Máy này chưa cho thu nhỏ cửa sổ ứng dụng.") },
            onMax = { toggleMax(t.id) })
        chrome.background = pal.bar(act, MX.windowRadius(windows), active)
        chrome.contentDescription = label
        drag(chrome, t.id)
        bar.addView(chrome, FrameLayout.LayoutParams(-1, -1))
        bar.tag = "${t.pkg}|$active|$windows|${dark()}"
    }

    private fun place(bar: FrameLayout, b: Rect) {
        val lp = bar.layoutParams as? WindowManager.LayoutParams ?: return
        val y = b.top - barH
        if (lp.x == b.left && lp.y == y && lp.width == b.width() && lp.height == barH) return
        lp.x = b.left; lp.y = y; lp.width = b.width(); lp.height = barH
        runCatching { wm.updateViewLayout(bar, lp) }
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
                MotionEvent.ACTION_DOWN -> { dragging = id; sx = e.rawX; sy = e.rawY; start = Rect(t.bounds); moved = false; send("focus $displayId $id") }
                MotionEvent.ACTION_MOVE -> {
                    val dx = (e.rawX - sx).toInt(); val dy = (e.rawY - sy).toInt()
                    if (!moved && abs(dx) < dp(MX.S1) && abs(dy) < dp(MX.S1)) return@setOnTouchListener true
                    moved = true
                    val r = clampRect(Rect(start).apply { offset(dx, dy) })
                    bars[id]?.let { place(it, r) }
                    moveTo(id, r)
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    dragging = -1
                    if (!moved && e.actionMasked == MotionEvent.ACTION_UP) {
                        if (e.eventTime - lastTap < 400) toggleMax(id)
                        lastTap = e.eventTime
                    }
                }
            }
            true
        }
    }

    /** Gộp các lệnh di chuyển: chỉ gửi vị trí mới nhất, không xếp hàng. */
    private fun moveTo(id: Int, r: Rect) {
        tasks = tasks.map { if (it.id == id) it.copy(bounds = Rect(r)) else it }
        if (io.isShutdown || pendingMove.getAndSet(id to Rect(r)) != null) return
        io.execute {
            val (tid, rect) = pendingMove.getAndSet(null) ?: return@execute
            runCatching { link.request("move $displayId $tid ${rect.left} ${rect.top} ${rect.right} ${rect.bottom}") }
        }
    }

    internal fun toggleMax(id: Int) {
        val t = tasks.firstOrNull { it.id == id } ?: return
        val before = saved.remove(id)
        val target = if (before != null) before else { saved[id] = Rect(t.bounds); val a = workArea(); Rect(a.left, a.top + barH, a.right, a.bottom) }
        bars[id]?.let { place(it, target) }
        moveTo(id, target)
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
