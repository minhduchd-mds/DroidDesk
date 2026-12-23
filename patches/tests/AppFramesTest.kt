package com.droiddesk.workspace

import android.content.Intent
import android.graphics.Rect
import android.os.SystemClock
import android.view.Display
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.shadows.ShadowLooper
import org.robolectric.shadows.ShadowSettings
import java.util.concurrent.AbstractExecutorService
import java.util.concurrent.TimeUnit

/** Thanh tiêu đề cho cửa sổ ứng dụng: kéo, phóng to, thu nhỏ, đóng — với bộ điều khiển giả. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "w1280dp-h720dp-land")
class AppFramesTest {
    private val ctx get() = ApplicationProvider.getApplicationContext<android.app.Application>()

    /** Chạy ngay trên luồng gọi, để test đọc kết quả tuần tự. */
    class Direct : AbstractExecutorService() {
        private var down = false
        override fun execute(command: Runnable) { if (!down) command.run() }
        override fun shutdown() { down = true }
        override fun shutdownNow(): MutableList<Runnable> { down = true; return mutableListOf() }
        override fun isShutdown() = down
        override fun isTerminated() = down
        override fun awaitTermination(timeout: Long, unit: TimeUnit) = true
    }

    class FakeLink : WmLink {
        val sent = mutableListOf<String>()
        var tasks = mutableListOf("task 41 300 200 900 700 5 1 com.example.chat", "task 42 100 150 600 600 5 1 com.example.video")
        var fail = false
        override fun request(line: String): List<String> {
            if (fail) throw java.io.IOException("no helper")
            sent += line
            val p = line.split(' ')
            when (p[0]) {
                "list" -> return tasks.toList()
                "move" -> tasks = tasks.map { if (it.split(' ')[1] == p[2]) "task ${p[2]} ${p[3]} ${p[4]} ${p[5]} ${p[6]} 5 1 " + it.split(' ')[8] else it }.toMutableList()
                "close" -> tasks.removeAll { it.split(' ')[1] == p[2] }
            }
            return emptyList()
        }
        override fun close() = Unit
    }

    private fun setup(link: FakeLink, overlay: Boolean = true): Triple<DesktopActivity, AppFrames, MutableList<String>> {
        ShadowSettings.setCanDrawOverlays(overlay)
        val a = Robolectric.buildActivity(DesktopActivity::class.java, Intent(ctx, DesktopActivity::class.java).putExtra("requested_display", Display.DEFAULT_DISPLAY)).setup().get()
        val notes = mutableListOf<String>()
        val f = AppFrames(a, 7, { false }, { false }, { Rect(0, 96, 2560, 1300) }, { }, { notes += it }, link, Direct())
        f.start(); ShadowLooper.idleMainLooper()
        return Triple(a, f, notes)
    }

    private fun all(v: View, out: MutableList<View> = mutableListOf()): MutableList<View> { out += v; if (v is ViewGroup) for (i in 0 until v.childCount) all(v.getChildAt(i), out); return out }

    @Test fun listsWindowsAndAddsOneBarEach() {
        val link = FakeLink(); val (_, f, _) = setup(link)
        assertEquals(listOf(41, 42), f.tasks.map { it.id })
        assertTrue(link.sent.first().startsWith("list 7"))
    }

    @Test fun ignoresFullscreenAndOwnTasks() {
        val link = FakeLink()
        link.tasks = mutableListOf("task 1 0 0 2560 1440 1 1 com.example.full", "task 2 0 0 2560 1440 5 1 com.droiddesk.workspace", "task 3 10 200 500 600 5 1 com.example.ok")
        val (_, f, _) = setup(link)
        assertEquals(listOf(3), f.tasks.map { it.id })
    }

    @Test fun dragMovesTheRealWindow() {
        val link = FakeLink(); val (_, f, _) = setup(link)
        val chrome = f.chromeFor(41)!!
        val t = SystemClock.uptimeMillis()
        chrome.dispatchTouchEvent(MotionEvent.obtain(t, t, MotionEvent.ACTION_DOWN, 500f, 180f, 0))
        chrome.dispatchTouchEvent(MotionEvent.obtain(t, t + 16, MotionEvent.ACTION_MOVE, 620f, 260f, 0))
        chrome.dispatchTouchEvent(MotionEvent.obtain(t, t + 32, MotionEvent.ACTION_UP, 620f, 260f, 0))
        ShadowLooper.idleMainLooper()
        assertTrue("phải đưa cửa sổ lên trước: ${link.sent}", link.sent.any { it == "focus 7 41" })
        assertTrue("phải di chuyển cửa sổ: ${link.sent}", link.sent.any { it == "move 7 41 420 280 1020 780" })
    }

    @Test fun dragIsClampedInsideWorkArea() {
        val link = FakeLink(); val (_, f, _) = setup(link)
        val r = f.clampRect(Rect(-3000, -500, -2400, 0))
        assertTrue("phải chừa phần kéo lại được: $r", r.right >= 96 && r.top >= 96)
    }

    @Test fun doubleClickMaximisesAndRestores() {
        val link = FakeLink(); val (_, f, _) = setup(link)
        f.toggleMax(41)
        assertTrue(link.sent.any { it.startsWith("move 7 41 0 ") && it.endsWith(" 2560 1300") })
        f.toggleMax(41)
        assertTrue(link.sent.last().startsWith("move 7 41 300 200 900 700") || link.sent.any { it == "move 7 41 300 200 900 700" })
    }

    @Test fun closeAndMinimizeButtons() {
        val link = FakeLink(); val (_, f, _) = setup(link)
        val chrome = f.chromeFor(42)!!
        all(chrome).first { it.contentDescription == "Thu nhỏ" }.performClick()
        all(chrome).first { it.contentDescription == "Đóng" }.performClick()
        ShadowLooper.idleMainLooper()
        assertTrue(link.sent.contains("min 7 42")); assertTrue(link.sent.contains("close 7 42"))
        assertEquals(listOf(41), f.tasks.map { it.id })
    }

    @Test fun noHelperMeansNoBarsAndNoCrash() {
        val link = FakeLink().apply { fail = true }; val (a, f, _) = setup(link)
        assertTrue(f.tasks.isEmpty()); assertTrue(!f.connected); assertTrue(!a.isFinishing)
        f.stop()
    }

    @Test fun missingOverlayPermissionWarnsOnce() {
        val link = FakeLink(); val (_, f, notes) = setup(link, overlay = false)
        assertEquals(2, f.tasks.size); assertTrue(f.chromeFor(41) == null)
        ShadowLooper.idleMainLooper(800, TimeUnit.MILLISECONDS)
        assertEquals(1, notes.count { it.contains("quyền") })
    }

    @Test fun windowsStyleBarHasWindowsButtons() {
        ShadowSettings.setCanDrawOverlays(true)
        val a = Robolectric.buildActivity(DesktopActivity::class.java, Intent(ctx, DesktopActivity::class.java)).setup().get()
        val f = AppFrames(a, 7, { true }, { true }, { Rect(0, 0, 2560, 1380) }, { }, { }, FakeLink(), Direct())
        f.start(); ShadowLooper.idleMainLooper()
        val chrome = f.chromeFor(41)!!
        assertEquals(listOf("Thu nhỏ", "Phóng to", "Đóng"), all(chrome).mapNotNull { it.contentDescription?.toString() }.filter { it in setOf("Thu nhỏ", "Phóng to", "Đóng") })
    }
}
