package com.droiddesk.workspace

import kotlin.math.max
import kotlin.math.min

/**
 * Kéo dãn cửa sổ ứng dụng kiểu macOS: 4 cạnh + 4 góc.
 * Mọi hình chữ nhật là IntArray [trái, trên, phải, dưới] theo toạ độ màn hình, kích thước NHÌN THẤY,
 * không gồm thanh tiêu đề (thanh nằm ngay trên cạnh trên).
 */
object WindowResize {
    const val LEFT = 1; const val TOP = 2; const val RIGHT = 4; const val BOTTOM = 8

    /** Kéo các cạnh [edges] đi (dx, dy); giữ kích thước tối thiểu và nằm trong vùng làm việc (chừa chỗ thanh tiêu đề). */
    fun apply(start: IntArray, edges: Int, dx: Int, dy: Int, minW: Int, minH: Int, area: IntArray, barH: Int): IntArray {
        var l = start[0]; var t = start[1]; var r = start[2]; var b = start[3]
        if (edges and LEFT != 0) l = min(max(l + dx, area[0]), r - minW)
        if (edges and RIGHT != 0) r = max(min(r + dx, area[2]), l + minW)
        if (edges and TOP != 0) t = min(max(t + dy, area[1] + barH), b - minH)
        if (edges and BOTTOM != 0) b = max(min(b + dy, area[3]), t + minH)
        return intArrayOf(l, t, r, b)
    }

    /** Cạnh nào được kéo khi chạm vào dải [side] tại vị trí [pos] dọc theo dải dài [length]: hai đầu dải là góc. */
    fun edgesAt(side: Int, pos: Int, length: Int, corner: Int): Int {
        val vertical = side == LEFT || side == RIGHT
        val head = if (vertical) TOP else LEFT
        val tail = if (vertical) BOTTOM else RIGHT
        return side or when { pos < corner -> head; pos >= length - corner -> tail; else -> 0 }
    }

    /**
     * 4 dải nhận kéo dày [k] nằm NGOÀI cửa sổ + thanh tiêu đề, để không che nội dung ứng dụng:
     * [0] trên (phía trên thanh tiêu đề), [1] dưới, [2] trái, [3] phải. Dải trên/dưới phủ cả góc.
     */
    fun strips(win: IntArray, barH: Int, k: Int): Array<IntArray> {
        val (l, t, r, b) = win
        val top = t - barH
        return arrayOf(
            intArrayOf(l - k, top - k, r + k, top),
            intArrayOf(l - k, b, r + k, b + k),
            intArrayOf(l - k, top, l, b),
            intArrayOf(r, top, r + k, b),
        )
    }

    val SIDES = intArrayOf(TOP, BOTTOM, LEFT, RIGHT)
}
