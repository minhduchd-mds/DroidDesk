package com.droiddesk.workspace

import kotlin.math.roundToInt

/**
 * MIUI vẽ cửa sổ freeform thu nhỏ (ví dụ 0.7) so với kích thước Android báo về, co từ góc trên-trái.
 * Thanh tiêu đề DroidDesk phải khớp kích thước THẬT trên màn hình, nên WmHelper đổi qua lại:
 *   visual  = kích thước nhìn thấy (gửi cho ứng dụng DroidDesk)
 *   logical = kích thước Android dùng khi resizeTask
 * Máy không phải MIUI: hệ số luôn là 1, không đổi gì.
 */
object FreeformScale {
    /** Hệ số hợp lệ trong [0.1, 1]; còn lại coi như không thu nhỏ. */
    fun sane(scale: Float?): Float = if (scale != null && scale >= 0.1f && scale <= 1f) scale else 1f

    fun visual(l: Int, t: Int, r: Int, b: Int, scale: Float): IntArray {
        val s = sane(scale)
        return intArrayOf(l, t, l + ((r - l) * s).roundToInt(), t + ((b - t) * s).roundToInt())
    }

    /**
     * [currentW]/[currentH]: kích thước logic hiện tại của cửa sổ. Khi chỉ di chuyển (kích thước nhìn thấy không đổi)
     * thì giữ nguyên kích thước đó, tránh cửa sổ lệch 1px mỗi lần kéo do làm tròn (vd 478*0.7=334.6 -> 335 -> 478.6).
     */
    fun logical(l: Int, t: Int, r: Int, b: Int, scale: Float, currentW: Int = -1, currentH: Int = -1): IntArray {
        val s = sane(scale)
        val w = if (currentW > 0 && (currentW * s).roundToInt() == r - l) currentW else ((r - l) / s).roundToInt()
        val h = if (currentH > 0 && (currentH * s).roundToInt() == b - t) currentH else ((b - t) / s).roundToInt()
        return intArrayOf(l, t, l + w, t + h)
    }
}
