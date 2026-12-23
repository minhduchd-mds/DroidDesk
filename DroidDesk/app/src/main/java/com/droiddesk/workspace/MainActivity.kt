package com.droiddesk.workspace

import android.app.Activity
import android.app.AlertDialog
import android.content.*
import android.content.pm.ActivityInfo
import android.graphics.Color
import android.hardware.display.DisplayManager
import android.hardware.usb.UsbManager
import android.os.*
import android.provider.Settings
import android.view.*
import android.widget.*

/**
 * Màn hình DroidDesk trên điện thoại, xoay ngang (Figma Section G: G0, G8, G9).
 * Trái: logo, hình minh hoạ, trạng thái kết nối. Phải: mở Desktop trên máy tính / điện thoại, hai công tắc tự động, lối tắt.
 */
class MainActivity : Activity(), DisplayManager.DisplayListener {
    private lateinit var engine: DisplayEngine
    private val handler = Handler(Looper.getMainLooper())
    private var active = false; private var foreground = false; private var receiverRegistered = false; private var secondaryEntryAttempted = false
    private var shown = ""
    private val prefs by lazy { getSharedPreferences(PcLink.PREFS, MODE_PRIVATE) }
    private val attemptedDisplays = mutableSetOf<Int>()
    private val stableGate = StableDisplayGate()
    private fun dp(n: Int) = Ui.dp(this, n)
    private val poll = object : Runnable { override fun run() { if (active) { refresh(); maybeAutoLaunch(); handler.postDelayed(this, 1000) } } }
    private val usbReceiver = object : BroadcastReceiver() { override fun onReceive(context: Context?, intent: Intent?) { if (active) { ValidationStore.event("USB event ${intent?.action}"); refresh() } } }

    /** Trạng thái hiển thị, theo thứ tự ưu tiên. */
    internal enum class Link { RUNNING, READY, CABLE, NONE }
    internal fun link(): Link = when {
        PcBridge.running(filesDir) -> Link.RUNNING
        PcLink.shared.connected() -> Link.READY
        (registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))?.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0) ?: 0) == BatteryManager.BATTERY_PLUGGED_USB -> Link.CABLE
        else -> Link.NONE
    }

    // ---------- vòng đời ----------
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState); engine = DisplayEngine(this)
        if (currentDisplay() == Display.DEFAULT_DISPLAY) requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
        window.statusBarColor = 0; window.navigationBarColor = 0; Ui.underCutout(this); render()
    }
    @Suppress("DEPRECATION")
    private fun currentDisplay(): Int = (if (Build.VERSION.SDK_INT >= 30) runCatching { display?.displayId }.getOrNull() else null) ?: runCatching { windowManager.defaultDisplay.displayId }.getOrDefault(Display.DEFAULT_DISPLAY)
    override fun onStart() {
        super.onStart(); active = true; engine.manager.registerDisplayListener(this, handler)
        val filter = IntentFilter().apply { addAction(UsbManager.ACTION_USB_DEVICE_ATTACHED); addAction(UsbManager.ACTION_USB_DEVICE_DETACHED) }
        receiverRegistered = runCatching { if (Build.VERSION.SDK_INT >= 33) registerReceiver(usbReceiver, filter, Context.RECEIVER_NOT_EXPORTED) else @Suppress("UnspecifiedRegisterReceiverFlag") registerReceiver(usbReceiver, filter); true }.getOrDefault(false)
        handler.post(poll)
    }
    override fun onResume() {
        super.onResume(); foreground = true; val id = currentDisplay()
        // Mở trên màn hình phụ (máy tính qua DroidDesk, màn hình ngoài): vào thẳng Desktop.
        if (id > Display.DEFAULT_DISPLAY && !secondaryEntryAttempted) {
            secondaryEntryAttempted = true
            try {
                // Desktop phải là tác vụ RIÊNG: chung tác vụ với màn hình này thì mở DroidDesk trên điện thoại sẽ kéo cả Desktop về, máy tính thành đen.
                startActivity(desktopIntent(id).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NEW_DOCUMENT), android.app.ActivityOptions.makeBasic().setLaunchDisplayId(id).toBundle()); finish(); return
            } catch (e: RuntimeException) { toast("Android chặn Desktop trên màn hình này: ${e.javaClass.simpleName}") }
        }
        refresh(); maybeAutoLaunch()
    }
    override fun onPause() { foreground = false; stableGate.reset(); super.onPause() }
    override fun onStop() { active = false; handler.removeCallbacks(poll); engine.manager.unregisterDisplayListener(this); if (receiverRegistered) { unregisterReceiver(usbReceiver); receiverRegistered = false }; super.onStop() }
    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        @Suppress("DEPRECATION") if (hasFocus) window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or View.SYSTEM_UI_FLAG_FULLSCREEN or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
    }
    override fun onDisplayAdded(displayId: Int) { ValidationStore.event("display added $displayId"); refresh() }
    override fun onDisplayRemoved(displayId: Int) { ValidationStore.invalidate(displayId); ValidationStore.event("display removed $displayId"); stableGate.reset(); attemptedDisplays.remove(displayId); refresh() }
    override fun onDisplayChanged(displayId: Int) { refresh() }

    /** Màn hình ngoài thật (HDMI / USB-C), không tính màn hình ảo của máy tính. */
    private fun external(): List<Screen> = engine.screens().filter { !it.privateDisplay && it.state == Display.STATE_ON && !it.name.equals("scrcpy", true) }
    private fun maybeAutoLaunch() {
        if (!foreground || ValidationStore.target >= 0 || !prefs.getBoolean("auto_launch", false)) { stableGate.reset(); return }
        val eligible = external(); attemptedDisplays.retainAll(eligible.map { it.id }.toSet()); val s = eligible.singleOrNull()
        if (stableGate.ready(s?.let { "${it.id}:${it.width}:${it.height}:${it.hz}" }, SystemClock.elapsedRealtime()) && s != null && attemptedDisplays.add(s.id)) launch(s.id)
    }
    private fun toast(value: String) = Toast.makeText(this, value, Toast.LENGTH_LONG).show()
    private fun desktopIntent(id: Int) = Intent(this, DesktopActivity::class.java).setData(android.net.Uri.parse("droiddesk://desktop/$id")).putExtra("requested_display", id)
    private fun launch(id: Int, open: String? = null) {
        val intent = desktopIntent(id).putExtra(DesktopActivity.OPEN, open)
        if (id == Display.DEFAULT_DISPLAY) { startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP)); return }
        val r = engine.launch(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_DOCUMENT), id); if (r is LaunchResult.Blocked) toast(r.reason)
    }
    private fun openOnPc(link: Link) {
        if (link == Link.READY) { PcLink.shared.requestOpen(); toast("Máy tính đang mở Desktop…"); refresh(); return }
        AlertDialog.Builder(this).setTitle("Kết nối với máy tính")
            .setMessage((if (link == Link.CABLE) "Đã cắm cáp USB nhưng chưa thấy DroidDesk trên máy tính.\n\n" else "") + "1. Bật Gỡ lỗi USB trong Tùy chọn nhà phát triển.\n2. Cắm cáp USB truyền dữ liệu vào máy tính.\n3. Mở DroidDesk trên máy tính và chọn “Cho phép” trên điện thoại.\n\nDesktop sẽ tự mở trên máy tính.")
            .setPositiveButton("Tùy chọn nhà phát triển") { _, _ -> runCatching { startActivity(Intent(Settings.ACTION_APPLICATION_DEVELOPMENT_SETTINGS)) }.onFailure { toast("Hãy mở Tùy chọn nhà phát triển trong Cài đặt.") } }.setNegativeButton("Đóng", null).show()
    }

    // ---------- giao diện ----------
    private fun refresh() {
        if (!active) return
        val key = "${link()}|${PcLink.shared.name}|${PcLink.shared.waiting()}|${external().map { it.id }}"
        if (key != shown) { shown = key; render() }
    }
    private fun action(label: String, icon: Int, main: Boolean, danger: Boolean = false, go: () -> Unit): View = Ui.row(this).apply {
        val ink = if (main) Color.WHITE else if (danger) L.BAD else L.B2
        gravity = Gravity.CENTER; isClickable = true; isFocusable = true; contentDescription = label; setOnClickListener { go() }
        background = Ui.shape(this@MainActivity, if (main) L.B2 else Color.WHITE, 14).apply { if (!main) setStroke(dp(1), if (danger) L.BAD_LINE else L.BLUE_LINE) }
        addView(ImageView(this@MainActivity).apply { setImageDrawable(tinted(this@MainActivity, icon, ink)) }, LinearLayout.LayoutParams(dp(20), dp(20)).apply { rightMargin = dp(8) })
        addView(Ui.label(this@MainActivity, label, 14f, ink).apply { typeface = L.MEDIUM })
    }
    private fun toggle(title: String, sub: String, key: String): View = Ui.row(this).apply {
        val texts = Ui.column(this@MainActivity); texts.addView(Ui.label(this@MainActivity, title, 14f, L.INK).apply { typeface = L.MEDIUM }); texts.addView(Ui.label(this@MainActivity, sub, 12f, L.MUTE))
        addView(texts, LinearLayout.LayoutParams(0, -2, 1f))
        addView(blueSwitch(this@MainActivity, title, prefs.getBoolean(key, true)) { prefs.edit().putBoolean(key, it).apply() })
    }
    private fun render() {
        val link = link(); val screen = external().firstOrNull(); val pc = PcLink.shared.name
        val root = FrameLayout(this)
        root.addView(ImageView(this).apply { setImageDrawable(CoverDrawable(android.graphics.BitmapFactory.decodeResource(resources, R.drawable.wall_silk))); importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO }, FrameLayout.LayoutParams(-1, -1))
        val page = Ui.row(this).apply { setPadding(dp(24), dp(12), dp(24), dp(12)) }
        // Trái: thương hiệu và trạng thái.
        val left = Ui.column(this); val top = Ui.row(this)
        top.addView(ImageView(this).apply { setImageResource(R.drawable.logo_wide); adjustViewBounds = true; scaleType = ImageView.ScaleType.FIT_START; contentDescription = "DroidDesk" }, LinearLayout.LayoutParams(dp(170), dp(48)))
        top.addView(FrameLayout(this).apply { contentDescription = "Dò lại kết nối"; isClickable = true; isFocusable = true; setOnClickListener { shown = ""; refresh(); toast("Đang dò lại kết nối…") }; addView(ImageView(this@MainActivity).apply { setImageDrawable(tinted(this@MainActivity, R.drawable.ic_refresh, L.B2)) }, FrameLayout.LayoutParams(dp(16), dp(16), Gravity.CENTER)) }, LinearLayout.LayoutParams(dp(48), dp(48)))
        left.addView(top)
        left.addView(ImageView(this).apply { setImageResource(R.drawable.hero_wide); scaleType = ImageView.ScaleType.FIT_CENTER; importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO }, LinearLayout.LayoutParams(-1, 0, 1f).apply { topMargin = dp(4); bottomMargin = dp(8) })
        val (title, sub) = when (link) {
            Link.RUNNING -> "Desktop đang chạy" to listOf(pc.ifEmpty { "Máy tính" }, "USB").joinToString("  ·  ")
            Link.READY -> "Đã kết nối" to (pc.ifEmpty { "Máy tính" } + if (PcLink.shared.waiting()) "  ·  đang mở Desktop…" else "  ·  sẵn sàng")
            Link.CABLE -> "Đã cắm cáp USB" to "Mở DroidDesk trên máy tính để tiếp tục"
            Link.NONE -> (if (screen != null) "Có màn hình ngoài" else "Chưa kết nối") to (screen?.let { "${it.name}  ·  ${it.width} × ${it.height}" } ?: "Cắm cáp USB vào máy tính")
        }
        val good = link == Link.RUNNING || link == Link.READY
        left.addView(Ui.column(this).apply {
            background = lightCard(this@MainActivity, 18); elevation = dp(2).toFloat(); setPadding(dp(16), dp(12), dp(16), dp(12))
            addView(Ui.row(this@MainActivity).apply { addView(ImageView(this@MainActivity).apply { setImageDrawable(tinted(this@MainActivity, R.drawable.ic_usb, if (good) L.OK else L.B2)) }, LinearLayout.LayoutParams(dp(20), dp(20)).apply { rightMargin = dp(8) }); addView(Ui.label(this@MainActivity, title, 17f, if (good) L.OK_TEXT else L.INK).apply { typeface = L.MEDIUM }) })
            addView(Ui.label(this@MainActivity, sub, 13f, L.MUTE).apply { setPadding(0, dp(4), 0, 0) })
        }, LinearLayout.LayoutParams(-1, -2))
        page.addView(left, LinearLayout.LayoutParams(0, -1, 44f).apply { rightMargin = dp(32) })
        // Phải: hành động chính, tự động, lối tắt.
        val right = Ui.column(this).apply { gravity = Gravity.CENTER_VERTICAL }; val gap = { h: Int -> LinearLayout.LayoutParams(-1, h).apply { bottomMargin = dp(10) } }
        if (link == Link.RUNNING) right.addView(action("Ngắt kết nối", R.drawable.ic_usb, main = false, danger = true) { if (PcBridge.send(filesDir, PcLink.CLOSE)) toast("Đang đóng Desktop trên máy tính…") else toast("Máy tính không còn kết nối.") }, gap(dp(46)))
        else right.addView(action("Mở Desktop trên máy tính", R.drawable.ic_monitor, main = screen == null || good) { openOnPc(link) }, gap(dp(46)))
        if (screen != null) right.addView(action("Mở Desktop trên ${screen.name.take(16)}", R.drawable.ic_cast, main = !good) { launch(screen.id) }, gap(dp(46)))
        right.addView(action("Mở Desktop trên điện thoại", R.drawable.ic_phone, main = false) { launch(Display.DEFAULT_DISPLAY) }, gap(dp(46)))
        right.addView(Ui.column(this).apply {
            background = lightCard(this@MainActivity, 18); elevation = dp(2).toFloat(); setPadding(dp(16), 0, dp(12), 0)
            addView(toggle("Tự động kết nối", "Chỉ với máy tính đã tin cậy", PcLink.AUTO_CONNECT), LinearLayout.LayoutParams(-1, dp(56))); addView(View(this@MainActivity).apply { setBackgroundColor(L.LINE) }, LinearLayout.LayoutParams(-1, dp(1)))
            addView(toggle("Tự động mở Desktop", "Trên máy tính sau khi kết nối", PcLink.AUTO_OPEN), LinearLayout.LayoutParams(-1, dp(56)))
        }, gap(-2))
        val links = Ui.row(this)
        listOf(Triple("Ứng dụng", R.drawable.ic_grid, "apps"), Triple("Trình chiếu", R.drawable.ic_cast, "control"), Triple("Tệp tin", R.drawable.ic_folder, "files"), Triple("Đa nhiệm", R.drawable.ic_layers, "split"), Triple("Cài đặt", R.drawable.ic_settings, "settings")).forEach { (label, icon, open) ->
            links.addView(Ui.column(this).apply {
                gravity = Gravity.CENTER_HORIZONTAL; isClickable = true; isFocusable = true; contentDescription = label; setOnClickListener { launch(Display.DEFAULT_DISPLAY, open) }
                addView(FrameLayout(this@MainActivity).apply { background = lightCard(this@MainActivity, 14); elevation = dp(2).toFloat(); addView(ImageView(this@MainActivity).apply { setImageDrawable(tinted(this@MainActivity, icon, L.B2)) }, FrameLayout.LayoutParams(dp(22), dp(22), Gravity.CENTER)) }, LinearLayout.LayoutParams(dp(44), dp(44)))
                addView(Ui.label(this@MainActivity, label, 12f, L.INK).apply { typeface = L.MEDIUM; gravity = Gravity.CENTER; setPadding(0, dp(4), 0, 0) })
            }, LinearLayout.LayoutParams(0, -2, 1f))
        }
        right.addView(links, LinearLayout.LayoutParams(-1, -2))
        page.addView(ScrollView(this).apply { isFillViewport = true; isVerticalScrollBarEnabled = false; clipChildren = false; addView(right) }, LinearLayout.LayoutParams(0, -1, 56f))
        root.addView(page, FrameLayout.LayoutParams(-1, -1)); setContentView(root); Ui.safeInsets(root.getChildAt(1).let { p -> FrameLayout(this).also { w -> root.removeView(p); w.addView(p); root.addView(w) } })
    }
}
