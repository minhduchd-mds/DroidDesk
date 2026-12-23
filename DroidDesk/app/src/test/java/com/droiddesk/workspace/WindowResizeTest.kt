package com.droiddesk.workspace

import com.droiddesk.workspace.WindowResize.BOTTOM
import com.droiddesk.workspace.WindowResize.LEFT
import com.droiddesk.workspace.WindowResize.RIGHT
import com.droiddesk.workspace.WindowResize.TOP
import org.junit.Assert.*
import org.junit.Test

class WindowResizeTest {
    private val area = intArrayOf(0, 60, 1920, 1800)   // vùng làm việc: dưới thanh trên, trên Dock
    private val win = intArrayOf(255, 170, 756, 505)   // cửa sổ nhìn thấy (không gồm thanh tiêu đề)
    private val bar = 44

    private fun resize(edges: Int, dx: Int, dy: Int) = WindowResize.apply(win, edges, dx, dy, 320, 200, area, bar)

    @Test fun rightAndBottomGrow() {
        assertArrayEquals(intArrayOf(255, 170, 856, 505), resize(RIGHT, 100, 0))
        assertArrayEquals(intArrayOf(255, 170, 756, 555), resize(BOTTOM, 0, 50))
        assertArrayEquals(intArrayOf(255, 170, 856, 555), resize(RIGHT or BOTTOM, 100, 50))
    }

    @Test fun leftAndTopMoveTheirEdgeOnly() {
        assertArrayEquals(intArrayOf(155, 170, 756, 505), resize(LEFT, -100, 0))
        assertArrayEquals(intArrayOf(255, 140, 756, 505), resize(TOP, 0, -30))
        assertArrayEquals(intArrayOf(205, 150, 756, 505), resize(TOP or LEFT, -50, -20))
    }

    @Test fun neverSmallerThanMinimum() {
        assertArrayEquals(intArrayOf(255, 170, 575, 505), resize(RIGHT, -1000, 0))
        assertArrayEquals(intArrayOf(436, 170, 756, 505), resize(LEFT, 1000, 0))
        assertArrayEquals(intArrayOf(255, 305, 756, 505), resize(TOP, 0, 1000))
        assertArrayEquals(intArrayOf(255, 170, 756, 370), resize(BOTTOM, 0, -1000))
    }

    @Test fun staysInsideWorkAreaWithRoomForTitleBar() {
        assertArrayEquals(intArrayOf(0, 170, 756, 505), resize(LEFT, -5000, 0))
        assertArrayEquals(intArrayOf(255, 104, 756, 505), resize(TOP, 0, -5000))   // 60 + 44: thanh tiêu đề không chui lên thanh trên
        assertArrayEquals(intArrayOf(255, 170, 1920, 1800), resize(RIGHT or BOTTOM, 5000, 5000))
    }

    @Test fun noEdgeNoChange() {
        assertArrayEquals(win, resize(0, 300, 300))
    }

    @Test fun cornersAtStripEnds() {
        // dải trái dài 379: 16 điểm đầu = góc trên-trái, 16 điểm cuối = góc dưới-trái
        assertEquals(LEFT or TOP, WindowResize.edgesAt(LEFT, 3, 379, 16))
        assertEquals(LEFT, WindowResize.edgesAt(LEFT, 200, 379, 16))
        assertEquals(LEFT or BOTTOM, WindowResize.edgesAt(LEFT, 370, 379, 16))
        assertEquals(BOTTOM or RIGHT, WindowResize.edgesAt(BOTTOM, 510, 517, 16))
        assertEquals(BOTTOM, WindowResize.edgesAt(BOTTOM, 500, 517, 16))   // 500 < 517-16: còn là cạnh, chưa tới góc
        assertEquals(TOP or LEFT, WindowResize.edgesAt(TOP, 0, 517, 16))
    }

    @Test fun stripsSitOutsideWindowAndTitleBar() {
        val s = WindowResize.strips(win, bar, 8)
        // trên: phía trên thanh tiêu đề; dưới: dưới đáy cửa sổ; trái/phải: sát hai bên, cao bằng thanh + cửa sổ
        assertArrayEquals(intArrayOf(247, 118, 764, 126), s[0])
        assertArrayEquals(intArrayOf(247, 505, 764, 513), s[1])
        assertArrayEquals(intArrayOf(247, 126, 255, 505), s[2])
        assertArrayEquals(intArrayOf(756, 126, 764, 505), s[3])
        for (r in s) assertFalse("dải không được đè lên cửa sổ", r[0] < win[2] && r[2] > win[0] && r[1] < win[3] && r[3] > win[1] - bar)
    }
}
