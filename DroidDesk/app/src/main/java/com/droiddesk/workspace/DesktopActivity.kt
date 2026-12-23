package com.droiddesk.workspace

import android.app.Activity
import android.content.Intent
import android.content.pm.ActivityInfo
import android.graphics.Color
import android.graphics.Rect
import android.graphics.drawable.GradientDrawable
import android.hardware.display.DisplayManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.DocumentsContract
import android.provider.Settings
import android.view.*
import android.widget.*
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/**
 * Desktop DroidDesk: một giao diện cho mọi nơi (Figma, Section C trên máy tính Windows / macOS, Section G trên điện thoại ngang).
 * Thanh trên có menu, Dock trắng, cửa sổ nền sáng. Kiểu Windows (thanh tác vụ, nút — □ ✕) vẫn chọn được trong Cài đặt.
 * Ứng dụng Android mở thành cửa sổ khi điện thoại bật "cửa sổ tự do"; nếu không thì mở toàn màn hình.
 */
open class DesktopActivity : Activity(), DisplayManager.DisplayListener {
    internal lateinit var engine: DisplayEngine
    internal lateinit var desk: DeskPrefs
    private lateinit var canvas: FrameLayout
    private lateinit var dockRow: LinearLayout
    private lateinit var panels: DeskPanels
    private var clockView: TextView? = null
    private var dateView: TextView? = null
    private var bellDot: View? = null
    private var clockBox: View? = null
    private var alert: View? = null
    private var notice: View? = null
    private val windows = linkedMapOf<String, Pane>()
    /** Lớp nằm trên cửa sổ ứng dụng Android và dấu hiệu kéo dãn. */
    private val front by lazy { FrontLayer(this) }
    private val guide by lazy { GuideLayer(this, front) { if (::canvas.isInitialized) canvas else null } }
    private var flyout: View? = null
    /** Cử chỉ kéo do Desktop giữ khi cửa sổ đang kéo vừa được chuyển sang lớp nổi. */
    private var gesture: ((MotionEvent) -> Unit)? = null
    private val dockItems = mutableMapOf<String, View>()
    internal val messages = ArrayDeque<String>()
    private val launched = linkedSetOf<String>()
    private var frames: AppFrames? = null
    private var runningPkgs = emptySet<String>()
    internal var requestedDisplay = Display.DEFAULT_DISPLAY; private set
    internal val shortcuts by lazy { ShortcutStore(this) }
    internal val handler = Handler(Looper.getMainLooper())
    private var cascade = 0
    private var greeted = false
    private val vi = Locale("vi", "VN")
    private val tick = object : Runnable {
        override fun run() {
            clockView?.text = SimpleDateFormat("HH:mm", vi).format(Date())
            dateView?.text = if (::desk.isInitialized && desk.windows) SimpleDateFormat("dd/MM/yyyy", vi).format(Date()) else menuDate(java.util.Calendar.getInstance())
            handler.postDelayed(this, 20_000)
        }
    }

    internal fun dp(n: Int) = Ui.dp(this, n)
    @Suppress("DEPRECATION")
    internal fun displayId(): Int =
        (if (android.os.Build.VERSION.SDK_INT >= 30) runCatching { display?.displayId }.getOrNull() else null)
            ?: runCatching { windowManager.defaultDisplay.displayId }.getOrDefault(Display.INVALID_DISPLAY)
    /** Desktop chạy ngay trên điện thoại (Section G): khung thấp, cửa sổ mở kín vùng làm việc. */
    internal val onPhone get() = requestedDisplay == Display.DEFAULT_DISPLAY

    // ---------- vòng đời ----------
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        desk = DeskPrefs(this)
        requestedDisplay = if (this is SecondaryHomeActivity) displayId() else intent.getIntExtra("requested_display", Display.DEFAULT_DISPLAY)
        engine = DisplayEngine(this); panels = DeskPanels(this)
        if (this is SecondaryHomeActivity && requestedDisplay == Display.DEFAULT_DISPLAY) { finish(); return }
        if (onPhone) { requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE; Ui.underCutout(this) }
        window.statusBarColor = Color.TRANSPARENT; window.navigationBarColor = Color.TRANSPARENT
        buildDesktop()
        open(intent.getStringExtra(OPEN))
    }
    override fun onNewIntent(intent: Intent) { super.onNewIntent(intent); open(intent.getStringExtra(OPEN)) }
    private fun open(what: String?) {
        when (what) { "apps" -> openApps(); "files" -> openFiles(); "settings" -> openSettings("general"); "control" -> openControl(); "split" -> openApps(split = true) }
    }

    internal fun buildDesktop() {
        closeFlyout(); front.clear(); guide.hide(); windows.clear(); dockItems.clear(); alert = null; notice = null
        val root = FrameLayout(this)
        root.addView(ImageView(this).apply { setImageDrawable(wallpaper()); scaleType = ImageView.ScaleType.CENTER_CROP; importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO }, FrameLayout.LayoutParams(-1, -1))
        val column = Ui.column(this)
        if (!desk.windows) column.addView(topBar(), LinearLayout.LayoutParams(-1, dp(if (onPhone) 32 else 44)))
        canvas = FrameLayout(this).apply { clipChildren = false; clipToPadding = false }
        column.addView(canvas, LinearLayout.LayoutParams(-1, 0, 1f))
        val bar = if (desk.windows) taskbar() else dock()
        column.addView(bar, LinearLayout.LayoutParams(-1, dp(if (desk.windows) 56 else if (onPhone) 72 else 84)))
        if (onPhone && !desk.dock) bar.visibility = View.GONE
        root.addView(column, FrameLayout.LayoutParams(-1, -1))
        setContentView(root)
        Ui.safeInsets(column)
        canvas.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> windows.values.toList().forEach { place(it, it.px, it.py, it.pw, it.ph) } }
        refreshDockApps(); startClock()   // dựng lại giao diện thì hiện giờ ngay, không chờ nhịp 20 giây
        handler.post { if (!isFinishing) { greet(); askFreeform() } }
    }

    override fun onStart() { super.onStart(); if (isFinishing) return; engine.manager.registerDisplayListener(this, handler); startClock(); startFrames(); stayAwake(true) }
    private var awake: android.os.PowerManager.WakeLock? = null
    /**
     * Giữ điện thoại thức khi Desktop đang hiện trên máy tính: điện thoại tự khóa thì Android ẩn mọi thanh tiêu đề (cửa sổ nổi).
     * Không đổi cài đặt máy; Desktop đóng hay rút cáp là tự nhả. Trên MIUI khóa thức này không giữ được màn hình điện thoại; WmHelper lo phần đó.
     */
    @Suppress("DEPRECATION") @android.annotation.SuppressLint("WakelockTimeout")
    private fun stayAwake(on: Boolean) {
        if (!on) { awake?.let { if (it.isHeld) it.release() }; awake = null; return }
        if (onPhone || awake != null) return
        awake = applicationContext.getSystemService(android.os.PowerManager::class.java)
            .newWakeLock(android.os.PowerManager.SCREEN_DIM_WAKE_LOCK, "DroidDesk:desktop").apply { setReferenceCounted(false); acquire() }
    }
    private fun startClock() { handler.removeCallbacks(tick); tick.run() }
    override fun onResume() { super.onResume(); if (verifySessionDisplay()) refreshDockApps() }
    override fun onWindowFocusChanged(hasFocus: Boolean) { super.onWindowFocusChanged(hasFocus); if (hasFocus) verifySessionDisplay() }
    override fun dispatchTouchEvent(ev: MotionEvent): Boolean {
        val g = gesture ?: return super.dispatchTouchEvent(ev)
        g(ev); if (ev.actionMasked == MotionEvent.ACTION_UP || ev.actionMasked == MotionEvent.ACTION_CANCEL) gesture = null
        return true
    }
    override fun onStop() { closeFlyout(); guide.hide(); windows.values.forEach { sink(it) }; front.clear(); stayAwake(false); handler.removeCallbacks(tick); engine.manager.unregisterDisplayListener(this); frames?.stop(); frames = null; super.onStop() }

    /** Thanh tiêu đề cho cửa sổ ứng dụng Android (chỉ trên màn hình máy tính). */
    private fun startFrames() {
        if (frames != null || onPhone) return
        frames = AppFrames(this, requestedDisplay, { desk.windows }, { desk.dark }, { workArea() }, { list ->
            val pkgs = list.map { it.pkg }.toSet()
            if (pkgs != runningPkgs) { runningPkgs = pkgs; refreshDockApps() }
        }, { note(it) }, resizable = { desk.resize }, guide = guide, onRaise = { sinkAll() }).also { it.start() }
    }
    /** Vùng làm việc = phần giữa thanh trên và Dock / thanh tác vụ, theo toạ độ màn hình. */
    private fun workArea(): Rect {
        if (!::canvas.isInitialized || canvas.width <= 0) return Rect(0, 0, window.decorView.width, window.decorView.height)
        val at = IntArray(2).also { canvas.getLocationOnScreen(it) }
        return Rect(at[0], at[1], at[0] + canvas.width, at[1] + canvas.height)
    }
    internal fun framesForTest() = frames
    override fun onDisplayAdded(displayId: Int) = Unit
    override fun onDisplayChanged(displayId: Int) = Unit
    override fun onDisplayRemoved(displayId: Int) { if (displayId == requestedDisplay && displayId != Display.DEFAULT_DISPLAY) finishAndRemoveTask() }

    private fun verifySessionDisplay(): Boolean {
        if (isFinishing) return false
        if (requestedDisplay == displayId() && engine.manager.getDisplay(requestedDisplay)?.isValid == true) return true
        // Không bật Toast ở đây: màn hình ảo đã bị gỡ, SystemUI (Android 13) sẽ sập vì "display must not be null".
        finishAndRemoveTask(); return false
    }

    override fun onKeyShortcut(keyCode: Int, event: KeyEvent): Boolean {
        if (event.isCtrlPressed || event.isMetaPressed) when (keyCode) {
            KeyEvent.KEYCODE_K -> { openApps(); return true }
            KeyEvent.KEYCODE_COMMA -> { openSettings("general"); return true }
            KeyEvent.KEYCODE_SPACE -> if (event.isShiftPressed) { openApps(); return true }
            KeyEvent.KEYCODE_F -> if (event.isShiftPressed) { openFiles(); return true }
            KeyEvent.KEYCODE_W -> { topWindow()?.let { closeWindow(it) }; return true }
        }
        return super.onKeyShortcut(keyCode, event)
    }

    @Deprecated("Legacy Back API")
    override fun onBackPressed() {
        val top = topWindow()
        if (top != null) closeWindow(top) else if (onPhone) finish() else note("Đang ở Desktop · dùng menu DroidDesk › Đóng Desktop để thoát.")
    }

    // ---------- tiện ích ----------
    private fun wallpaper(): android.graphics.drawable.Drawable {
        val res = when (desk.wallpaper) { 1 -> R.drawable.wall_dark; 2 -> 0; 3 -> R.drawable.wall_light; else -> if (desk.dark) R.drawable.wall_dark else R.drawable.wall_silk }
        if (res == 0) return AuroraWallpaper(0)
        return runCatching { CoverDrawable(android.graphics.BitmapFactory.decodeResource(resources, res)) }.getOrElse { AuroraWallpaper(0) }
    }
    /** Hình nền lụa sáng: chữ thanh trên màu đậm, không cần nền. Hình nền đậm: chữ trắng trên nền tối. */
    private val lightBar get() = desk.wallpaper == 0 && !desk.dark
    internal fun deviceName(): String =
        runCatching { Settings.Global.getString(contentResolver, "device_name") }.getOrNull()?.takeIf { it.isNotBlank() }
            ?: "${android.os.Build.MANUFACTURER.replaceFirstChar { it.uppercase() }} ${android.os.Build.MODEL}"
    internal fun displaySpec(): String = engine.manager.getDisplay(requestedDisplay)?.let { "${it.mode.physicalWidth} × ${it.mode.physicalHeight} · ${it.mode.refreshRate.toInt()} Hz" } ?: "Đã ngắt"

    /** Thông báo nhỏ góc trên bên phải (Figma C1). */
    internal fun note(text: String) {
        messages.addFirst(SimpleDateFormat("HH:mm", vi).format(Date()) + "  " + text); while (messages.size > 20) messages.removeLast()
        bellDot?.visibility = View.VISIBLE; messages.firstOrNull()?.let { clockBox?.tooltipText = it }
        if (!desk.notify || !::canvas.isInitialized) return
        dropNotice()
        val pal = DeskPalette(desk.dark)
        val card = Ui.row(this).apply { background = pal.body(this@DesktopActivity, 16); elevation = dp(28).toFloat(); setPadding(dp(12), dp(12), dp(16), dp(12)); isClickable = true; setOnClickListener { openNotifications() } }
        card.addView(ImageView(this).apply { setImageDrawable(MX.dockTile(this@DesktopActivity, "apps")) }, LinearLayout.LayoutParams(dp(MX.DOCK_TILE), dp(MX.DOCK_TILE)))
        val texts = Ui.column(this).apply { setPadding(dp(12), 0, 0, 0) }
        // Figma C1: tên ứng dụng bên trái, "bây giờ" mờ bên phải.
        texts.addView(Ui.row(this).apply { addView(deskText(this@DesktopActivity, "DroidDesk", 14f, pal.text, true), LinearLayout.LayoutParams(0, -2, 1f)); addView(deskText(this@DesktopActivity, "bây giờ", MX.T_CAPTION, pal.muted)) })
        texts.addView(deskText(this, text, 14f, pal.text).apply { maxLines = 3 })
        card.addView(texts, LinearLayout.LayoutParams(0, -2, 1f))
        notice = card
        val w = dp(344)
        // Có ứng dụng đang mở thì thông báo phải nằm trên nó, không thì bị che mất.
        if (!appsOnTop() || !front.add(card, workArea().right - w - dp(12), workArea().top, w, -2, "notice"))
            canvas.addView(card, FrameLayout.LayoutParams(w, -2, Gravity.TOP or Gravity.END).apply { rightMargin = dp(12) })
        handler.postDelayed({ if (notice === card) dropNotice() }, 4_500)
    }
    private fun dropNotice() { notice?.let { front.remove(it); (it.parent as? android.view.ViewGroup)?.removeView(it) }; notice = null }
    private fun greet() { if (!greeted && isPcDisplay()) { greeted = true; note("Đã kết nối · " + displaySpec()) } }
    internal fun isPcDisplay() = !onPhone && engine.manager.getDisplay(requestedDisplay)?.name?.equals("scrcpy", true) == true
    internal fun freeformOn(): Boolean = engine.supportsFreeform ||
        runCatching { Settings.Global.getInt(contentResolver, "enable_freeform_support", 0) != 0 }.getOrDefault(false)
    /** Gửi yêu cầu cho DroidDesk trên máy tính qua cầu nối cục bộ (chỉ khi Desktop mở từ máy tính). */
    internal fun sendPc(request: String, needFiles: Boolean = false): Boolean = PcBridge.send(filesDir, request, needFiles)

    // ---------- thanh trên ----------
    private fun topBar(): View {
        val ink = if (lightBar) MX.MENU_INK else Color.WHITE
        val bar = Ui.row(this).apply {
            setPadding(dp(12), 0, dp(if (onPhone) 12 else 20), 0)
            if (!lightBar) background = GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, intArrayOf(MX.TOPBAR_TOP, MX.TOPBAR_BOTTOM))
        }
        if (onPhone) bar.addView(ImageView(this).apply { setImageResource(R.drawable.mark); contentDescription = "Về màn hình DroidDesk"; isClickable = true; setOnClickListener { finish() } }, LinearLayout.LayoutParams(dp(28), dp(28)))
        else menus().forEachIndexed { i, (label, items) ->
            bar.addView(deskText(this, label, MX.T_BODY, ink).apply {
                typeface = if (i == 0) L.HEAVY else L.SEMIBOLD; gravity = Gravity.CENTER; setPadding(dp(8), 0, dp(8), 0); pressable(this@DesktopActivity, this, DeskPalette(!lightBar), 4)
                setOnClickListener { popup(it, items()) }
            }, LinearLayout.LayoutParams(-2, dp(24)).apply { rightMargin = dp(4) })
        }
        bar.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f))
        // Figma C: Wi-Fi, Tìm kiếm, Trung tâm điều khiển, ngày giờ. Bấm ngày giờ để xem thông báo, như macOS.
        fun icon(w: Int, h: Int, image: android.graphics.drawable.Drawable, label: String, action: (View) -> Unit) = bar.addView(FrameLayout(this).apply {
            contentDescription = label; tooltipText = label; pressable(this@DesktopActivity, this, DeskPalette(!lightBar), 4); setOnClickListener { action(it) }
            addView(ImageView(this@DesktopActivity).apply { setImageDrawable(image) }, FrameLayout.LayoutParams(dp(w), dp(h), Gravity.CENTER))
        }, LinearLayout.LayoutParams(dp(36), dp(24)))
        icon(18, 13, tinted(this, R.drawable.ic_menu_wifi, ink), "Kết nối thiết bị") { openSettings("connect") }
        icon(16, 16, LineIcon("search_bold", ink), "Tìm ứng dụng") { openApps() }
        icon(14, 14, tinted(this, R.drawable.ic_menu_control, ink), "Điều khiển") { if (onPhone) openControl() else toggleControls(it) }
        bellDot = null
        dateView = deskText(this, "", MX.T_BODY, ink).apply { typeface = L.SEMIBOLD }
        clockView = deskText(this, "", MX.T_BODY, ink).apply { typeface = L.SEMIBOLD; setPadding(dp(8), 0, 0, 0) }
        clockBox = Ui.row(this).apply {
            contentDescription = "Thông báo"; setPadding(dp(8), 0, 0, 0); pressable(this@DesktopActivity, this, DeskPalette(!lightBar), 4); setOnClickListener { openNotifications() }
            addView(dateView); addView(clockView)
        }
        bar.addView(clockBox, LinearLayout.LayoutParams(-2, dp(24)))
        return bar
    }
    /** "T2 15 thg 12" như Figma; Chủ nhật là "CN". */
    internal fun menuDate(c: java.util.Calendar): String {
        val day = c.get(java.util.Calendar.DAY_OF_WEEK)
        return (if (day == java.util.Calendar.SUNDAY) "CN" else "T$day") + " ${c.get(java.util.Calendar.DAY_OF_MONTH)} thg ${c.get(java.util.Calendar.MONTH) + 1}"
    }

    // ---------- bảng thả xuống (menu, điều khiển) ----------
    internal fun closeFlyout() { val v = flyout ?: return; flyout = null; front.remove(v); (v.parent as? android.view.ViewGroup)?.removeView(v) }
    /** Hiện [content] tại (x, y) trên màn hình, nằm trên mọi cửa sổ; bấm ra ngoài là đóng. */
    private fun fly(content: View, x: Int, y: Int, w: Int, h: Int, title: String) {
        closeFlyout()
        val host = FrontHost(this, { closeFlyout() }) { e -> if (e.keyCode == KeyEvent.KEYCODE_BACK || e.keyCode == KeyEvent.KEYCODE_ESCAPE) { closeFlyout(); true } else shortcut(e) }
        val pad = dp(12)
        host.addView(content, FrameLayout.LayoutParams(w, h).apply { setMargins(pad, pad, pad, pad) }); flyout = host
        if (front.available && !onPhone && front.add(host, x - pad, y - pad, -2, -2, title, focusable = true)) return
        // Chưa có quyền nổi: lớp trong suốt kín Desktop, bấm ngoài bảng thì đóng.
        val at = IntArray(2).also { canvas.getLocationOnScreen(it) }
        host.isClickable = true; host.setOnClickListener { closeFlyout() }; host.elevation = dp(48).toFloat()
        (content.layoutParams as FrameLayout.LayoutParams).setMargins(max(0, x - at[0]), max(0, y - at[1]), 0, 0)
        canvas.addView(host, FrameLayout.LayoutParams(-1, -1))
    }
    /** Hộp tin nhắn nằm trên ứng dụng; false nếu chưa có quyền nổi (dùng hộp thoại thường). */
    internal fun tell(title: String, message: String): Boolean {
        if (!front.available) return false
        val pal = DeskPalette(desk.dark); val area = workArea()
        val card = Ui.column(this).apply { background = pal.body(this@DesktopActivity, 16); elevation = dp(8).toFloat(); setPadding(dp(20), dp(20), dp(20), dp(16)); isClickable = true }
        card.addView(deskText(this, title, MX.T_TITLE, pal.text, true))
        card.addView(deskText(this, message, MX.T_BODY, pal.muted).apply { maxLines = 12; setPadding(0, dp(8), 0, dp(16)) })
        card.addView(deskText(this, "Đóng", MX.T_BODY, Color.WHITE, true).apply { gravity = Gravity.CENTER; isClickable = true; isFocusable = true; background = DeskPalette.blueGradient(this@DesktopActivity, 20); setOnClickListener { closeFlyout() } }, LinearLayout.LayoutParams(-1, dp(40)))
        fly(card, area.centerX() - dp(180), area.top + area.height() / 4, dp(360), -2, "message")
        return true
    }
    private fun shortcut(e: KeyEvent) = e.action == KeyEvent.ACTION_DOWN && (e.isCtrlPressed || e.isMetaPressed) && onKeyShortcut(e.keyCode, e)
    private fun toggleControls(anchor: View) {
        if (flyout?.tag == "controls") { closeFlyout(); return }
        val card = panels.controlCenter(); val at = IntArray(2).also { anchor.getLocationOnScreen(it) }
        val right = IntArray(2).also { window.decorView.getLocationOnScreen(it) }[0] + window.decorView.width - dp(20)
        fly(card, right - dp(DeskPanels.CONTROLS_W), at[1] + anchor.height + dp(12), dp(DeskPanels.CONTROLS_W), dp(DeskPanels.CONTROLS_H), "controls"); flyout?.tag = "controls"
    }
    internal fun popup(anchor: View, items: List<Pair<String, () -> Unit>>) {
        if (onPhone || !front.available) {
            PopupMenu(this, anchor).apply { items.forEachIndexed { i, (label, _) -> menu.add(0, i, i, label) }; setOnMenuItemClickListener { items[it.itemId].second(); true } }.show(); return
        }
        // PopupMenu thuộc cửa sổ Desktop nên bị ứng dụng che; menu này nằm ở lớp nổi.
        val pal = DeskPalette(desk.dark)
        val list = Ui.column(this).apply { background = pal.body(this@DesktopActivity, MX.R_CONTROL); elevation = dp(8).toFloat(); setPadding(dp(4), dp(4), dp(4), dp(4)); minimumWidth = dp(200) }
        items.forEach { (label, action) ->
            list.addView(deskText(this, label, MX.T_BODY, pal.text).apply { gravity = Gravity.CENTER_VERTICAL; setPadding(dp(12), 0, dp(24), 0); pressable(this@DesktopActivity, this, pal, 8); setOnClickListener { closeFlyout(); action() } }, LinearLayout.LayoutParams(-1, dp(28)))
        }
        val at = IntArray(2).also { anchor.getLocationOnScreen(it) }
        fly(list, at[0], at[1] + anchor.height + dp(4), -2, -2, "menu")
    }
    /** Menu theo Figma; mọi mục đều là lệnh thật. */
    private fun menus(): List<Pair<String, () -> List<Pair<String, () -> Unit>>>> = listOf(
        "DroidDesk" to { listOf("Giới thiệu DroidDesk" to { panels.about() }, "Cài đặt…" to { openSettings("general") }, "Đóng Desktop" to { finishAndRemoveTask() }) },
        "Tệp" to { listOf("Mở Tập tin" to { openFiles() }, "Chọn tệp…" to { pick("*/*") }, "Chép với máy tính" to { shareWithPc() }) },
        "Sửa" to { listOf("Tìm ứng dụng…" to { openApps() }) },
        "Xem" to { listOf("Hiện Desktop" to { showDesktop() }, (if (desk.dark) "Giao diện sáng" else "Giao diện tối") to { desk.theme = if (desk.dark) "light" else "dark"; buildDesktop() }) },
        "Đi" to { listOf("Ứng dụng" to { openApps() }, "Tập tin" to { openFiles() }, "Điều khiển" to { openControl() }, "Cài đặt" to { openSettings("general") }) },
        "Cửa sổ" to {
            listOf<Pair<String, () -> Unit>>("Thu nhỏ tất cả" to { showDesktop() }) + windows.map { (k, v) -> "${v.face.contentDescription}" to { raise(k) } } +
                frames?.open.orEmpty().map { t -> appLabel(t.pkg) to { frames?.focus(t); Unit } }
        },
        "Trợ giúp" to { listOf("Phím tắt" to { openSettings("input") }, "Sao chép thông tin chẩn đoán" to { panels.copyReport() }) })
    private fun appLabel(pkg: String) = runCatching { packageManager.getApplicationLabel(packageManager.getApplicationInfo(pkg, 0)).toString() }.getOrDefault(pkg)
    private fun bell(ink: Int): View = FrameLayout(this).apply {
        contentDescription = "Thông báo"; tooltipText = "Thông báo"; pressable(this@DesktopActivity, this, DeskPalette(!lightBar), 8); setOnClickListener { openNotifications() }
        addView(lineIcon(this@DesktopActivity, "bell", ink, 20), FrameLayout.LayoutParams(dp(20), dp(20), Gravity.CENTER))
        bellDot = View(this@DesktopActivity).apply { background = Ui.shape(this@DesktopActivity, MX.BADGE, MX.R_PILL); visibility = View.GONE }
        addView(bellDot, FrameLayout.LayoutParams(dp(8), dp(8), Gravity.CENTER).apply { leftMargin = dp(8); bottomMargin = dp(8) })
    }

    // ---------- Dock ----------
    private val places: List<Triple<String, String, () -> Unit>> by lazy {
        listOf(Triple("desktop", "Desktop") { showDesktop() }, Triple("apps", "Ứng dụng") { openApps() }, Triple("files", "Tập tin") { openFiles() }, Triple("settings", "Cài đặt") { openSettings("general") })
    }
    private fun dock(): View {
        val wrap = FrameLayout(this).apply { setPadding(0, 0, 0, dp(if (onPhone) 8 else 16)); clipChildren = false; clipToPadding = false }
        val bar = Ui.row(this).apply {
            setPadding(dp(12), 0, dp(12), 0)
            background = GradientDrawable().apply { setColor(MX.DOCK_FILL); cornerRadius = dp(20).toFloat() }; elevation = dp(12).toFloat()
        }
        places.forEach { (k, t, a) -> val item = dockItem(t, MX.dockTile(this, k), a); dockItems[k] = item; bar.addView(item, LinearLayout.LayoutParams(dp(52), -1)) }
        dockRow = Ui.row(this); bar.addView(dockRow, LinearLayout.LayoutParams(-2, -1))
        wrap.addView(bar, FrameLayout.LayoutParams(-2, dp(60), Gravity.CENTER_HORIZONTAL or Gravity.BOTTOM))
        return wrap
    }
    private fun dockItem(title: String, icon: android.graphics.drawable.Drawable, action: () -> Unit): View = FrameLayout(this).apply {
        contentDescription = title; tooltipText = title; pressable(this@DesktopActivity, this, DeskPalette(false), 16); setOnClickListener { action() }
        addView(ImageView(this@DesktopActivity).apply { setImageDrawable(icon) }, FrameLayout.LayoutParams(dp(MX.DOCK_TILE), dp(MX.DOCK_TILE), Gravity.CENTER))
        addView(View(this@DesktopActivity).apply { tag = "glow"; background = Ui.shape(this@DesktopActivity, MX.DOT_ON, MX.R_PILL); visibility = View.INVISIBLE }, FrameLayout.LayoutParams(dp(4), dp(4), Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL).apply { bottomMargin = dp(2) })
    }

    // ---------- Thanh tác vụ (kiểu Windows) ----------
    private fun taskbar(): View {
        val bar = FrameLayout(this).apply { background = GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, intArrayOf(MX.TASKBAR_TOP, MX.TASKBAR_BOTTOM)) }
        val center = Ui.row(this).apply { gravity = Gravity.CENTER }
        places.forEach { (k, t, a) ->
            val item = dockItem(t, MX.dockTile(this, k), a); item.findViewWithTag<View>("glow").background = Ui.shape(this, MX.GLOW, MX.R_PILL)
            dockItems[k] = item; center.addView(item, LinearLayout.LayoutParams(dp(52), dp(52)))
        }
        dockRow = Ui.row(this); center.addView(dockRow, LinearLayout.LayoutParams(-2, dp(52)))
        bar.addView(center, FrameLayout.LayoutParams(-2, -1, Gravity.CENTER))
        val tray = Ui.row(this).apply { setPadding(0, 0, dp(16), 0) }
        tray.addView(lineIcon(this, "sliders", Color.WHITE, 20).apply { contentDescription = "Điều khiển"; setOnClickListener { openControl() } })
        val time = Ui.column(this).apply { gravity = Gravity.END; setPadding(dp(16), 0, dp(12), 0) }
        clockView = deskText(this, "", 12f, Color.WHITE).apply { gravity = Gravity.END }; dateView = deskText(this, "", 12f, Color.WHITE).apply { gravity = Gravity.END }
        time.addView(clockView); time.addView(dateView); tray.addView(time)
        tray.addView(bell(Color.WHITE), LinearLayout.LayoutParams(dp(32), dp(32)))
        bar.addView(tray, FrameLayout.LayoutParams(-2, -1, Gravity.END))
        return bar
    }

    private fun refreshDockApps() {
        if (!::dockRow.isInitialized) return
        dockRow.removeAllViews()
        val apps = AppCatalog(this).list().associateBy { it.component.flattenToString() }
        val pinned = shortcuts.pinned()
        // Một biểu tượng cho mỗi ứng dụng (TikTok... có 2 màn khởi chạy -> trước đây hiện 2 lần).
        val shown = (pinned + shortcuts.recent()).distinct().mapNotNull { apps[it] }.distinctBy { it.component.packageName }.take(6)
        if (shown.isNotEmpty()) dockRow.addView(View(this).apply { setBackgroundColor(if (desk.windows) MX.DIVIDER_ON_GLASS else MX.DOCK_LINE) }, LinearLayout.LayoutParams(dp(1), dp(40)).apply { setMargins(dp(8), 0, dp(8), 0) })
        shown.forEach { app ->
            val id = app.component.flattenToString()
            val item = dockItem(app.name + if (id in pinned) " · đã ghim" else "", app.icon) { launchApp(app) }
            item.setOnLongClickListener { togglePin(app); true }
            if (if (frames?.connected == true) app.component.packageName in runningPkgs else id in launched) item.findViewWithTag<View>("glow").visibility = View.VISIBLE
            dockRow.addView(item, LinearLayout.LayoutParams(dp(52), -1))
        }
        updateDockGlow()
    }
    private fun topWindow() = windows.entries.lastOrNull { it.value.visibility == View.VISIBLE }?.key
    private fun updateDockGlow() = dockItems.forEach { (k, v) -> v.findViewWithTag<View>("glow")?.visibility = if (windows[k] != null) View.VISIBLE else View.INVISIBLE }
    internal fun togglePin(app: AppEntry) { note(if (shortcuts.toggle(app)) "Đã ghim ${app.name} vào Dock" else "Đã bỏ ghim ${app.name}"); refreshDockApps() }

    // ---------- cửa sổ trong Desktop ----------
    internal fun openApps(split: Boolean = false) {
        if (split) closeWindow("apps")
        openWindow("apps", if (split) "Đa nhiệm · chọn ứng dụng mở cạnh Desktop" else "Ứng dụng", 920, 620, lights = onPhone) { b, p -> panels.apps(b, p, split) }
    }
    internal fun openFiles() = openWindow("files", "Tập tin", 960, 600, sidebar = true) { b, p -> panels.files(b, p) }
    internal fun openSettings(section: String) { closeWindow("settings"); openWindow("settings", "Cài đặt", 880, 640, sidebar = true) { b, p -> panels.settings(b, p, section) } }
    internal fun openControl() { closeFlyout(); closeWindow("control"); openWindow("control", "Điều khiển", 760, 360) { b, p -> panels.control(b, p) } }
    internal fun openNotifications() { bellDot?.visibility = View.GONE; closeWindow("notes"); openWindow("notes", "Thông báo", 420, 360) { b, p -> panels.notifications(b, p) } }
    internal fun showDesktop() { windows.keys.toList().forEach { hide(it) }; frames?.minimizeAll(); updateDockGlow() }
    internal fun closeWindow(key: String) { windows.remove(key)?.let { p -> p.host?.let { front.remove(it); it.removeView(p) }; p.host = null; canvas.removeView(p) }; updateDockGlow() }
    private fun hide(key: String) { windows[key]?.let { sink(it); it.visibility = View.GONE }; updateDockGlow() }
    /** Có cửa sổ ứng dụng Android đang hiện: chúng luôn nằm trên Desktop, nên muốn đè lên phải dùng lớp nổi. */
    private fun appsOnTop() = !onPhone && frames?.tasks.orEmpty().isNotEmpty() && front.available
    private fun raise(key: String) {
        val p = windows.remove(key) ?: return
        windows[key] = p; p.visibility = View.VISIBLE
        val host = p.host
        if (host != null) front.raise(host) else if (appsOnTop()) float(p) else { p.bringToFront(); notice?.bringToFront() }
        windows.values.forEach { it.face.elevation = dp(if (it === p) 12 else 4).toFloat() }; updateDockGlow()
    }
    /** Đưa một cửa sổ DroidDesk lên trên ứng dụng. */
    private fun float(p: Pane) {
        if (p.host != null) return
        val host = FrontHost(this, { e -> if (onApp(e)) sinkAll() }) { e ->
            if (e.keyCode == KeyEvent.KEYCODE_BACK && e.action == KeyEvent.ACTION_UP) { onBackPressed(); true } else shortcut(e)
        }
        canvas.removeView(p); p.translationX = 0f; p.translationY = 0f
        host.addView(p, FrameLayout.LayoutParams(-1, -1)); p.host = host
        val r = outer(p)
        if (!front.add(host, r.left, r.top, r.width(), r.height(), "window ${p.face.contentDescription}", focusable = true)) sink(p)
    }
    /** Trả cửa sổ DroidDesk về Desktop (nằm dưới ứng dụng). */
    private fun sink(p: Pane) {
        val host = p.host ?: return
        front.remove(host); host.removeView(p); p.host = null
        canvas.addView(p, FrameLayout.LayoutParams(p.pw + 2 * p.edge, p.ph + 2 * p.edge, Gravity.TOP or Gravity.START)); lay(p)
    }
    private fun sinkAll() { windows.values.forEach { sink(it) } }
    /** Bấm ra ngoài trúng cửa sổ ứng dụng? Android giấu toạ độ (0, 0) khi điểm bấm thuộc ứng dụng khác. */
    private fun onApp(e: MotionEvent): Boolean {
        val x = e.rawX.toInt(); val y = e.rawY.toInt()
        return (x == 0 && y == 0) || frames?.tasks.orEmpty().any { it.bounds.contains(x, y) }
    }
    private fun outer(p: Pane): Rect {
        val at = IntArray(2).also { canvas.getLocationOnScreen(it) }
        return Rect(at[0] + p.px - p.edge, at[1] + p.py - p.edge, at[0] + p.px + p.pw + p.edge, at[1] + p.py + p.ph + p.edge)
    }
    /** Đặt cửa sổ DroidDesk: vị trí và cỡ của phần nhìn thấy, theo vùng làm việc; luôn nằm trọn bên trong. */
    private fun place(p: Pane, x: Int, y: Int, w: Int, h: Int) {
        val cw = canvas.width; val ch = canvas.height; if (cw <= 0 || ch <= 0) return
        p.pw = min(w, cw); p.ph = min(h, ch); p.px = x.coerceIn(0, cw - p.pw); p.py = y.coerceIn(0, ch - p.ph)
        p.full = p.pw == cw && p.ph == ch
        lay(p)
    }
    private fun lay(p: Pane) {
        if (p.paddingLeft != p.edge) p.setPadding(p.edge, p.edge, p.edge, p.edge)
        val host = p.host
        if (host != null) { val r = outer(p); front.move(host, r.left, r.top, r.width(), r.height()); return }
        val lp = p.layoutParams as? FrameLayout.LayoutParams ?: return
        p.translationX = (p.px - p.edge).toFloat(); p.translationY = (p.py - p.edge).toFloat()
        if (lp.width != p.pw + 2 * p.edge || lp.height != p.ph + 2 * p.edge) { lp.width = p.pw + 2 * p.edge; lp.height = p.ph + 2 * p.edge; p.layoutParams = lp }
    }
    private var lastHeaderTap = 0L
    private fun openWindow(key: String, title: String, wDp: Int, hDp: Int, sidebar: Boolean = false, lights: Boolean = true, content: (LinearLayout, DeskPalette) -> Unit) {
        if (windows[key] != null) { raise(key); return }
        if (canvas.width <= 0 || canvas.height <= 0) { canvas.post { if (!isFinishing) openWindow(key, title, wDp, hDp, sidebar, lights, content) }; return }
        val pal = DeskPalette(desk.dark)
        val pane = Pane(this, dp(12)) { if (windows[key]?.visibility == View.VISIBLE) raise(key) }
        val frame = pane.face.apply { background = pal.body(this@DesktopActivity, MX.windowRadius(desk.windows)); clipToOutline = true; isClickable = true; contentDescription = title }
        if (sidebar) frame.addView(View(this).apply { val r = dp(MX.windowRadius(desk.windows)).toFloat(); background = GradientDrawable().apply { setColor(pal.sidebar); cornerRadii = floatArrayOf(r, r, 0f, 0f, 0f, 0f, r, r) } }, FrameLayout.LayoutParams(dp(MX.SIDEBAR_W), -1))
        val col = Ui.column(this)
        var saved: Rect? = null
        fun toggleMax() {
            val s = saved
            if (s == null) { saved = Rect(pane.px, pane.py, pane.px + pane.pw, pane.py + pane.ph); place(pane, 0, 0, canvas.width, canvas.height) }
            else { saved = null; place(pane, s.left, s.top, s.width(), s.height()) }
        }
        val header = windowChrome(this, desk.windows, pal, title, null, true,
            onClose = { closeWindow(key) }, onMin = { hide(key) }, onMax = { toggleMax() }, sidebar = sidebar, showLights = lights || desk.windows)
        var sx = 0f; var sy = 0f; var bx = 0; var by = 0
        fun follow(e: MotionEvent) {
            when (e.actionMasked) {
                MotionEvent.ACTION_MOVE -> if (saved == null) place(pane, bx + (e.rawX - sx).toInt(), by + (e.rawY - sy).toInt(), pane.pw, pane.ph)
                MotionEvent.ACTION_UP -> {
                    if (e.eventTime - e.downTime < 300 && abs(e.rawX - sx) < 6 && abs(e.rawY - sy) < 6 && e.eventTime - lastHeaderTap < 400) toggleMax()
                    lastHeaderTap = e.eventTime
                }
            }
        }
        header.setOnTouchListener { _, e ->
            if (e.actionMasked == MotionEvent.ACTION_DOWN) {
                sx = e.rawX; sy = e.rawY; bx = pane.px; by = pane.py
                // Đang nằm dưới ứng dụng: nổi lên ngay khi nhấn. Chuyển lớp làm mất cử chỉ, nên Desktop giữ cử chỉ tới khi thả.
                if (pane.host == null) { if (appsOnTop()) gesture = { follow(it) }; raise(key) }
            } else if (gesture == null) follow(e)
            true
        }
        col.addView(header, LinearLayout.LayoutParams(-1, dp(if (sidebar && !desk.windows) MX.HEADER_SIDE else MX.header(desk.windows))))
        val body = Ui.column(this)
        content(body, pal)
        col.addView(body, LinearLayout.LayoutParams(-1, 0, 1f))
        frame.addView(col, FrameLayout.LayoutParams(-1, -1))
        if (desk.resize) edges(pane) { saved = null }
        val w = if (onPhone) canvas.width - dp(24) else min(dp(wDp), canvas.width)
        val h = if (onPhone) canvas.height - dp(8) else min(dp(hDp), canvas.height)
        canvas.addView(pane, FrameLayout.LayoutParams(w, h, Gravity.TOP or Gravity.START))
        windows[key] = pane
        val shift = if (onPhone) 0 else windows.size - 1
        place(pane, max(0, (canvas.width - w) / 2 + dp(20) * shift), max(0, (canvas.height - h) / 2 + dp(16) * shift - dp(if (onPhone) 0 else 12)), w, h)
        raise(key)
    }
    /** Kéo cạnh hoặc góc để đổi cỡ cửa sổ DroidDesk (Figma C7): khung nét đứt đi theo chuột, thả ra mới đổi cỡ. */
    private fun edges(pane: Pane, onResize: () -> Unit) = WindowResize.SIDES.forEach { side ->
        val strip = EdgeStrip(this, side, dp(24)); val k = dp(12)
        var sx = 0f; var sy = 0f; var start = IntArray(4); var which = 0; var last: IntArray? = null
        guide.watch(strip)
        strip.setOnTouchListener { _, e ->
            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> { sx = e.rawX; sy = e.rawY; which = strip.edgesAt(e.x, e.y); start = intArrayOf(pane.px, pane.py, pane.px + pane.pw, pane.py + pane.ph); last = null }
                MotionEvent.ACTION_MOVE -> {
                    val n = WindowResize.apply(start, which, (e.rawX - sx).toInt(), (e.rawY - sy).toInt(), dp(320), dp(200), intArrayOf(0, 0, canvas.width, canvas.height), 0)
                    val at = IntArray(2).also { canvas.getLocationOnScreen(it) }
                    last = n; guide.drag(Rect(at[0] + n[0], at[1] + n[1], at[0] + n[2], at[1] + n[3]), e.rawX, e.rawY, which)
                }
                MotionEvent.ACTION_UP -> { guide.hide(); last?.let { n -> onResize(); place(pane, n[0], n[1], n[2] - n[0], n[3] - n[1]) } }
                MotionEvent.ACTION_CANCEL -> guide.hide()
            }
            true
        }
        pane.addStrip(strip, when (side) {
            WindowResize.TOP -> FrameLayout.LayoutParams(-1, k, Gravity.TOP)
            WindowResize.BOTTOM -> FrameLayout.LayoutParams(-1, k, Gravity.BOTTOM)
            WindowResize.LEFT -> FrameLayout.LayoutParams(k, -1, Gravity.START)
            else -> FrameLayout.LayoutParams(k, -1, Gravity.END)
        })
    }

    // ---------- mở ứng dụng Android ----------
    internal fun launchApp(app: AppEntry, split: Boolean = false) {
        if (!verifySessionDisplay()) return
        // Đã mở thành cửa sổ: đưa cửa sổ đó lên trước thay vì mở thêm (đa nhiệm như máy tính).
        frames?.taskFor(app.component.packageName)?.let { task -> frames?.focus(task); sinkAll(); hide("apps"); return }
        val windowed = freeformOn() && !onPhone
        val bounds = if (windowed) appBounds() else null
        bounds?.let { frames?.want(app.component.packageName, it) }
        val intent = app.intent().apply { if (split) addFlags(Intent.FLAG_ACTIVITY_LAUNCH_ADJACENT) }
        when (val result = engine.launch(intent, requestedDisplay, if (windowed) WindowPreset.CENTER else WindowPreset.SYSTEM, bounds, windowed)) {
            LaunchResult.Started -> {
                sinkAll(); shortcuts.record(app); launched += app.component.flattenToString(); refreshDockApps()
                hide("apps")
                if (!windowed && !onPhone) note("Đã mở ${app.name} toàn màn hình · chuột phải để quay lại Desktop.")
            }
            is LaunchResult.Blocked -> note(result.reason)
        }
    }
    private fun appBounds(): Rect? {
        val area = workArea(); if (area.width() <= 0 || area.height() <= 0) return null
        val top = area.top + dp(MX.header(desk.windows)) + dp(MX.S4); val bottom = area.bottom - dp(MX.S2)
        val ww = (area.width() * 0.56f).toInt(); val wh = min((area.height() * 0.78f).toInt(), bottom - top)
        val step = dp(MX.S8) * (cascade++ % 5)
        val left = area.left + (area.width() - ww) / 2 - dp(72) + step; val t = top + step / 2
        return Rect(left, t, left + ww, min(bottom, t + wh))
    }

    // ---------- bật đa nhiệm (Figma C1): hỏi một lần khi mở Desktop ----------
    private fun askFreeform() {
        if (alert != null || desk.bannerDismissed || !isPcDisplay() || (freeformOn() && Settings.canDrawOverlays(this))) return
        showFreeformAlert()
    }
    internal fun showFreeformAlert() {
        val pal = DeskPalette(desk.dark)
        val card = Ui.column(this).apply { background = pal.body(this@DesktopActivity, 28); elevation = dp(32).toFloat(); setPadding(dp(20), dp(20), dp(20), dp(16)); isClickable = true }
        card.addView(deskText(this, "Bật đa nhiệm cửa sổ?", 16f, pal.text, true))
        val why = "Mở ứng dụng thành cửa sổ để dùng nhiều ứng dụng cùng lúc. DroidDesk trên máy tính sẽ bật “cửa sổ dạng tự do” trong Tùy chọn nhà phát triển, cho phép DroidDesk vẽ thanh tiêu đề, rồi mở lại Desktop."
        card.addView(deskText(this, why, 14f, pal.muted).apply { maxLines = 8; setPadding(0, dp(8), 0, dp(16)) })
        val row = Ui.row(this)
        fun button(label: String, main: Boolean, action: () -> Unit) = deskText(this, label, 14f, if (main) Color.WHITE else pal.text, true).apply {
            gravity = Gravity.CENTER; isClickable = true; isFocusable = true
            background = if (main) DeskPalette.blueGradient(this@DesktopActivity, 20) else Ui.shape(this@DesktopActivity, pal.control, 20); setOnClickListener { action() }
        }
        fun close() { alert?.let { canvas.removeView(it) }; alert = null }
        row.addView(button("Để sau", false) { desk.bannerDismissed = true; close() }, LinearLayout.LayoutParams(0, dp(40), 1f).apply { rightMargin = dp(8) })
        row.addView(button("Bật", true) {
            close()
            if (sendPc("com.droiddesk.freeform")) note("Đã gửi yêu cầu. Desktop sẽ mở lại trong giây lát.")
            else panels.showText("Đa nhiệm", "Chỉ bật được khi Desktop mở từ DroidDesk trên máy tính. Hoặc bật tay: Cài đặt › Tùy chọn nhà phát triển › Bật cửa sổ dạng tự do.")
        }, LinearLayout.LayoutParams(0, dp(40), 1f))
        card.addView(row, LinearLayout.LayoutParams(-1, -2))
        close(); alert = card
        canvas.addView(card, FrameLayout.LayoutParams(dp(340), -2, Gravity.CENTER))
    }

    // ---------- tệp ----------
    internal fun startOnDesk(intent: Intent, fail: String) {
        val windowed = freeformOn() && !onPhone
        val r = engine.launch(intent, requestedDisplay, if (windowed) WindowPreset.CENTER else WindowPreset.SYSTEM, if (windowed) appBounds() else null, windowed)
        if (r is LaunchResult.Blocked) note(fail + " (" + r.reason + ")")
    }
    internal fun browse(authority: String, root: String) {
        val view = Intent(Intent.ACTION_VIEW).setDataAndType(DocumentsContract.buildRootUri(authority, root), DocumentsContract.Root.MIME_TYPE_ITEM).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        if (view.resolveActivity(packageManager) != null) startOnDesk(view, "Không mở được thư mục") else pick("*/*")
    }
    @Suppress("DEPRECATION")
    internal fun pick(type: String) {
        try { startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(type), PICK_FILE) }
        catch (e: RuntimeException) { note("Không tìm thấy trình chọn tệp.") }
    }
    @Suppress("DEPRECATION")
    internal fun pickFolder() {
        val grant = Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION
        try { startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).addFlags(grant), PICK_FOLDER) }
        catch (e: RuntimeException) { note("Không tìm thấy trình chọn thư mục.") }
    }
    internal fun view(uri: android.net.Uri, type: String?) =
        startOnDesk(Intent(Intent.ACTION_VIEW).setDataAndType(uri, type ?: contentResolver.getType(uri) ?: "*/*").addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION), "Không có ứng dụng mở được tệp này")
    internal fun shareWithPc() {
        if (sendPc("com.droiddesk.files", needFiles = true)) note("Đã mở Tệp trên máy tính để chép qua lại.")
        else panels.showText("Chép với máy tính", "Chép tệp giữa điện thoại và máy tính khi Desktop mở từ DroidDesk trên máy tính.")
    }
    @Deprecated("Platform result API")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        val uri = data?.data ?: return
        if (resultCode != RESULT_OK) return
        if (requestCode == PICK_FILE) view(uri, null)
        if (requestCode == PICK_FOLDER) {
            runCatching { contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) }
            desk.folder = uri.toString(); closeWindow("files"); openFiles()
        }
    }

    companion object { const val OPEN = "open"; private const val PICK_FILE = 1001; private const val PICK_FOLDER = 1002 }
}
