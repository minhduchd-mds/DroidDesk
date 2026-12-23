package com.droiddesk.workspace

import android.content.ComponentName
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ActivityInfo
import android.content.pm.ApplicationInfo
import android.content.pm.PackageInfo
import android.view.Display
import android.view.KeyEvent
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.TextView
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.shadows.ShadowDialog
import org.robolectric.shadows.ShadowLooper

/** Desktop v0.21: mở từng cửa sổ, bấm mọi mục cài đặt, đổi kiểu Mac/Windows và Sáng/Tối — không được văng. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "w1280dp-h720dp-land")
class DeskWindowsTest {
    private val ctx get() = ApplicationProvider.getApplicationContext<android.app.Application>()
    private fun intent() = Intent(ctx, DesktopActivity::class.java).putExtra("requested_display", Display.DEFAULT_DISPLAY)

    private fun installApps(n: Int) {
        val spm = shadowOf(ctx.packageManager)
        for (i in 0 until n) {
            val pkg = "com.example.app$i"
            val app = ApplicationInfo().apply { packageName = pkg; enabled = true; name = "App $i" }
            val ai = ActivityInfo().apply { packageName = pkg; name = "$pkg.Main"; exported = true; enabled = true; applicationInfo = app; nonLocalizedLabel = "App $i" }
            spm.installPackage(PackageInfo().apply { packageName = pkg; applicationInfo = app; activities = arrayOf(ai) })
            spm.addResolveInfoForIntent(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), android.content.pm.ResolveInfo().apply { activityInfo = ai; nonLocalizedLabel = "App $i" })
        }
    }

    private fun all(v: View, out: MutableList<View> = mutableListOf()): MutableList<View> {
        out += v; if (v is ViewGroup) for (i in 0 until v.childCount) all(v.getChildAt(i), out); return out
    }
    private fun root(a: DesktopActivity) = a.window.decorView
    private fun byText(a: DesktopActivity, t: String) = all(root(a)).firstOrNull { it is TextView && it.text?.toString() == t }
    private fun byDesc(a: DesktopActivity, t: String) = all(root(a)).firstOrNull { it.contentDescription?.toString() == t }
    private fun clickUp(v: View) { var x: View? = v; while (x != null && !x.hasOnClickListeners()) x = x.parent as? View; x?.performClick(); idle() }
    private fun idle() { ShadowLooper.idleMainLooper(); ShadowDialog.getLatestDialog()?.let { if (it.isShowing) it.dismiss() } }
    private fun ctrl(a: DesktopActivity, code: Int, shift: Boolean = false) {
        val meta = KeyEvent.META_CTRL_ON or KeyEvent.META_CTRL_LEFT_ON or (if (shift) KeyEvent.META_SHIFT_ON else 0)
        a.onKeyShortcut(code, KeyEvent(0, 0, KeyEvent.ACTION_DOWN, code, 0, meta)); idle()
    }
    private fun alive(a: DesktopActivity, step: String) = assertTrue("Desktop đóng sau: $step", !a.isFinishing)

    private fun exercise(style: String, theme: String) {
        ctx.getSharedPreferences("desk", 0).edit().putString("style", style).putString("theme", theme).commit()
        installApps(40)
        val c = Robolectric.buildActivity(DesktopActivity::class.java, intent()).setup()
        val a = c.get(); idle()
        // Ứng dụng: phím tắt, tìm kiếm, nhóm, đổi lưới/danh sách, bấm một ứng dụng.
        ctrl(a, KeyEvent.KEYCODE_K)
        assertTrue("không thấy cửa sổ Ứng dụng ($style/$theme)", byText(a, "Ứng dụng") != null)
        all(root(a)).filterIsInstance<EditText>().firstOrNull()?.let { it.setText("App 1"); idle(); it.setText(""); idle() }
        listOf("Làm việc", "Giải trí", "Tiện ích", "Hệ thống", "Tất cả").forEach { t -> byText(a, t)?.let { clickUp(it) } }
        listOf("Danh sách", "Lưới").forEach { d -> byDesc(a, d)?.let { clickUp(it) } }
        byDesc(a, "Trang 2")?.let { clickUp(it); assertTrue("trang 2 không đổi", byText(a, "App 0") == null && all(root(a)).any { v -> v is TextView && v.text.startsWith("App ") }); byDesc(a, "Trang 1")?.let { p -> clickUp(p) } }
        val tile = byText(a, "App 1"); assertTrue("ứng dụng không hiện trong lưới", tile != null); clickUp(tile!!); alive(a, "mở ứng dụng")
        assertTrue("không mở ứng dụng", shadowOf(a).nextStartedActivity != null || byText(a, "App 1") != null)
        // Tệp tin.
        ctrl(a, KeyEvent.KEYCODE_F, shift = true)
        assertTrue("không thấy cửa sổ Tập tin", byText(a, "Tập tin") != null)
        // Cài đặt: bấm từng mục bên trái rồi mọi nút trong mục (trừ thoát Desktop).
        ctrl(a, KeyEvent.KEYCODE_COMMA)
        for (section in listOf("Chung", "Kết nối thiết bị", "Hiển thị", "Âm thanh", "Bàn phím & Chuột", "Nâng cao")) {
            val row = byDesc(a, section); assertTrue("thiếu mục cài đặt $section", row != null); clickUp(row!!)
            val targets = all(root(a)).filter { it.hasOnClickListeners() && it.isAttachedToWindow }
                .filter { v -> all(v).none { it is TextView && (it.text.contains("Đóng Desktop") || it.text.contains("Kiểu") ) } }
            targets.forEach { if (it.isAttachedToWindow) { it.performClick(); idle() } }
            alive(a, "cài đặt › $section")
            if (byDesc(a, section) == null) ctrl(a, KeyEvent.KEYCODE_COMMA)
        }
        // Đóng lần lượt bằng Ctrl+W và nút Back.
        repeat(4) { ctrl(a, KeyEvent.KEYCODE_W) }
        @Suppress("DEPRECATION") a.onBackPressed(); idle()
        alive(a, "đóng cửa sổ")
        c.pause().stop().destroy()
    }

    @Test fun macLight() = exercise("mac", "light")
    @Test fun macDark() = exercise("mac", "dark")
    @Test fun windowsLight() = exercise("windows", "light")
    @Test fun windowsDark() = exercise("windows", "dark")

    @Test fun styleSwitchFromSettingsRebuildsDesktop() {
        val c = Robolectric.buildActivity(DesktopActivity::class.java, intent()).setup()
        val a = c.get(); idle()
        ctrl(a, KeyEvent.KEYCODE_COMMA)
        val prefs = ctx.getSharedPreferences("desk", 0)
        for ((label, key, want) in listOf(Triple("Kiểu Desktop", "style", "windows"), Triple("Kiểu Desktop", "style", "mac"), Triple("Giao diện", "theme", "dark"), Triple("Giao diện", "theme", "light"))) {
            val row = byText(a, label); assertTrue("thiếu dòng $label", row != null); clickUp(row!!)
            alive(a, "đổi $label")
            assertTrue("$key phải là $want, đang là ${prefs.getString(key, null)}", prefs.getString(key, null) == want)
            assertTrue("Cài đặt phải mở lại sau khi đổi", byText(a, "Cài đặt") != null)
        }
        c.pause().stop().destroy()
    }
}
