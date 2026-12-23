package com.droiddesk.workspace

import android.app.Activity
import android.app.ActivityOptions
import android.app.AlertDialog
import android.content.Intent
import android.content.IntentFilter
import android.graphics.Color
import android.graphics.Rect
import android.graphics.drawable.GradientDrawable
import android.hardware.display.DisplayManager
import android.net.Uri
import android.os.BatteryManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.DocumentsContract
import android.provider.Settings
import android.text.Editable
import android.text.TextWatcher
import android.view.*
import android.view.inputmethod.EditorInfo
import android.widget.*
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/**
 * Desktop DroidDesk trên màn hình ngoài / máy tính.
 * Hai kiểu: macOS (thanh trên + Dock nổi, nút đèn giao thông) và Windows (thanh tác vụ dưới, nút — □ ✕).
 * Ứng dụng Android mở thành cửa sổ khi điện thoại bật "cửa sổ tự do"; nếu không thì mở toàn màn hình.
 */
open class DesktopActivity : Activity(), DisplayManager.DisplayListener {
    private lateinit var engine: DisplayEngine
    private lateinit var desk: DeskPrefs
    private lateinit var canvas: FrameLayout
    private lateinit var dockRow: LinearLayout
    private var clockView: TextView? = null
    private var dateView: TextView? = null
    private var batteryView: ImageView? = null
    private var bellDot: View? = null
    private var banner: View? = null
    private val windows = linkedMapOf<String, FrameLayout>()
    private val dockItems = mutableMapOf<String, View>()
    private val messages = ArrayDeque<String>()
    private val launched = linkedSetOf<String>()
    private var requestedDisplay = Display.DEFAULT_DISPLAY
    private val prefs by lazy { getSharedPreferences("workspace", MODE_PRIVATE) }
    private val shortcuts by lazy { ShortcutStore(this) }
    private val handler = Handler(Looper.getMainLooper())
    private var preset = WindowPreset.SYSTEM
    private var cascade = 0
    private val vi = Locale("vi", "VN")
    private val tick = object : Runnable {
        override fun run() {
            clockView?.text = SimpleDateFormat("HH:mm", vi).format(Date())
            dateView?.text = SimpleDateFormat(if (::desk.isInitialized && desk.windows) "dd/MM/yyyy" else "EEE, d 'thg' M", vi).format(Date())
            batteryView?.setImageDrawable(LineIcon("battery", Color.WHITE, batteryLevel()))
            handler.postDelayed(this, 20_000)
        }
    }

    private fun dp(n: Int) = Ui.dp(this, n)
    @Suppress("DEPRECATION")
    private fun displayId(): Int =
        (if (android.os.Build.VERSION.SDK_INT >= 30) runCatching { display?.displayId }.getOrNull() else null)
            ?: runCatching { windowManager.defaultDisplay.displayId }.getOrDefault(Display.INVALID_DISPLAY)

    // ---------- vòng đời ----------
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        preset = WindowPreset.values().getOrElse(prefs.getInt("preset", 0)) { WindowPreset.SYSTEM }
        desk = DeskPrefs(this)
        requestedDisplay = if (this is SecondaryHomeActivity) displayId() else intent.getIntExtra("requested_display", Display.DEFAULT_DISPLAY)
        engine = DisplayEngine(this)
        if (this is SecondaryHomeActivity && requestedDisplay == Display.DEFAULT_DISPLAY) { finish(); return }
        window.statusBarColor = Color.TRANSPARENT; window.navigationBarColor = Color.TRANSPARENT
        buildDesktop()
    }

    private fun buildDesktop() {
        windows.clear(); dockItems.clear(); banner = null
        val root = FrameLayout(this)
        root.addView(ImageView(this).apply { setImageDrawable(wallpaper()); scaleType = ImageView.ScaleType.CENTER_CROP; importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO }, FrameLayout.LayoutParams(-1, -1))
        val column = Ui.column(this)
        if (!desk.windows) column.addView(topBar(), LinearLayout.LayoutParams(-1, dp(46)))
        canvas = FrameLayout(this).apply { clipChildren = false }
        canvas.setOnClickListener { } // nhấn nền Desktop không làm gì, cửa sổ ứng dụng vẫn ở dưới Dock
        column.addView(canvas, LinearLayout.LayoutParams(-1, 0, 1f))
        column.addView(if (desk.windows) taskbar() else dock(), LinearLayout.LayoutParams(-1, if (desk.windows) dp(54) else dp(112)))
        root.addView(column, FrameLayout.LayoutParams(-1, -1))
        setContentView(root)
        Ui.safeInsets(root)
        canvas.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> windows.values.forEach { clamp(it) } }
        refreshDockApps()
        handler.post { maybeShowFreeformBanner() }
    }

    override fun onStart() { super.onStart(); if (isFinishing) return; engine.manager.registerDisplayListener(this, handler); handler.post(tick) }
    override fun onResume() { super.onResume(); if (verifySessionDisplay()) refreshDockApps() }
    override fun onWindowFocusChanged(hasFocus: Boolean) { super.onWindowFocusChanged(hasFocus); if (hasFocus) verifySessionDisplay() }
    override fun onStop() { handler.removeCallbacks(tick); engine.manager.unregisterDisplayListener(this); super.onStop() }
    override fun onDisplayAdded(displayId: Int) = Unit
    override fun onDisplayChanged(displayId: Int) = Unit
    override fun onDisplayRemoved(displayId: Int) { if (displayId == requestedDisplay && displayId != Display.DEFAULT_DISPLAY) finishAndRemoveTask() }

    private fun verifySessionDisplay(): Boolean {
        if (isFinishing) return false
        if (requestedDisplay == displayId() && engine.manager.getDisplay(requestedDisplay)?.isValid == true) return true
        Toast.makeText(this, "Phiên Desktop đã đóng vì màn hình đã thay đổi.", Toast.LENGTH_LONG).show()
        finishAndRemoveTask(); return false
    }

    override fun onKeyShortcut(keyCode: Int, event: KeyEvent): Boolean {
        if (event.isCtrlPressed || event.isMetaPressed) when (keyCode) {
            KeyEvent.KEYCODE_K -> { openApps(); return true }
            KeyEvent.KEYCODE_COMMA -> { openSettings("general"); return true }
            KeyEvent.KEYCODE_SPACE -> if (event.isShiftPressed) { openApps(); return true }
            KeyEvent.KEYCODE_F -> if (event.isShiftPressed) { openFiles(); return true }
            KeyEvent.KEYCODE_W -> { windows.entries.lastOrNull { it.value.visibility == View.VISIBLE }?.let { closeWindow(it.key) }; return true }
        }
        return super.onKeyShortcut(keyCode, event)
    }

    @Deprecated("Legacy Back API")
    override fun onBackPressed() {
        val top = windows.entries.lastOrNull { it.value.visibility == View.VISIBLE }
        if (top != null) closeWindow(top.key) else note("Đang ở Desktop · dùng Cài đặt › Nâng cao › Đóng Desktop để thoát.")
    }

    // ---------- tiện ích ----------
    private fun wallpaper(): android.graphics.drawable.Drawable {
        val choice = desk.wallpaper
        if (choice == 2) return AuroraWallpaper(0)
        val res = if (choice == 1 || (choice == 0 && desk.dark)) R.drawable.wall_dark else R.drawable.wall_light
        return runCatching { CoverDrawable(android.graphics.BitmapFactory.decodeResource(resources, res)) }.getOrElse { AuroraWallpaper(0) }
    }
    private fun batteryLevel(): Float {
        val i = registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED)) ?: return 1f
        val l = i.getIntExtra(BatteryManager.EXTRA_LEVEL, -1); val s = i.getIntExtra(BatteryManager.EXTRA_SCALE, 100)
        return if (l < 0 || s <= 0) 1f else l.toFloat() / s
    }
    private fun deviceName(): String =
        runCatching { Settings.Global.getString(contentResolver, "device_name") }.getOrNull()?.takeIf { it.isNotBlank() }
            ?: "${android.os.Build.MANUFACTURER.replaceFirstChar { it.uppercase() }} ${android.os.Build.MODEL}"
    private fun note(text: String) {
        messages.addFirst(SimpleDateFormat("HH:mm", vi).format(Date()) + "  " + text); while (messages.size > 20) messages.removeLast()
        bellDot?.visibility = View.VISIBLE
        if (!desk.notify || !::canvas.isInitialized) return
        val p = DeskPalette(true)
        val v = deskText(this, text, 13f, p.text).apply { maxLines = 3; gravity = Gravity.CENTER; setPadding(dp(18), dp(10), dp(18), dp(10)); background = p.body(this@DesktopActivity, 16); elevation = dp(8).toFloat() }
        canvas.addView(v, FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL).apply { bottomMargin = dp(14) })
        handler.postDelayed({ canvas.removeView(v) }, 3500)
    }
    private fun isPcDisplay() = requestedDisplay != Display.DEFAULT_DISPLAY && engine.manager.getDisplay(requestedDisplay)?.name?.equals("scrcpy", true) == true
    private fun freeformOn(): Boolean = engine.supportsFreeform ||
        runCatching { Settings.Global.getInt(contentResolver, "enable_freeform_support", 0) != 0 }.getOrDefault(false)

    /** Gửi yêu cầu cho DroidDesk trên máy tính qua cầu nối cục bộ (chỉ khi Desktop mở từ máy tính). */
    private fun sendPc(request: String, needFiles: Boolean = false): Boolean = runCatching {
        val marker = java.io.File(filesDir, "pc-window-session")
        val token = marker.readText().trim()
        val age = System.currentTimeMillis() - marker.lastModified()
        require(token.matches(Regex("[a-f0-9]{32}")) && age in 0L..20_000L)
        if (needFiles) require(java.io.File(filesDir, "pc-files-capability").readText().trim() == token)
        val queue = java.io.File(filesDir, "pc-window-requests")
        require(queue.length() < 48_000L)
        queue.appendText("$token|" + java.util.UUID.randomUUID() + "|$request\n")
    }.isSuccess

    // ---------- thanh trên (macOS) ----------
    private fun topBar(): View {
        val bar = Ui.row(this).apply {
            setPadding(dp(22), 0, dp(20), 0)
            background = GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, intArrayOf(0xF00A1838.toInt(), 0xD90B1C40.toInt()))
        }
        bar.addView(brand(), LinearLayout.LayoutParams(-2, -1))
        bar.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f))
        bar.addView(bell(), LinearLayout.LayoutParams(dp(34), dp(34)))
        bar.addView(divider(), LinearLayout.LayoutParams(dp(1), dp(20)).apply { setMargins(dp(10), 0, dp(12), 0) })
        bar.addView(lineIcon(this, "phone", Color.WHITE, 18))
        bar.addView(deskText(this, "Kết nối: " + deviceName(), 13f, Color.WHITE).apply { setPadding(dp(6), 0, 0, 0); isClickable = true; setOnClickListener { openSettings("connect") } })
        bar.addView(divider(), LinearLayout.LayoutParams(dp(1), dp(20)).apply { setMargins(dp(14), 0, dp(14), 0) })
        bar.addView(lineIcon(this, "wifi", Color.WHITE, 19).apply { setOnClickListener { openSettings("connect") } })
        bar.addView(lineIcon(this, "volume", Color.WHITE, 19).apply { setOnClickListener { openSettings("sound") } }, LinearLayout.LayoutParams(dp(19), dp(19)).apply { leftMargin = dp(12) })
        batteryView = lineIcon(this, "battery", Color.WHITE, 22, batteryLevel())
        bar.addView(batteryView, LinearLayout.LayoutParams(dp(22), dp(22)).apply { leftMargin = dp(12) })
        dateView = deskText(this, "", 13f, Color.WHITE).apply { setPadding(dp(16), 0, 0, 0) }
        clockView = deskText(this, "", 13f, Color.WHITE, true).apply { setPadding(dp(10), 0, 0, 0) }
        bar.addView(dateView); bar.addView(clockView)
        return bar
    }
    private fun brand(): View = Ui.row(this).apply {
        addView(ImageView(this@DesktopActivity).apply { setImageResource(R.drawable.mark); contentDescription = "DroidDesk" }, LinearLayout.LayoutParams(dp(30), dp(30)))
        addView(TextView(this@DesktopActivity).apply {
            val s = android.text.SpannableString("DroidDesk")
            s.setSpan(android.text.style.ForegroundColorSpan(0xFF4C9BFF.toInt()), 5, 9, 0)
            text = s; textSize = 18f; setTextColor(Color.WHITE); setTypeface(L.MEDIUM, android.graphics.Typeface.BOLD); setPadding(dp(8), 0, 0, 0)
        })
        isClickable = true; setOnClickListener { openApps() }
    }
    private fun divider() = View(this).apply { setBackgroundColor(0x40FFFFFF) }
    private fun bell(): View = FrameLayout(this).apply {
        isClickable = true; contentDescription = "Thông báo"; setOnClickListener { showNotifications() }
        addView(lineIcon(this@DesktopActivity, "bell", Color.WHITE, 19), FrameLayout.LayoutParams(dp(19), dp(19), Gravity.CENTER))
        bellDot = View(this@DesktopActivity).apply { background = Ui.shape(this@DesktopActivity, 0xFFFF4D4F.toInt(), 99); visibility = View.GONE }
        addView(bellDot, FrameLayout.LayoutParams(dp(7), dp(7), Gravity.CENTER).apply { leftMargin = dp(7); bottomMargin = dp(8) })
    }

    // ---------- Dock (macOS) ----------
    private fun dock(): View {
        val wrap = FrameLayout(this).apply { setPadding(0, dp(6), 0, dp(14)); clipChildren = false; clipToPadding = false }
        val bar = Ui.row(this).apply {
            setPadding(dp(18), dp(8), dp(18), dp(8))
            background = GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, intArrayOf(0x47FFFFFF, 0x2EFFFFFF)).apply { cornerRadius = dp(30).toFloat(); setStroke(dp(1), 0x73FFFFFF) }
            elevation = dp(10).toFloat()
        }
        listOf(Triple("desktop", "Desktop", { showDesktop() }), Triple("apps", "Ứng dụng", { openApps() }), Triple("files", "Tệp tin", { openFiles() }), Triple("settings", "Cài đặt", { openSettings("general") })).forEachIndexed { i, (k, t, a) ->
            if (i > 0) bar.addView(View(this).apply { setBackgroundColor(0x33FFFFFF) }, LinearLayout.LayoutParams(dp(1), dp(46)).apply { setMargins(dp(8), 0, dp(8), 0) })
            val item = dockItem(k, t, a); dockItems[k] = item; bar.addView(item, LinearLayout.LayoutParams(dp(96), dp(84)))
        }
        dockRow = Ui.row(this); bar.addView(dockRow, LinearLayout.LayoutParams(-2, dp(84)))
        wrap.addView(bar, FrameLayout.LayoutParams(-2, -2, Gravity.CENTER))
        return wrap
    }
    private fun dockItem(kind: String, title: String, action: () -> Unit): View = FrameLayout(this).apply {
        contentDescription = title; isClickable = true; isFocusable = true; tooltipText = title; setOnClickListener { action() }
        val col = Ui.column(this@DesktopActivity).apply { gravity = Gravity.CENTER }
        col.addView(ImageView(this@DesktopActivity).apply { setImageDrawable(GlossIcon.dock(kind)) }, LinearLayout.LayoutParams(dp(56), dp(56)))
        col.addView(deskText(this@DesktopActivity, title, 13f, Color.WHITE, true).apply { gravity = Gravity.CENTER; setShadowLayer(3f, 0f, 1f, 0x66000000) })
        addView(col, FrameLayout.LayoutParams(-1, -1))
        val glow = View(this@DesktopActivity).apply { tag = "glow"; background = GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT, intArrayOf(0x003D8BFF, 0xFF6FB6FF.toInt(), 0x003D8BFF)).apply { cornerRadius = dp(2).toFloat() }; visibility = View.INVISIBLE }
        addView(glow, FrameLayout.LayoutParams(dp(56), dp(3), Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL).apply { bottomMargin = -dp(2) })
    }

    // ---------- Thanh tác vụ (Windows) ----------
    private fun taskbar(): View {
        val bar = FrameLayout(this).apply { background = GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, intArrayOf(0xEB15233F.toInt(), 0xF20E1A33.toInt())) }
        bar.addView(View(this).apply { setBackgroundColor(0x26FFFFFF) }, FrameLayout.LayoutParams(-1, dp(1), Gravity.TOP))
        val center = Ui.row(this).apply { gravity = Gravity.CENTER }
        center.addView(FrameLayout(this).apply {
            contentDescription = "Bắt đầu"; tooltipText = "Bắt đầu"; isClickable = true; setOnClickListener { openApps() }
            addView(ImageView(this@DesktopActivity).apply { setImageResource(R.drawable.mark) }, FrameLayout.LayoutParams(dp(30), dp(30), Gravity.CENTER))
            pressable(this@DesktopActivity, this, DeskPalette(true), 6)
        }, LinearLayout.LayoutParams(dp(46), dp(44)))
        listOf(Triple("desktop", "Desktop", { showDesktop() }), Triple("apps", "Ứng dụng", { openApps() }), Triple("files", "Tệp tin", { openFiles() }), Triple("settings", "Cài đặt", { openSettings("general") })).forEach { (k, t, a) ->
            val item = FrameLayout(this).apply {
                contentDescription = t; tooltipText = t; setOnClickListener { a() }
                addView(ImageView(this@DesktopActivity).apply { setImageDrawable(GlossIcon.dock(k)) }, FrameLayout.LayoutParams(dp(32), dp(32), Gravity.CENTER))
                addView(View(this@DesktopActivity).apply { tag = "glow"; background = Ui.shape(this@DesktopActivity, 0xFF6FB6FF.toInt(), 2); visibility = View.INVISIBLE }, FrameLayout.LayoutParams(dp(16), dp(3), Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL).apply { bottomMargin = dp(2) })
                pressable(this@DesktopActivity, this, DeskPalette(true), 6)
            }
            dockItems[k] = item; center.addView(item, LinearLayout.LayoutParams(dp(46), dp(44)).apply { leftMargin = dp(4) })
        }
        dockRow = Ui.row(this); center.addView(dockRow, LinearLayout.LayoutParams(-2, dp(44)))
        bar.addView(center, FrameLayout.LayoutParams(-2, -1, Gravity.CENTER))
        val tray = Ui.row(this).apply { setPadding(0, 0, dp(14), 0) }
        tray.addView(lineIcon(this, "wifi", Color.WHITE, 17).apply { setOnClickListener { openSettings("connect") } })
        tray.addView(lineIcon(this, "volume", Color.WHITE, 17).apply { setOnClickListener { openSettings("sound") } }, LinearLayout.LayoutParams(dp(17), dp(17)).apply { leftMargin = dp(12) })
        batteryView = lineIcon(this, "battery", Color.WHITE, 20, batteryLevel())
        tray.addView(batteryView, LinearLayout.LayoutParams(dp(20), dp(20)).apply { leftMargin = dp(12) })
        val time = Ui.column(this).apply { gravity = Gravity.END; setPadding(dp(14), 0, dp(10), 0) }
        clockView = deskText(this, "", 12f, Color.WHITE).apply { gravity = Gravity.END }; dateView = deskText(this, "", 12f, Color.WHITE).apply { gravity = Gravity.END }
        time.addView(clockView); time.addView(dateView); tray.addView(time)
        tray.addView(bell(), LinearLayout.LayoutParams(dp(32), dp(32)))
        bar.addView(tray, FrameLayout.LayoutParams(-2, -1, Gravity.END))
        return bar
    }

    private fun refreshDockApps() {
        if (!::dockRow.isInitialized) return
        dockRow.removeAllViews()
        val apps = AppCatalog(this).list().associateBy { it.component.flattenToString() }
        val pinned = shortcuts.pinned()
        val shown = (pinned + shortcuts.recent()).distinct().take(6).mapNotNull { apps[it] }
        if (shown.isNotEmpty() && !desk.windows) dockRow.addView(View(this).apply { setBackgroundColor(0x33FFFFFF) }, LinearLayout.LayoutParams(dp(1), dp(46)).apply { setMargins(dp(10), 0, dp(10), 0) })
        val size = if (desk.windows) 30 else 50
        shown.forEach { app ->
            val id = app.component.flattenToString()
            val item = FrameLayout(this).apply {
                contentDescription = app.name; tooltipText = app.name + if (id in pinned) " · đã ghim" else ""
                isClickable = true; setOnClickListener { launchApp(app) }; setOnLongClickListener { togglePin(app); true }
                addView(ImageView(this@DesktopActivity).apply { setImageDrawable(app.icon) }, FrameLayout.LayoutParams(dp(size), dp(size), Gravity.CENTER))
                if (id in launched) addView(View(this@DesktopActivity).apply { background = Ui.shape(this@DesktopActivity, Color.WHITE, 3) }, FrameLayout.LayoutParams(dp(5), dp(5), Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL).apply { bottomMargin = dp(if (desk.windows) 2 else 4) })
            }
            dockRow.addView(item, LinearLayout.LayoutParams(dp(if (desk.windows) 46 else 66), -1).apply { leftMargin = dp(4) })
        }
        updateDockGlow()
    }
    private fun updateDockGlow() {
        val top = windows.entries.lastOrNull { it.value.visibility == View.VISIBLE }?.key
        dockItems.forEach { (k, v) -> v.findViewWithTag<View>("glow")?.visibility = if (k == (top ?: "desktop")) View.VISIBLE else View.INVISIBLE }
    }
    private fun togglePin(app: AppEntry) { note(if (shortcuts.toggle(app)) "Đã ghim ${app.name} vào Dock" else "Đã bỏ ghim ${app.name}"); refreshDockApps() }

    // ---------- cửa sổ trong Desktop ----------
    private fun showDesktop() { windows.values.forEach { it.visibility = View.GONE }; updateDockGlow() }
    private fun closeWindow(key: String) { windows.remove(key)?.let { canvas.removeView(it) }; updateDockGlow() }
    private fun clamp(frame: FrameLayout) {
        val lp = frame.layoutParams as? FrameLayout.LayoutParams ?: return
        if (canvas.width <= 0 || canvas.height <= 0) return
        val w = min(lp.width.takeIf { it > 0 } ?: canvas.width, canvas.width); val h = min(lp.height.takeIf { it > 0 } ?: canvas.height, canvas.height)
        if (lp.width != w || lp.height != h) { lp.width = w; lp.height = h; frame.layoutParams = lp }
        frame.translationX = frame.translationX.coerceIn(0f, max(0, canvas.width - w).toFloat())
        frame.translationY = frame.translationY.coerceIn(0f, max(0, canvas.height - h).toFloat())
    }
    private fun openWindow(key: String, title: String, glass: Boolean, wDp: Int, hDp: Int, titleIcon: Int = 0, content: (LinearLayout, DeskPalette) -> Unit) {
        windows[key]?.let { it.visibility = View.VISIBLE; it.bringToFront(); updateDockGlow(); return }
        if (canvas.width <= 0 || canvas.height <= 0) { canvas.post { openWindow(key, title, glass, wDp, hDp, titleIcon, content) }; return }
        val pal = DeskPalette(glass || desk.dark)
        val radius = if (desk.windows) 10 else 24
        val frame = FrameLayout(this).apply { background = pal.body(this@DesktopActivity, radius); elevation = dp(22).toFloat(); clipToOutline = true; isClickable = true; contentDescription = title }
        val col = Ui.column(this)
        val header = FrameLayout(this)
        val headerH = if (desk.windows) 42 else 54
        var maximized = false; var saved = floatArrayOf(0f, 0f, 0f, 0f)
        fun toggleMax() {
            val lp = frame.layoutParams as FrameLayout.LayoutParams
            if (!maximized) { saved = floatArrayOf(frame.translationX, frame.translationY, lp.width.toFloat(), lp.height.toFloat()); lp.width = canvas.width; lp.height = canvas.height; frame.translationX = 0f; frame.translationY = 0f }
            else { lp.width = saved[2].toInt(); lp.height = saved[3].toInt(); frame.translationX = saved[0]; frame.translationY = saved[1] }
            maximized = !maximized; frame.layoutParams = lp; clamp(frame)
        }
        val minimize = { frame.visibility = View.GONE; updateDockGlow() }
        if (desk.windows) {
            val left = Ui.row(this).apply { setPadding(dp(14), 0, 0, 0) }
            if (titleIcon != 0) left.addView(ImageView(this).apply { setImageResource(titleIcon) }, LinearLayout.LayoutParams(dp(20), dp(20)).apply { rightMargin = dp(8) })
            left.addView(deskText(this, title, 13f, pal.text, true))
            header.addView(left, FrameLayout.LayoutParams(-2, -1, Gravity.START))
            val btns = Ui.row(this)
            listOf(Triple("min", "Thu nhỏ", minimize), Triple("max", "Phóng to", { toggleMax() }), Triple("close", "Đóng", { closeWindow(key) })).forEach { (k, d, a) ->
                val b = FrameLayout(this).apply { contentDescription = d; tooltipText = d; setOnClickListener { a() } }
                b.addView(lineIcon(this, k, pal.text, 14), FrameLayout.LayoutParams(dp(14), dp(14), Gravity.CENTER))
                b.isClickable = true; b.background = android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(if (k == "close") 0xFFE81123.toInt() else pal.hover), null, Ui.shape(this, Color.WHITE, 0))
                btns.addView(b, LinearLayout.LayoutParams(dp(46), dp(headerH)))
            }
            header.addView(btns, FrameLayout.LayoutParams(-2, -1, Gravity.END))
        } else {
            val lights = Ui.row(this).apply { setPadding(dp(18), 0, 0, 0) }
            listOf(Triple(0xFFFF5F57.toInt(), "Đóng", { closeWindow(key) }), Triple(0xFFFEBC2E.toInt(), "Thu nhỏ", minimize), Triple(0xFF28C840.toInt(), "Phóng to", { toggleMax() })).forEach { (color, d, a) ->
                val hit = FrameLayout(this).apply { contentDescription = d; tooltipText = d; isClickable = true; setOnClickListener { a() } }
                hit.addView(View(this).apply { background = GradientDrawable().apply { shape = GradientDrawable.OVAL; setColor(color); setStroke(dp(1), 0x26000000) } }, FrameLayout.LayoutParams(dp(14), dp(14), Gravity.CENTER))
                lights.addView(hit, LinearLayout.LayoutParams(dp(24), dp(headerH)))
            }
            header.addView(lights, FrameLayout.LayoutParams(-2, -1, Gravity.START or Gravity.CENTER_VERTICAL))
            val mid = Ui.row(this).apply { gravity = Gravity.CENTER }
            if (titleIcon != 0) mid.addView(ImageView(this).apply { setImageResource(titleIcon) }, LinearLayout.LayoutParams(dp(36), dp(36)).apply { rightMargin = dp(10) })
            mid.addView(deskText(this, title, if (titleIcon != 0) 22f else 15f, pal.text, true).apply { if (titleIcon != 0) setTypeface(L.MEDIUM, android.graphics.Typeface.BOLD) })
            header.addView(mid, FrameLayout.LayoutParams(-2, -1, Gravity.CENTER))
        }
        var sx = 0f; var sy = 0f; var bx = 0f; var by = 0f
        header.setOnTouchListener { _, e ->
            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> { frame.bringToFront(); updateDockGlow(); sx = e.rawX; sy = e.rawY; bx = frame.translationX; by = frame.translationY; true }
                MotionEvent.ACTION_MOVE -> { if (!maximized) { frame.translationX = bx + e.rawX - sx; frame.translationY = by + e.rawY - sy; clamp(frame) }; true }
                MotionEvent.ACTION_UP -> { if (e.eventTime - e.downTime < 300 && abs(e.rawX - sx) < 6 && abs(e.rawY - sy) < 6 && e.eventTime - lastHeaderTap < 400) toggleMax(); lastHeaderTap = e.eventTime; header.performClick(); true }
                else -> true
            }
        }
        col.addView(header, LinearLayout.LayoutParams(-1, dp(headerH)))
        val body = Ui.column(this)
        content(body, pal)
        col.addView(body, LinearLayout.LayoutParams(-1, 0, 1f))
        frame.addView(col, FrameLayout.LayoutParams(-1, -1))
        val w = min(dp(wDp), canvas.width); val h = min(dp(hDp), canvas.height)
        canvas.addView(frame, FrameLayout.LayoutParams(w, h, Gravity.TOP or Gravity.START))
        windows[key] = frame
        frame.translationX = max(0, (canvas.width - w) / 2 + dp(18) * (windows.size - 1)).toFloat()
        frame.translationY = max(0, (canvas.height - h) / 2 + dp(14) * (windows.size - 1) - dp(10)).toFloat()
        clamp(frame); updateDockGlow()
        frame.setOnTouchListener { _, e -> if (e.actionMasked == MotionEvent.ACTION_DOWN) { frame.bringToFront(); updateDockGlow() }; false }
    }
    private var lastHeaderTap = 0L

    private fun searchField(pal: DeskPalette, hint: String, chip: String?, onText: (String) -> Unit, onEnter: () -> Unit = {}): View = Ui.row(this).apply {
        background = GradientDrawable().apply { setColor(pal.field); cornerRadius = dp(24).toFloat(); setStroke(dp(1), pal.fieldLine) }
        setPadding(dp(16), 0, dp(8), 0)
        addView(lineIcon(this@DesktopActivity, "search", pal.muted, 20))
        val edit = EditText(this@DesktopActivity).apply {
            this.hint = hint; setHintTextColor(pal.muted); setTextColor(pal.text); textSize = 15f; background = null; setSingleLine(); imeOptions = EditorInfo.IME_ACTION_SEARCH
            setPadding(dp(10), 0, dp(10), 0)
            addTextChangedListener(object : TextWatcher { override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit; override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = onText(s?.toString().orEmpty()); override fun afterTextChanged(s: Editable?) = Unit })
            setOnEditorActionListener { _, _, _ -> onEnter(); true }
        }
        addView(edit, LinearLayout.LayoutParams(0, -1, 1f))
        if (chip != null) addView(deskText(this@DesktopActivity, chip, 12f, pal.text, true).apply { background = Ui.shape(this@DesktopActivity, pal.chip, 8); setPadding(dp(9), dp(4), dp(9), dp(4)) })
    }

    // ---------- cửa sổ Ứng dụng ----------
    private fun openApps() = openWindow("apps", "Ứng dụng", true, 1000, 660, R.drawable.mark) { body, pal ->
        body.setPadding(dp(32), dp(4), dp(32), dp(18))
        val all = AppCatalog(this).list()
        val groups = HashMap<String, String>()
        var group = "all"; var query = ""; var page = 0; var listMode = false
        val pager = FrameLayout(this)
        val dots = Ui.row(this).apply { gravity = Gravity.CENTER }
        val chips = mutableListOf<Pair<String, TextView>>()
        lateinit var render: () -> Unit
        body.addView(searchField(pal, "Tìm theo tên ứng dụng, tính năng...", if (desk.windows) "Ctrl  K" else "⌘  K", { query = it; page = 0; render() }), LinearLayout.LayoutParams(-1, dp(48)))
        val tabs = Ui.row(this)
        AppGroups.names.forEach { (label, kind) ->
            val chip = TextView(this).apply {
                text = label; textSize = 14f; gravity = Gravity.CENTER; setPadding(dp(16), 0, dp(18), 0); compoundDrawablePadding = dp(8); isClickable = true
                setOnClickListener { group = kind; page = 0; render() }
            }
            chips += kind to chip
            tabs.addView(chip, LinearLayout.LayoutParams(-2, dp(42)).apply { rightMargin = dp(10) })
        }
        tabs.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f))
        val seg = Ui.row(this).apply { background = Ui.shape(this@DesktopActivity, pal.chip, 12) }
        val gridBtn = FrameLayout(this); val listBtn = FrameLayout(this)
        listOf(gridBtn to "grid", listBtn to "list").forEach { (b, k) ->
            b.addView(lineIcon(this, k, Color.WHITE, 20), FrameLayout.LayoutParams(dp(20), dp(20), Gravity.CENTER)); b.isClickable = true
            b.setOnClickListener { listMode = k == "list"; page = 0; render() }; b.contentDescription = if (k == "grid") "Dạng lưới" else "Dạng danh sách"
            seg.addView(b, LinearLayout.LayoutParams(dp(44), dp(42)))
        }
        tabs.addView(seg)
        body.addView(tabs, LinearLayout.LayoutParams(-1, dp(42)).apply { topMargin = dp(18) })
        body.addView(pager, LinearLayout.LayoutParams(-1, 0, 1f).apply { topMargin = dp(18) })
        body.addView(dots, LinearLayout.LayoutParams(-1, dp(20)))
        render = render@{
            chips.forEach { (k, v) ->
                val sel = k == group
                v.background = if (sel) DeskPalette.blueGradient(this, 14) else Ui.shape(this, pal.chip, 14)
                v.setTextColor(Color.WHITE); v.setCompoundDrawablesRelativeWithIntrinsicBounds(LineIcon(AppGroups.names.first { it.second == k }.second.let { if (it == "tools") "grid" else it }, Color.WHITE).apply { setBounds(0, 0, dp(18), dp(18)) }, null, null, null)
            }
            gridBtn.background = if (!listMode) DeskPalette.blueGradient(this, 12) else null
            listBtn.background = if (listMode) DeskPalette.blueGradient(this, 12) else null
            val apps = all.filter { (group == "all" || groups.getOrPut(it.component.packageName) { AppGroups.of(this, it.component.packageName) } == group) && (query.isBlank() || it.name.contains(query, true)) }
            pager.removeAllViews(); dots.removeAllViews()
            if (apps.isEmpty()) { pager.addView(deskText(this, "Không tìm thấy ứng dụng", 15f, pal.muted).apply { gravity = Gravity.CENTER }, FrameLayout.LayoutParams(-1, -1)); return@render }
            if (listMode) {
                val list = Ui.column(this)
                apps.forEach { app ->
                    val row = Ui.row(this).apply { setPadding(dp(12), 0, dp(12), 0); setOnClickListener { launchApp(app) }; setOnLongClickListener { togglePin(app); true } }
                    pressable(this, row, pal, 12)
                    row.addView(ImageView(this).apply { setImageDrawable(app.icon) }, LinearLayout.LayoutParams(dp(36), dp(36)))
                    row.addView(deskText(this, app.name, 15f, pal.text).apply { setPadding(dp(14), 0, 0, 0) }, LinearLayout.LayoutParams(0, -2, 1f))
                    row.addView(deskText(this, AppGroups.names.firstOrNull { it.second == groups.getOrPut(app.component.packageName) { AppGroups.of(this, app.component.packageName) } }?.first ?: "", 12f, pal.muted))
                    list.addView(row, LinearLayout.LayoutParams(-1, dp(52)))
                }
                pager.addView(ScrollView(this).apply { addView(list); isVerticalScrollBarEnabled = false }, FrameLayout.LayoutParams(-1, -1))
                return@render
            }
            val cols = 6; val rows = max(1, ((pager.height.takeIf { it > 0 } ?: dp(330)) / dp(110)))
            val per = cols * rows; val pages = (apps.size + per - 1) / per; page = page.coerceIn(0, pages - 1)
            val grid = Ui.column(this)
            apps.drop(page * per).take(per).chunked(cols).forEach { line ->
                val r = Ui.row(this)
                line.forEach { app ->
                    val cell = Ui.column(this).apply { gravity = Gravity.CENTER; contentDescription = app.name; tooltipText = app.name; setOnClickListener { launchApp(app) }; setOnLongClickListener { togglePin(app); true } }
                    pressable(this, cell, pal, 16)
                    cell.addView(ImageView(this).apply { setImageDrawable(app.icon) }, LinearLayout.LayoutParams(dp(60), dp(60)))
                    cell.addView(deskText(this, app.name, 13f, pal.text).apply { gravity = Gravity.CENTER; setPadding(dp(4), dp(8), dp(4), 0) }, LinearLayout.LayoutParams(-1, -2))
                    r.addView(cell, LinearLayout.LayoutParams(0, dp(106), 1f))
                }
                repeat(cols - line.size) { r.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f)) }
                grid.addView(r, LinearLayout.LayoutParams(-1, dp(110)))
            }
            pager.addView(grid, FrameLayout.LayoutParams(-1, -1))
            if (pages > 1) repeat(pages) { i ->
                dots.addView(View(this).apply { background = Ui.shape(this@DesktopActivity, if (i == page) Color.WHITE else 0x66FFFFFF, 99); isClickable = true; contentDescription = "Trang ${i + 1}"; setOnClickListener { page = i; render() } }, LinearLayout.LayoutParams(dp(8), dp(8)).apply { setMargins(dp(5), 0, dp(5), 0) })
            }
        }
        var downX = 0f
        pager.setOnGenericMotionListener { _, e ->
            if (e.action == MotionEvent.ACTION_SCROLL && !listMode) { val v = e.getAxisValue(MotionEvent.AXIS_VSCROLL); page += if (v < 0) 1 else -1; render(); true } else false
        }
        pager.setOnTouchListener { _, e ->
            when (e.actionMasked) { MotionEvent.ACTION_DOWN -> downX = e.x; MotionEvent.ACTION_UP -> if (!listMode && abs(e.x - downX) > dp(80)) { page += if (e.x < downX) 1 else -1; render() } }
            false
        }
        // Phóng to / thu nhỏ cửa sổ thì xếp lại số hàng cho vừa.
        var lastH = 0
        pager.addOnLayoutChangeListener { _, _, top, _, bottom, _, _, _, _ -> val h = bottom - top; if (h > 0 && h != lastH) { val first = lastH == 0; lastH = h; if (!first) pager.post { render() } } }
        pager.post { render() }
    }

    // ---------- mở ứng dụng Android ----------
    private fun launchApp(app: AppEntry) {
        if (!verifySessionDisplay()) return
        val windowed = freeformOn() && requestedDisplay != Display.DEFAULT_DISPLAY
        val bounds = if (windowed) appBounds() else null
        when (val result = engine.launch(app.intent(), requestedDisplay, if (windowed) WindowPreset.CENTER else preset, bounds, windowed)) {
            LaunchResult.Started -> {
                shortcuts.record(app); launched += app.component.flattenToString(); refreshDockApps()
                windows["apps"]?.let { it.visibility = View.GONE }; updateDockGlow()
                if (!windowed) note("Đã mở ${app.name} toàn màn hình · chuột phải để quay lại Desktop. Bật đa nhiệm trong Cài đặt › Hiển thị để mở thành cửa sổ.")
            }
            is LaunchResult.Blocked -> note(result.reason)
        }
    }
    private fun appBounds(): Rect? {
        val d = engine.manager.getDisplay(requestedDisplay) ?: return null
        val m = android.util.DisplayMetrics().also { @Suppress("DEPRECATION") d.getRealMetrics(it) }
        val w = m.widthPixels; val h = m.heightPixels
        val top = (if (desk.windows) 0 else dp(46)) + dp(16); val bottom = h - (if (desk.windows) dp(54) else dp(112)) - dp(8)
        val ww = (w * 0.56f).toInt(); val wh = min((h * 0.70f).toInt(), bottom - top)
        val step = dp(36) * (cascade++ % 5)
        val left = (w - ww) / 2 - dp(72) + step; val t = top + step / 2
        return Rect(left, t, left + ww, min(bottom, t + wh))
    }

    private fun maybeShowFreeformBanner() {
        if (!::canvas.isInitialized || banner != null || freeformOn() || desk.bannerDismissed || !isPcDisplay()) return
        val pal = DeskPalette(true)
        val row = Ui.row(this).apply { background = pal.body(this@DesktopActivity, 18); elevation = dp(10).toFloat(); setPadding(dp(18), dp(10), dp(10), dp(10)) }
        row.addView(lineIcon(this, "windows", Color.WHITE, 22))
        row.addView(deskText(this, "Mở ứng dụng thành cửa sổ để dùng nhiều ứng dụng cùng lúc?", 14f, Color.WHITE).apply { setPadding(dp(12), 0, dp(14), 0) })
        row.addView(TextView(this).apply { text = "Bật đa nhiệm"; textSize = 14f; setTextColor(Color.WHITE); typeface = L.MEDIUM; gravity = Gravity.CENTER; setPadding(dp(16), 0, dp(16), 0); background = DeskPalette.blueGradient(this@DesktopActivity, 12); isClickable = true; setOnClickListener { askFreeform() } }, LinearLayout.LayoutParams(-2, dp(38)))
        row.addView(FrameLayout(this).apply { contentDescription = "Ẩn"; isClickable = true; setOnClickListener { desk.bannerDismissed = true; canvas.removeView(banner); banner = null }; addView(lineIcon(this@DesktopActivity, "close", Color.WHITE, 16), FrameLayout.LayoutParams(dp(16), dp(16), Gravity.CENTER)) }, LinearLayout.LayoutParams(dp(38), dp(38)))
        banner = row
        canvas.addView(row, FrameLayout.LayoutParams(-2, -2, Gravity.TOP or Gravity.CENTER_HORIZONTAL).apply { topMargin = dp(16) })
    }
    private fun askFreeform() {
        AlertDialog.Builder(this).setTitle("Bật đa nhiệm cửa sổ")
            .setMessage("DroidDesk trên máy tính sẽ bật hai mục trong Tùy chọn nhà phát triển của điện thoại: \"Bật cửa sổ dạng tự do\" và \"Buộc cho phép thay đổi kích thước hoạt động\", rồi mở lại Desktop.\n\nCó thể tắt lại bất cứ lúc nào trong Tùy chọn nhà phát triển. Một số máy (MIUI/HyperOS) có thể cần khởi động lại điện thoại.")
            .setPositiveButton("Bật") { _, _ ->
                if (sendPc(desktopFreeform)) { banner?.let { canvas.removeView(it) }; banner = null; note("Đã gửi yêu cầu. Desktop sẽ mở lại trong giây lát.") }
                else showText("Đa nhiệm", "Chỉ bật được khi Desktop mở từ DroidDesk trên máy tính. Hoặc bật tay: Cài đặt › Tùy chọn nhà phát triển › Bật cửa sổ dạng tự do.")
            }.setNegativeButton("Để sau", null).show()
    }
    private val desktopFreeform = "com.droiddesk.freeform"

    // ---------- cửa sổ Tệp tin ----------
    private fun openFiles() = openWindow("files", "Tập tin", false, 900, 560) { body, pal ->
        val toolbar = Ui.row(this).apply { setPadding(dp(14), 0, dp(14), 0) }
        listOf("back", "forward").forEach { toolbar.addView(lineIcon(this, it, pal.icon, 20).apply { alpha = 0.45f }, LinearLayout.LayoutParams(dp(20), dp(20)).apply { rightMargin = dp(14) }) }
        toolbar.addView(View(this), LinearLayout.LayoutParams(dp(8), 1))
        listOf("grid", "list").forEach { k -> toolbar.addView(lineIcon(this, k, pal.icon, 19), LinearLayout.LayoutParams(dp(19), dp(19)).apply { rightMargin = dp(14) }) }
        toolbar.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f))
        toolbar.addView(searchField(pal, "Tìm trong Tập tin...", null, {}, { pick("*/*") }), LinearLayout.LayoutParams(dp(300), dp(38)))
        body.addView(toolbar, LinearLayout.LayoutParams(-1, dp(52)))
        body.addView(View(this).apply { setBackgroundColor(pal.line) }, LinearLayout.LayoutParams(-1, dp(1)))
        val split = Ui.row(this).apply { gravity = Gravity.TOP }
        val side = Ui.column(this).apply { setPadding(dp(12), dp(12), dp(12), dp(12)) }
        val places = listOf(Triple("Gần đây", "clock") { pick("*/*") }, Triple("Thiết bị", "phone") { browse("com.android.externalstorage.documents", "primary") },
            Triple("Tải xuống", "download") { browse("com.android.providers.downloads.documents", "downloads") }, Triple("Hình ảnh", "image") { browse(MEDIA, "images_root") },
            Triple("Video", "video") { browse(MEDIA, "videos_root") }, Triple("Tài liệu", "doc") { browse(MEDIA, "documents_root") })
        places.forEachIndexed { i, (t, k, a) ->
            val row = Ui.row(this).apply { setPadding(dp(12), 0, dp(12), 0); contentDescription = t; setOnClickListener { a() } }
            pressable(this, row, pal, 10, if (i == 0) pal.select else Color.TRANSPARENT)
            row.addView(lineIcon(this, k, if (i == 0) pal.selectText else pal.icon, 19))
            row.addView(deskText(this, t, 14f, if (i == 0) pal.selectText else pal.text, i == 0).apply { setPadding(dp(12), 0, 0, 0) })
            side.addView(row, LinearLayout.LayoutParams(-1, dp(42)).apply { bottomMargin = dp(2) })
        }
        split.addView(side, LinearLayout.LayoutParams(dp(200), -1))
        split.addView(View(this).apply { setBackgroundColor(pal.line) }, LinearLayout.LayoutParams(dp(1), -1))
        val grid = Ui.column(this).apply { setPadding(dp(26), dp(22), dp(26), dp(16)) }
        val tiles = listOf(
            Triple("Tài liệu", GlossIcon("", 0xFFFFD45C.toInt(), 0xFFF5A623.toInt(), folder = true)) { browse(MEDIA, "documents_root") },
            Triple("Hình ảnh", GlossIcon("image", 0xFF63B3FF.toInt(), 0xFF2C7BEA.toInt())) { browse(MEDIA, "images_root") },
            Triple("Video", GlossIcon("play", 0xFFB592FF.toInt(), 0xFF7A4CE6.toInt())) { browse(MEDIA, "videos_root") },
            Triple("Âm thanh", GlossIcon("music", 0xFFFFB067.toInt(), 0xFFF0712C.toInt())) { browse(MEDIA, "audio_root") },
            Triple("Tải xuống", GlossIcon("download", 0xFF4FD08C.toInt(), 0xFF16A45C.toInt())) { browse("com.android.providers.downloads.documents", "downloads") },
            Triple("APK", GlossIcon("android", 0xFF9C8CFF.toInt(), 0xFF6045E0.toInt())) { pick("application/vnd.android.package-archive") },
            Triple("Chia sẻ", GlossIcon("share", 0xFF5AB7FF.toInt(), 0xFF1F86E8.toInt())) { shareWithPc() },
            Triple("Khác", GlossIcon("more", 0xFFC5CEDC.toInt(), 0xFF8692A8.toInt())) { browse("com.android.externalstorage.documents", "primary") })
        tiles.chunked(4).forEach { line ->
            val r = Ui.row(this)
            line.forEach { (t, icon, a) ->
                val cell = Ui.column(this).apply { gravity = Gravity.CENTER; contentDescription = t; setOnClickListener { a() } }
                pressable(this, cell, pal, 14)
                cell.addView(ImageView(this).apply { setImageDrawable(icon) }, LinearLayout.LayoutParams(dp(66), dp(66)))
                cell.addView(deskText(this, t, 14f, pal.text).apply { gravity = Gravity.CENTER; setPadding(0, dp(8), 0, 0) }, LinearLayout.LayoutParams(-1, -2))
                r.addView(cell, LinearLayout.LayoutParams(0, dp(124), 1f))
            }
            grid.addView(r, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(10) })
        }
        grid.addView(deskText(this, "Tệp mở bằng trình quản lý tệp của Android, ngay trong Desktop.", 12f, pal.muted).apply { setPadding(dp(8), dp(6), 0, 0) })
        split.addView(grid, LinearLayout.LayoutParams(0, -1, 1f))
        body.addView(split, LinearLayout.LayoutParams(-1, 0, 1f))
    }
    private val MEDIA = "com.android.providers.media.documents"
    private fun startOnDesk(intent: Intent, fail: String) {
        val windowed = freeformOn() && requestedDisplay != Display.DEFAULT_DISPLAY
        when (val r = engine.launch(intent, requestedDisplay, if (windowed) WindowPreset.CENTER else WindowPreset.SYSTEM, if (windowed) appBounds() else null, windowed)) {
            LaunchResult.Started -> Unit
            is LaunchResult.Blocked -> note(fail + " (" + r.reason + ")")
        }
    }
    private fun browse(authority: String, root: String) {
        val uri = DocumentsContract.buildRootUri(authority, root)
        val view = Intent(Intent.ACTION_VIEW).setDataAndType(uri, DocumentsContract.Root.MIME_TYPE_ITEM).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        if (view.resolveActivity(packageManager) != null) startOnDesk(view, "Không mở được thư mục") else pick("*/*")
    }
    private fun pick(type: String) {
        try { startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(type), 1001) }
        catch (e: RuntimeException) { note("Không tìm thấy trình chọn tệp.") }
    }
    private fun shareWithPc() {
        if (sendPc("com.droiddesk.files", needFiles = true)) note("Đã mở Tệp trên máy tính để chép qua lại.")
        else showText("Chia sẻ", "Chép tệp giữa điện thoại và máy tính khi Desktop mở từ DroidDesk trên máy tính.")
    }
    @Deprecated("Platform result API")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != 1001 || resultCode != RESULT_OK) return
        val uri = data?.data ?: return
        val type = contentResolver.getType(uri) ?: "*/*"
        startOnDesk(Intent(Intent.ACTION_VIEW).setDataAndType(uri, type).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION), "Không có ứng dụng mở được tệp này")
    }

    // ---------- cửa sổ Cài đặt ----------
    private fun openSettings(section: String) {
        windows["settings"]?.let { closeWindow("settings") }
        openWindow("settings", "Cài đặt", false, 860, 560) { body, pal -> settingsBody(body, pal, section) }
    }
    private fun settingsBody(body: LinearLayout, pal: DeskPalette, start: String) {
        val split = Ui.row(this).apply { gravity = Gravity.TOP }
        val side = Ui.column(this).apply { setPadding(dp(12), dp(6), dp(12), dp(12)) }
        val content = Ui.column(this).apply { setPadding(dp(26), dp(6), dp(26), dp(16)) }
        val sections = listOf(Triple("general", "Chung", "sliders"), Triple("connect", "Kết nối thiết bị", "link"), Triple("display", "Hiển thị", "monitor"),
            Triple("sound", "Âm thanh", "volume"), Triple("input", "Bàn phím & Chuột", "keyboard"), Triple("advanced", "Nâng cao", "gear"))
        fun show(key: String) {
            side.removeAllViews(); content.removeAllViews()
            sections.forEach { (k, t, icon) ->
                val sel = k == key
                val row = Ui.row(this).apply { setPadding(dp(12), 0, dp(12), 0); contentDescription = t; setOnClickListener { show(k) } }
                pressable(this, row, pal, 10, if (sel) pal.select else Color.TRANSPARENT)
                row.addView(lineIcon(this, icon, if (sel) pal.selectText else pal.icon, 19))
                row.addView(deskText(this, t, 14f, if (sel) pal.selectText else pal.text, sel).apply { setPadding(dp(12), 0, 0, 0) })
                side.addView(row, LinearLayout.LayoutParams(-1, dp(42)).apply { bottomMargin = dp(2) })
            }
            content.addView(deskText(this, sections.first { it.first == key }.second, 18f, pal.text, true).apply { setPadding(0, dp(6), 0, dp(10)) })
            fillSection(content, pal, key) { show(key) }
        }
        split.addView(side, LinearLayout.LayoutParams(dp(220), -1))
        split.addView(View(this).apply { setBackgroundColor(pal.line) }, LinearLayout.LayoutParams(dp(1), -1))
        split.addView(ScrollView(this).apply { addView(content); isVerticalScrollBarEnabled = false }, LinearLayout.LayoutParams(0, -1, 1f))
        body.addView(split, LinearLayout.LayoutParams(-1, -1))
        show(start)
    }
    private fun settingRow(parent: LinearLayout, pal: DeskPalette, title: String, sub: String? = null, value: String? = null, toggle: Boolean? = null, onToggle: ((Boolean) -> Unit)? = null, action: (() -> Unit)? = null) {
        val row = Ui.row(this).apply { minimumHeight = dp(50); setPadding(dp(4), dp(6), dp(4), dp(6)) }
        val texts = Ui.column(this)
        texts.addView(deskText(this, title, 14.5f, pal.text, action != null && value == null && toggle == null))
        if (sub != null) texts.addView(deskText(this, sub, 12f, pal.muted).apply { maxLines = 3; setPadding(0, dp(2), 0, 0) })
        row.addView(texts, LinearLayout.LayoutParams(0, -2, 1f))
        if (toggle != null) row.addView(Switch(this).apply {
            isChecked = toggle; contentDescription = title
            val st = arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf())
            trackTintList = android.content.res.ColorStateList(st, intArrayOf(DeskPalette.BLUE2, 0xFFC3CCDD.toInt())); thumbTintList = android.content.res.ColorStateList(st, intArrayOf(Color.WHITE, Color.WHITE))
            setOnCheckedChangeListener { _, v -> onToggle?.invoke(v) }
        })
        if (value != null) row.addView(deskText(this, value, 14f, pal.muted).apply { setPadding(dp(10), 0, dp(4), 0) })
        if (action != null && toggle == null) { row.addView(lineIcon(this, "chevron", pal.muted, 16)); pressable(this, row, pal, 8); row.setOnClickListener { action() } }
        parent.addView(row, LinearLayout.LayoutParams(-1, -2))
        parent.addView(View(this).apply { setBackgroundColor(pal.line) }, LinearLayout.LayoutParams(-1, dp(1)))
    }
    private fun segmented(parent: LinearLayout, pal: DeskPalette, options: List<String>, selected: Int, pick: (Int) -> Unit) {
        val seg = Ui.row(this).apply { background = Ui.shape(this@DesktopActivity, pal.chip, 12); setPadding(dp(3), dp(3), dp(3), dp(3)) }
        options.forEachIndexed { i, t ->
            seg.addView(deskText(this, t, 13.5f, if (i == selected) Color.WHITE else pal.text, true).apply {
                gravity = Gravity.CENTER; isClickable = true; background = if (i == selected) DeskPalette.blueGradient(this@DesktopActivity, 10) else null; setOnClickListener { pick(i) }
            }, LinearLayout.LayoutParams(0, dp(36), 1f))
        }
        parent.addView(seg, LinearLayout.LayoutParams(-1, -2).apply { setMargins(0, dp(6), 0, dp(10)) })
    }
    private fun fillSection(c: LinearLayout, pal: DeskPalette, key: String, refresh: () -> Unit) {
        val conn = getSharedPreferences("connection", MODE_PRIVATE)
        when (key) {
            "general" -> {
                settingRow(c, pal, "Khởi động cùng hệ thống", "Tự mở Desktop khi điện thoại nối màn hình", toggle = conn.getBoolean("auto_launch", false), onToggle = { conn.edit().putBoolean("auto_launch", it).apply() })
                settingRow(c, pal, "Thông báo", "Hiện thông báo nhỏ trên Desktop", toggle = desk.notify, onToggle = { desk.notify = it })
                settingRow(c, pal, "Ngôn ngữ", value = "Tiếng Việt") { startOnDesk(Intent(Settings.ACTION_LOCALE_SETTINGS), "Không mở được cài đặt ngôn ngữ") }
                settingRow(c, pal, "Giao diện", value = if (desk.dark) "Tối" else "Sáng") { desk.theme = if (desk.dark) "light" else "dark"; buildDesktop(); openSettings("general") }
                settingRow(c, pal, "Kiểu Desktop", value = if (desk.windows) "Windows" else "macOS") { desk.style = if (desk.windows) "mac" else "windows"; buildDesktop(); openSettings("general") }
                settingRow(c, pal, "Kiểm tra cập nhật") { showText("DroidDesk", "Phiên bản 0.21.0.\nBản cập nhật đi kèm DroidDesk trên máy tính: cài bộ cài mới rồi cài APK đi kèm.") }
            }
            "connect" -> {
                val d = engine.manager.getDisplay(requestedDisplay)
                settingRow(c, pal, "Điện thoại", value = deviceName())
                settingRow(c, pal, "Màn hình Desktop", if (d != null) "${d.mode.physicalWidth} × ${d.mode.physicalHeight} · ${d.mode.refreshRate.toInt()} Hz · ID ${d.displayId}" else "Đã ngắt")
                settingRow(c, pal, "Máy tính", if (isPcDisplay()) "Đang kết nối qua DroidDesk (USB / Wi-Fi)" else if (requestedDisplay == Display.DEFAULT_DISPLAY) "Chế độ xem thử trên điện thoại" else "Màn hình ngoài (HDMI / USB-C)")
                settingRow(c, pal, "Thiết bị USB", "${engine.usbDevices().size} thiết bị được Android nhận")
                settingRow(c, pal, "Tùy chọn nhà phát triển") { startOnDesk(Intent(Settings.ACTION_APPLICATION_DEVELOPMENT_SETTINGS), "Hãy mở Tùy chọn nhà phát triển trong Cài đặt") }
            }
            "display" -> {
                val d = engine.manager.getDisplay(requestedDisplay); val w = d?.mode?.physicalWidth ?: 0
                val current = when { w >= 3800 -> 3; w >= 2500 -> 2; w >= 1900 -> 1; else -> 0 }
                c.addView(deskText(this, "Độ phân giải (mặc định 4K)", 14.5f, pal.text))
                segmented(c, pal, listOf("HD", "Full HD", "2K", "4K"), current) { i ->
                    val req = listOf("res720", "res1080", "res1440", "res2160")[i]
                    if (sendPc("com.droiddesk.$req")) note("Đang mở lại Desktop ở " + listOf("HD", "Full HD", "2K", "4K")[i] + "…")
                    else showText("Độ phân giải", "Độ phân giải do DroidDesk trên máy tính chọn. Màn hình HDMI dùng độ phân giải của Android.")
                }
                settingRow(c, pal, "Đa nhiệm cửa sổ", if (freeformOn()) "Đang bật · ứng dụng mở thành cửa sổ" else "Đang tắt · ứng dụng mở toàn màn hình", value = if (freeformOn()) "Bật" else "Tắt") { if (!freeformOn()) askFreeform() else showText("Đa nhiệm", "Đã bật. Tắt trong Tùy chọn nhà phát triển › Bật cửa sổ dạng tự do.") }
                settingRow(c, pal, "Hình nền", value = listOf("Sóng xanh", "Đêm xanh", "Aurora")[desk.wallpaper.coerceIn(0, 2)]) { desk.wallpaper = (desk.wallpaper + 1) % 3; buildDesktop(); openSettings("display") }
                settingRow(c, pal, "Vị trí cửa sổ ứng dụng", value = preset.label) {
                    val values = WindowPreset.values()
                    AlertDialog.Builder(this).setTitle("Vị trí cửa sổ").setSingleChoiceItems(values.map { it.label }.toTypedArray(), preset.ordinal) { dlg, i -> preset = values[i]; prefs.edit().putInt("preset", i).apply(); dlg.dismiss(); refresh() }.show()
                }
            }
            "sound" -> {
                settingRow(c, pal, "Âm thanh ra máy tính", "Khi mở từ DroidDesk trên máy tính, âm thanh điện thoại phát trên loa máy tính. Đổi trong bảng điều khiển trên máy tính.")
                settingRow(c, pal, "Cài đặt âm thanh Android") { startOnDesk(Intent(Settings.ACTION_SOUND_SETTINGS), "Không mở được cài đặt âm thanh") }
            }
            "input" -> {
                val mod = if (desk.windows) "Ctrl" else "⌘ / Ctrl"
                listOf("$mod + K" to "Mở Ứng dụng, tìm nhanh", "Ctrl + Shift + F" to "Tệp tin", "Ctrl + ," to "Cài đặt", "Ctrl + W" to "Đóng cửa sổ DroidDesk", "Chuột phải" to "Quay lại", "Chuột giữa" to "Màn hình chính", "Alt + H" to "Màn hình chính", "Alt + S" to "Chuyển ứng dụng")
                    .forEach { (k, v) -> settingRow(c, pal, v, value = k) }
            }
            "advanced" -> {
                settingRow(c, pal, "Sao chép thông tin chẩn đoán") {
                    getSystemService(android.content.ClipboardManager::class.java)?.setPrimaryClip(android.content.ClipData.newPlainText("DroidDesk", engine.report())); note("Đã sao chép thông tin chẩn đoán")
                }
                settingRow(c, pal, "Cửa sổ tự do (freeform)", if (freeformOn()) "Đang bật" else "Đang tắt")
                settingRow(c, pal, "Phiên Desktop", "Màn hình hiện tại ${displayId()} · yêu cầu $requestedDisplay · Android ${android.os.Build.VERSION.RELEASE}")
                settingRow(c, pal, "Đóng Desktop") { finishAndRemoveTask() }
            }
        }
    }
    private fun showText(title: String, message: String) = AlertDialog.Builder(this).setTitle(title).setMessage(message).setPositiveButton("Đóng", null).show()
    private fun showNotifications() {
        bellDot?.visibility = View.GONE
        openWindow("notes", "Thông báo", false, 420, 360) { body, pal ->
            body.setPadding(dp(18), dp(4), dp(18), dp(14))
            if (messages.isEmpty()) body.addView(deskText(this, "Không có thông báo mới", 14f, pal.muted).apply { gravity = Gravity.CENTER }, LinearLayout.LayoutParams(-1, -1))
            else body.addView(ScrollView(this).apply { addView(Ui.column(this@DesktopActivity).apply { messages.forEach { m -> addView(deskText(this@DesktopActivity, m, 13.5f, pal.text).apply { maxLines = 3; setPadding(0, dp(8), 0, dp(8)) }) } }) }, LinearLayout.LayoutParams(-1, -1))
        }
    }
}
