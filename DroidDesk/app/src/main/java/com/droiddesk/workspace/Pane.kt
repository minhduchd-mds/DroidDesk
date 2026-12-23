package com.droiddesk.workspace

import android.annotation.SuppressLint
import android.content.Context
import android.view.MotionEvent
import android.view.View
import android.widget.FrameLayout

/**
 * Một cửa sổ DroidDesk (Ứng dụng, Tập tin, Cài đặt…). [face] là phần nhìn thấy; viền trong suốt dày [margin] quanh nó
 * chứa bóng đổ và các dải kéo dãn, nên kéo dãn không che nội dung. Cửa sổ nằm trong Desktop, hoặc trong [host] khi nổi trên ứng dụng.
 */
@SuppressLint("ViewConstructor")
internal class Pane(c: Context, private val margin: Int, private val onPress: () -> Unit) : FrameLayout(c) {
    val face = FrameLayout(c)
    var px = 0; var py = 0; var pw = 0; var ph = 0
    /** Phóng to kín vùng làm việc: không còn viền để không chặn thanh trên và Dock. */
    var full = false
    var host: FrontHost? = null
    val edge get() = if (full) 0 else margin
    private val strips = mutableListOf<View>()

    init { clipChildren = false; clipToPadding = false; setPadding(margin, margin, margin, margin); addView(face, LayoutParams(-1, -1)) }

    /** Dải kéo dãn nằm trong viền, ngoài phần nhìn thấy. */
    fun addStrip(v: View, lp: LayoutParams) { lp.setMargins(-margin, -margin, -margin, -margin); strips += v; addView(v, lp) }

    override fun setPadding(l: Int, t: Int, r: Int, b: Int) {
        super.setPadding(l, t, r, b)
        @Suppress("UNNECESSARY_SAFE_CALL") strips?.forEach { it.visibility = if (l == 0) GONE else VISIBLE }
    }

    /** Bấm vào đâu trong cửa sổ cũng đưa nó lên trên. Làm khi thả tay để không cắt ngang cú bấm. */
    override fun dispatchTouchEvent(e: MotionEvent): Boolean {
        val handled = super.dispatchTouchEvent(e)
        if (e.actionMasked == MotionEvent.ACTION_UP) post { onPress() }
        return handled
    }
}
