package com.droiddesk.workspace

import android.content.Intent
import android.view.Display
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

/** Mở Desktop như người dùng bấm: không được văng ứng dụng. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "w411dp-h891dp")
class DesktopLaunchTest {
    private val ctx get() = ApplicationProvider.getApplicationContext<android.app.Application>()

    private fun desktopIntent() =
        Intent(ctx, DesktopActivity::class.java).putExtra("requested_display", Display.DEFAULT_DISPLAY)

    @Test fun desktopOpensWithoutCrash() {
        val c = Robolectric.buildActivity(DesktopActivity::class.java, desktopIntent()).setup()
        assertFalse(c.get().isFinishing)
        c.pause().stop().destroy()
    }

    @Test fun desktopKeepsSavedLayoutPreset() {
        ctx.getSharedPreferences("workspace", 0).edit().putInt("preset", 2).commit()
        val c = Robolectric.buildActivity(DesktopActivity::class.java, desktopIntent()).setup()
        assertFalse(c.get().isFinishing)
    }

    @Test fun desktopSurvivesBadSavedPreset() {
        ctx.getSharedPreferences("workspace", 0).edit().putInt("preset", 99).commit()
        val c = Robolectric.buildActivity(DesktopActivity::class.java, desktopIntent()).setup()
        assertFalse(c.get().isFinishing)
    }

    @Test fun mainScreenOpenButtonStartsDesktop() {
        val c = Robolectric.buildActivity(MainActivity::class.java).setup()
        val root = c.get().window.decorView
        val pill = findByText(root, "Mở Desktop") ?: findByText(root, "Thử trên điện thoại")
        assertTrue("không thấy nút mở", pill != null)
        clickUp(pill!!)
        val next = shadowOf(c.get()).nextStartedActivity
        assertTrue("không mở DesktopActivity: $next", next?.component?.className == DesktopActivity::class.java.name)
        // Mở activity vừa được yêu cầu, như Android sẽ làm.
        val d = Robolectric.buildActivity(DesktopActivity::class.java, next).setup()
        assertFalse(d.get().isFinishing)
    }

    @Test fun mainScreenRendersRepeatedly() {
        val c = Robolectric.buildActivity(MainActivity::class.java).setup()
        repeat(5) { c.pause().resume() }
        assertFalse(c.get().isFinishing)
    }

    @Test fun secondaryHomeOnMainDisplayFinishesQuietly() {
        val c = Robolectric.buildActivity(SecondaryHomeActivity::class.java).setup()
        assertTrue(c.get().isFinishing)
    }

    private fun findByText(v: android.view.View, text: String): android.view.View? {
        if (v is android.widget.TextView && v.text?.toString() == text) return v
        if (v is android.view.ViewGroup) for (i in 0 until v.childCount) findByText(v.getChildAt(i), text)?.let { return it }
        return null
    }

    private fun clickUp(v: android.view.View) {
        var x: android.view.View? = v
        while (x != null && !x.hasOnClickListeners()) x = x.parent as? android.view.View
        assertTrue("không có view bấm được", x != null)
        x!!.performClick()
    }
}
