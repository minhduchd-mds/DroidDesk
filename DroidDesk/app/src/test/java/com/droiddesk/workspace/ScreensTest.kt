package com.droiddesk.workspace

import android.app.Activity
import android.app.ActivityOptions
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Canvas
import android.os.Looper
import android.view.View
import android.view.ViewGroup
import android.widget.ImageView
import android.widget.TextView
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import org.robolectric.shadows.ShadowDisplayManager
import java.io.File

/** Dựng màn hình thật (Figma Section C và G), kiểm tra hành vi và lưu ảnh vào app/build/screens để so với thiết kế. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "vi-w780dp-h360dp-land-xhdpi")
class ScreensTest {
    private val app get() = RuntimeEnvironment.getApplication()
    private fun idle() = shadowOf(Looper.getMainLooper()).idle()

    @Before fun apps() {
        PcLink.shared.forget()
        val pm = shadowOf(app.packageManager)
        listOf("Chrome", "Tin nhắn", "Gmail", "Lịch", "Máy ảnh", "Trang tính", "Nhạc", "YouTube", "Thư viện", "Sách").forEachIndexed { i, name ->
            val info = android.content.pm.ResolveInfo().apply {
                nonLocalizedLabel = name
                activityInfo = android.content.pm.ActivityInfo().apply { packageName = "test.app$i"; this.name = "Main"; exported = true; enabled = true; applicationInfo = android.content.pm.ApplicationInfo().apply { packageName = "test.app$i"; enabled = true } }
            }
            @Suppress("DEPRECATION") pm.addResolveInfoForIntent(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), info)
        }
    }
    private fun views(v: View): Sequence<View> = sequence { yield(v); if (v is ViewGroup) for (i in 0 until v.childCount) yieldAll(views(v.getChildAt(i))) }
    private fun Activity.all() = views(window.decorView)
    private fun Activity.texts() = all().filterIsInstance<TextView>().filter { it.isShown }.map { it.text.toString() }.toList()
    private fun Activity.tap(label: String) { all().first { it.isShown && it.isClickable && (it.contentDescription == label || (it as? TextView)?.text == label) }.performClick(); idle() }
    private fun Activity.shot(name: String) {
        idle(); val v = window.decorView; val b = Bitmap.createBitmap(v.width, v.height, Bitmap.Config.ARGB_8888); v.draw(Canvas(b))
        File("build/screens").apply { mkdirs() }.resolve("$name.png").outputStream().use { b.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }
    /** Chữ không bị cắt và không có phần tử bấm được nằm ngoài màn hình. */
    private fun Activity.assertTidy() {
        val w = window.decorView.width; val h = window.decorView.height; val at = IntArray(2)
        all().filter { it.isShown && it.isClickable && it.width > 0 }.forEach { v ->
            v.getLocationInWindow(at); val label = v.contentDescription ?: (v as? TextView)?.text ?: v.javaClass.simpleName
            assertTrue("$label ngoài màn hình ngang", at[0] >= -1 && at[0] + v.width <= w + 1)
            assertTrue("$label ngoài màn hình dọc: ${at[1]}..${at[1] + v.height} / $h", at[1] >= -1 && (at[1] + v.height <= h + 1 || generateSequence(v.parent) { it.parent }.any { it is android.widget.ScrollView }))
        }
    }
    private fun phone(): MainActivity = Robolectric.buildActivity(MainActivity::class.java).setup().get().also { idle() }
    private fun desktop(display: Int = 0, open: String? = null): DesktopActivity {
        val i = Intent(app, DesktopActivity::class.java).putExtra("requested_display", display).putExtra(DesktopActivity.OPEN, open)
        val c = if (display == 0) Robolectric.buildActivity(DesktopActivity::class.java, i) else Robolectric.buildActivity(DesktopActivity::class.java, i, ActivityOptions.makeBasic().setLaunchDisplayId(display).toBundle())
        return c.setup().get().also { idle() }
    }
    private fun pcDisplay() = ShadowDisplayManager.addDisplay("w1512dp-h851dp-land-xhdpi")

    /** Chung tác vụ thì mở DroidDesk trên điện thoại sẽ kéo Desktop khỏi máy tính (màn hình đen, 19/12/2026). */
    @Test fun desktopOnTheComputerGetsItsOwnTask() {
        val id = pcDisplay()
        val a = Robolectric.buildActivity(MainActivity::class.java, Intent(app, MainActivity::class.java), ActivityOptions.makeBasic().setLaunchDisplayId(id).toBundle()).setup().get(); idle()
        val i = shadowOf(a).nextStartedActivity
        assertEquals(DesktopActivity::class.java.name, i.component?.className); assertEquals(id, i.getIntExtra("requested_display", -1))
        val own = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NEW_DOCUMENT
        assertEquals(own, i.flags and own); assertTrue(a.isFinishing)
    }

    @Test fun keepsThePhoneAwakeOnlyWhileTheComputerDesktopIsShown() {
        val c = Robolectric.buildActivity(DesktopActivity::class.java, Intent(app, DesktopActivity::class.java).putExtra("requested_display", pcDisplay().also { shown = it }), ActivityOptions.makeBasic().setLaunchDisplayId(shown).toBundle()).setup(); idle()
        val lock = org.robolectric.shadows.ShadowPowerManager.getLatestWakeLock()
        assertTrue(lock.isHeld); c.pause().stop(); assertFalse(lock.isHeld)
        org.robolectric.shadows.ShadowPowerManager.clearWakeLocks(); desktop(); assertNull(org.robolectric.shadows.ShadowPowerManager.getLatestWakeLock())
    }
    private var shown = 0

    /** Toast trên màn hình ảo đã gỡ làm SystemUI của Android 13 sập (19/12/2026): Desktop phải tự đóng trong im lặng. */
    @Test fun closesSilentlyWhenTheComputerDisplayIsGone() {
        val id = pcDisplay(); val a = desktop(id); org.robolectric.shadows.ShadowToast.reset()
        ShadowDisplayManager.removeDisplay(id); a.onWindowFocusChanged(true); idle()
        assertTrue(a.isFinishing); assertNull(org.robolectric.shadows.ShadowToast.getLatestToast())
    }

    @Test fun phoneNotConnected() {
        val a = phone(); a.shot("G9_chua_ket_noi"); a.assertTidy()
        assertEquals(android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE, a.requestedOrientation)
        val t = a.texts(); listOf("Mở Desktop trên máy tính", "Mở Desktop trên điện thoại", "Tự động kết nối", "Tự động mở Desktop", "Ứng dụng", "Trình chiếu", "Tệp tin", "Đa nhiệm", "Cài đặt").forEach { assertTrue("$it trong $t", it in t) }
        assertFalse("Ngắt kết nối" in t); assertTrue("Chưa kết nối" in t)
    }
    @Test fun phoneAsksTheComputerToOpen() {
        PcLink.shared.hello("MacBook-Pro"); val a = phone(); a.shot("G0_da_ket_noi"); assertTrue("Đã kết nối" in a.texts())
        a.tap("Mở Desktop trên máy tính"); assertTrue(PcLink.shared.waiting()); assertTrue(PcLink.shared.hello("MacBook-Pro"))
    }
    @Test fun phoneDisconnectsTheRunningDesktop() {
        PcBridge.init(app.filesDir, "a".repeat(32)); PcLink.shared.hello("MacBook-Pro"); val a = phone(); a.shot("G8_dang_chay"); a.assertTidy()
        assertTrue("Desktop đang chạy" in a.texts()); a.tap("Ngắt kết nối"); assertTrue(PcBridge.poll(app.filesDir, "a".repeat(32))!!.endsWith(PcLink.CLOSE))
    }
    @Test fun phoneShortcutsOpenTheDesktopOnThePhone() {
        val a = phone(); a.tap("Cài đặt"); val i = shadowOf(a).nextStartedActivity
        assertEquals(DesktopActivity::class.java.name, i.component!!.className); assertEquals("settings", i.getStringExtra(DesktopActivity.OPEN)); assertEquals(0, i.getIntExtra("requested_display", -1))
    }
    @Test fun desktopOnPhone() {
        for ((open, name) in listOf("apps" to "G1_ung_dung", "files" to "G2_tep_tin", "settings" to "G4_cai_dat", "control" to "G5_dieu_khien")) { val a = desktop(open = open); a.shot(name); a.assertTidy(); assertTrue(a.onPhone) }
        val a = desktop(open = "apps"); a.tap("Đóng"); assertFalse("Chrome" in a.texts())
    }
    @Test fun desktopOnComputer() {
        val a = desktop(pcDisplay()); assertFalse(a.onPhone); assertEquals(3024, a.window.decorView.width)
        val t = a.texts(); listOf("DroidDesk", "Tệp", "Sửa", "Xem", "Đi", "Cửa sổ", "Trợ giúp").forEach { assertTrue(it in t) }
        a.note("Đã kết nối · 3840 × 2160 · 60 Hz"); a.showFreeformAlert(); a.shot("C1_bat_da_nhiem"); a.assertTidy(); a.tap("Để sau"); assertFalse("Bật đa nhiệm cửa sổ?" in a.texts()); assertTrue(a.desk.bannerDismissed)
        a.tap("Ứng dụng"); a.shot("C2_ung_dung"); assertFalse("Figma C2: không có ba nút", a.all().any { it.isShown && it.contentDescription == "Đóng" }); a.onBackPressed(); idle()
        a.tap("Tập tin"); a.shot("C3_tap_tin"); assertTrue("Chọn thư mục…" in a.texts()); a.tap("Đóng")
        a.openSettings("display"); a.shot("C4_cai_dat"); a.assertTidy(); assertTrue("Khôi phục mặc định" in a.texts())
        a.openApps(); a.openFiles(); a.shot("C5_nhieu_cua_so")
        a.desk.theme = "dark"; a.buildDesktop(); a.openSettings("display"); assertTrue("đồng hồ hiện ngay sau khi đổi giao diện", a.texts().any { it.matches(Regex("\\d\\d:\\d\\d")) }); a.shot("C6_toi"); a.desk.style = "windows"; a.desk.theme = "light"; a.buildDesktop(); a.openApps(); a.shot("C_kieu_windows"); a.desk.reset()
    }
    /** Kéo cửa sổ ứng dụng: thanh tiêu đề chỉ dời tới nơi ứng dụng đã dời, và mỗi bước chỉ dời một cửa sổ phụ. */
    @Test fun titleBarMovesTogetherWithTheApp() {
        org.robolectric.shadows.ShadowSettings.setCanDrawOverlays(true)
        val a = desktop(pcDisplay()); val sent = mutableListOf<String>(); var fail = false
        val link = object : WmLink { override fun request(line: String): List<String> { if (line.startsWith("tuck")) error("unsupported"); if (line.startsWith("move")) { if (fail) error("offline"); sent += line }; return emptyList() }; override fun close() = Unit }
        val direct = object : java.util.concurrent.AbstractExecutorService() {
            override fun execute(r: Runnable) = r.run(); override fun shutdown() = Unit; override fun shutdownNow() = mutableListOf<Runnable>(); override fun isShutdown() = false; override fun isTerminated() = false; override fun awaitTermination(t: Long, u: java.util.concurrent.TimeUnit) = true
        }
        val f = AppFrames(a, 1, { false }, { false }, { android.graphics.Rect(0, 88, 3840, 1992) }, {}, {}, link, direct); f.start()
        f.apply(listOf(AppTask(7, android.graphics.Rect(700, 300, 2700, 1500), 5, true, "com.google.android.apps.maps", 50)))
        val bar = f.chromeFor(7)!!.parent as View; val lp = bar.layoutParams as android.view.WindowManager.LayoutParams; val h = lp.height
        fun send(action: Int, dx: Float) { val e = android.view.MotionEvent.obtain(0, 900, action, 400f + dx, 20f, 0); f.chromeFor(7)!!.dispatchTouchEvent(e); e.recycle() }
        send(0, 0f); send(2, 200f); idle()
        assertEquals(sent.last().split(' ')[3].toInt(), lp.x); assertEquals(900, lp.x); assertEquals("góc đi cùng thanh tiêu đề", h + 50, lp.height)
        fail = true; send(2, 500f); idle(); assertEquals("ứng dụng chưa dời thì thanh đứng yên", 900, lp.x)
        fail = false; send(2, 300f); send(1, 300f); idle(); assertEquals(1000, lp.x); assertEquals(h, lp.height); f.stop()
        org.robolectric.shadows.ShadowSettings.setCanDrawOverlays(false)
    }
    /** MIUI bo góc 50 điểm ảnh: phần bo phải nấp sau thanh tiêu đề, cạnh trên của ứng dụng thẳng và liền với thanh. */
    @Test fun roundedTopHidesBehindTheTitleBar() {
        org.robolectric.shadows.ShadowSettings.setCanDrawOverlays(true)
        val a = desktop(pcDisplay()); val sent = mutableListOf<String>(); var tuck = true
        val link = object : WmLink { override fun request(line: String): List<String> { sent += line; if (line.startsWith("tuck") && !tuck) error("unsupported"); return if (line.startsWith("list")) listOf("task 7 700 300 2300 1300 5 1 com.google.android.apps.maps 100") else emptyList() }; override fun close() = Unit }
        val direct = object : java.util.concurrent.AbstractExecutorService() {
            override fun execute(r: Runnable) = r.run(); override fun shutdown() = Unit; override fun shutdownNow() = mutableListOf<Runnable>(); override fun isShutdown() = false; override fun isTerminated() = false; override fun awaitTermination(t: Long, u: java.util.concurrent.TimeUnit) = true
        }
        for (ok in listOf(true, false)) {
            tuck = ok; sent.clear(); val f = AppFrames(a, 1, { false }, { false }, { android.graphics.Rect(0, 88, 2560, 1392) }, {}, {}, link, direct); f.start()
            val app = listOf(AppTask(7, android.graphics.Rect(700, 300, 2300, 1300), 5, true, "com.google.android.apps.maps", 100)); f.apply(app); idle()
            assertTrue("tuck 1 7" in sent); val lp = (f.chromeFor(7)!!.parent as View).layoutParams as android.view.WindowManager.LayoutParams
            if (ok) { assertEquals("đáy thanh nằm ngay dưới phần bo", 400, lp.y + lp.height); assertTrue("thanh che hết phần bo", lp.y <= 300) } else assertEquals(300, lp.y + lp.height)
            f.stop()
        }
        org.robolectric.shadows.ShadowSettings.setCanDrawOverlays(false)
    }
    @Test fun menuBarFollowsTheDesign() {
        val a = desktop(pcDisplay()); a.shot("C1_desktop")
        val c = java.util.Calendar.getInstance().apply { set(2025, java.util.Calendar.DECEMBER, 15) }
        assertEquals("T2 15 thg 12", a.menuDate(c)); c.add(java.util.Calendar.DAY_OF_MONTH, -1); assertEquals("CN 14 thg 12", a.menuDate(c))
        a.tap("Điều khiển"); assertTrue(a.all().any { it.contentDescription == "Wi-Fi" }); assertTrue(a.all().any { it.contentDescription == "Âm lượng" }); a.shot("C1_dieu_khien")
        a.tap("Thông báo"); assertTrue(a.all().filterIsInstance<Pane>().any { it.face.contentDescription == "Thông báo" })
    }
    /** Có ứng dụng đang mở: cửa sổ DroidDesk được bấm phải lên lớp nổi; bấm vào ứng dụng thì lùi về dưới. */
    @Test fun desktopWindowRisesAboveAppsAndSinksBack() {
        org.robolectric.shadows.ShadowSettings.setCanDrawOverlays(true)
        val a = desktop(pcDisplay()); a.openSettings("general"); idle()
        val p = a.all().filterIsInstance<Pane>().first(); assertNull(p.host)
        a.framesForTest()!!.apply(listOf(AppTask(7, android.graphics.Rect(100, 300, 2000, 1500), 5, true, "com.google.android.apps.maps")))
        fun touch(v: View, action: Int, x: Float, y: Float) { val e = android.view.MotionEvent.obtain(0, 10, action, x, y, 0); v.dispatchTouchEvent(e); e.recycle(); idle() }
        touch(p, 0, 400f, 400f); touch(p, 1, 400f, 400f); assertNotNull("bấm vào cửa sổ dưới phải nổi lên", p.host)
        val x = p.px; val y = p.py; touch(p.host!!, android.view.MotionEvent.ACTION_OUTSIDE, 0f, 0f)
        assertNull("bấm vào ứng dụng thì cửa sổ DroidDesk lùi xuống", p.host); assertEquals(x, p.px); assertEquals(y, p.py); assertTrue(a.all().any { it === p })
        org.robolectric.shadows.ShadowSettings.setCanDrawOverlays(false)
    }
    @Test fun desktopWindowsCanBeResizedFromTheCorner() {
        val a = desktop(pcDisplay()); a.openApps(); idle()
        val win = a.all().filterIsInstance<Pane>().first { it.face.contentDescription == "Ứng dụng" }; val w = win.pw; val h = win.ph
        val strip = views(win).filterIsInstance<EdgeStrip>().first { it.edgesAt(it.width - 1f, 1f) == (WindowResize.BOTTOM or WindowResize.RIGHT) }
        fun send(action: Int, dx: Float, dy: Float) { val e = android.view.MotionEvent.obtain(0, 10, action, strip.width - 1f + dx, 1f + dy, 0); strip.dispatchTouchEvent(e); e.recycle() }
        send(0, 0f, 0f); send(2, 120f, 60f); idle()
        assertEquals("đang kéo thì chỉ có khung nét đứt", w, win.pw); assertTrue(a.all().any { it is ResizeGuide }); a.shot("C7_keo_dan")
        send(1, 120f, 60f); idle()
        assertEquals(w + 120, win.pw); assertEquals(h + 60, win.ph); assertEquals(win.pw, win.face.width); assertFalse(a.all().any { it is ResizeGuide })
    }
    @Test fun providerAnswersTheComputer() {
        val p = Robolectric.setupContentProvider(AppCatalogProvider::class.java, "com.droiddesk.workspace.catalog")
        app.getSharedPreferences(PcLink.PREFS, 0).edit().putBoolean(PcLink.AUTO_OPEN, false).commit(); PcLink.shared.requestOpen()
        val b = p.call("pcHello", "PC-1", null); assertTrue(b.getBoolean("open")); assertFalse(b.getBoolean("auto")); assertFalse(p.call("pcHello", "PC-1", null).getBoolean("open")); assertEquals("PC-1", PcLink.shared.name)
    }
}
