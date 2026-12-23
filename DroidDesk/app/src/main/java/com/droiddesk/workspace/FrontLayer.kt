package com.droiddesk.workspace

import android.app.Activity
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.DashPathEffect
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PixelFormat
import android.graphics.Rect
import android.graphics.RectF
import android.os.Build
import android.provider.Settings
import android.view.Gravity
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.FrameLayout

/** Khung chứa một thứ nổi trên ứng dụng: báo khi bấm ra ngoài, chuyển phím tắt về Desktop. */
internal class FrontHost(c: Context, private val onOutside: (MotionEvent) -> Unit, private val onKey: (KeyEvent) -> Boolean = { false }) : FrameLayout(c) {
    init { clipChildren = false; clipToPadding = false }
    override fun dispatchTouchEvent(e: MotionEvent): Boolean {
        if (e.actionMasked == MotionEvent.ACTION_OUTSIDE) { onOutside(e); return true }
        return super.dispatchTouchEvent(e)
    }
    override fun dispatchKeyEvent(e: KeyEvent): Boolean = super.dispatchKeyEvent(e) || onKey(e)
}

/**
 * Lớp nằm trên cửa sổ ứng dụng Android. MIUI luôn giữ cửa sổ tự do ở trên Desktop, nên cửa sổ DroidDesk (Cài đặt, Tập tin, Điều khiển…),
 * menu và thông báo chỉ đè lên được ứng dụng khi là cửa sổ nổi (quyền đã cấp sẵn cho thanh tiêu đề).
 */
internal class FrontLayer(private val act: Activity) {
    private val wm: WindowManager by lazy {
        val ctx: Context = if (Build.VERSION.SDK_INT >= 30) act.createWindowContext(WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, null) else act
        ctx.getSystemService(WindowManager::class.java)
    }
    private val shown = LinkedHashSet<View>()
    val available: Boolean get() = Settings.canDrawOverlays(act)

    /** [r] theo toạ độ màn hình; rộng / cao = -1 nghĩa là kín màn hình, -2 là vừa nội dung. */
    fun add(v: View, x: Int, y: Int, w: Int, h: Int, title: String, focusable: Boolean = false, touchable: Boolean = true): Boolean {
        val flags = WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or
            (if (touchable) WindowManager.LayoutParams.FLAG_WATCH_OUTSIDE_TOUCH or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL else WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE) or
            (if (focusable) 0 else WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE)
        val lp = WindowManager.LayoutParams(w, h, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, flags, PixelFormat.TRANSLUCENT)
            .apply { gravity = Gravity.TOP or Gravity.START; this.x = x; this.y = y; this.title = "DroidDesk $title" }
        val ok = runCatching { wm.addView(v, lp) }.isSuccess
        if (ok) shown += v
        return ok
    }
    fun move(v: View, x: Int, y: Int, w: Int, h: Int) {
        val lp = v.layoutParams as? WindowManager.LayoutParams ?: return
        if (v !in shown || (lp.x == x && lp.y == y && lp.width == w && lp.height == h)) return
        lp.x = x; lp.y = y; lp.width = w; lp.height = h
        runCatching { wm.updateViewLayout(v, lp) }
    }
    /** Đưa lên trên cùng: Android xếp cửa sổ nổi theo thứ tự thêm vào. */
    fun raise(v: View) {
        val lp = v.layoutParams as? WindowManager.LayoutParams ?: return
        if (v !in shown || shown.last() === v) return
        runCatching { wm.removeViewImmediate(v); wm.addView(v, lp) }
        shown.remove(v); shown += v
    }
    fun remove(v: View) { if (shown.remove(v)) runCatching { wm.removeViewImmediate(v) } }
    fun clear() = shown.toList().forEach { remove(it) }
}

/**
 * Dấu hiệu kéo dãn theo Figma C7. scrcpy không truyền hình con trỏ của Android, nên DroidDesk tự vẽ mũi tên hai chiều cạnh con trỏ;
 * khi kéo thì hiện khung nét đứt và kích thước, thả ra mới đổi cỡ thật (ứng dụng không phải vẽ lại liên tục).
 */
internal class ResizeGuide(c: Context) : View(c) {
    private val d = resources.displayMetrics.density
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    private var frame: RectF? = null
    private var x = 0f; private var y = 0f; private var edges = 0
    init { importantForAccessibility = IMPORTANT_FOR_ACCESSIBILITY_NO }

    fun show(frame: RectF?, x: Float, y: Float, edges: Int) { this.frame = frame; this.x = x; this.y = y; this.edges = edges; invalidate() }

    override fun onDraw(c: Canvas) {
        frame?.let { r ->
            val radius = MX.R_WIN_MAC * d
            p.style = Paint.Style.FILL; p.color = FILL; c.drawRoundRect(r, radius, radius, p)
            p.style = Paint.Style.STROKE; p.color = MX.ACCENT_STRONG; p.strokeWidth = 2 * d; p.pathEffect = DashPathEffect(floatArrayOf(8 * d, 6 * d), 0f)
            c.drawRoundRect(r, radius, radius, p); p.pathEffect = null
            val label = "${(r.width() / d).toInt()} × ${(r.height() / d).toInt()}"
            p.style = Paint.Style.FILL; p.textSize = MX.T_CAPTION * d; p.typeface = L.MEDIUM
            val w = p.measureText(label) + 16 * d; val h = 24 * d
            val left = (x - w - 12 * d).coerceIn(0f, maxOf(0f, width - w)); val top = (y + 16 * d).coerceIn(0f, maxOf(0f, height - h))
            p.color = LABEL; c.drawRoundRect(RectF(left, top, left + w, top + h), 6 * d, 6 * d, p)
            p.color = Color.WHITE; c.drawText(label, left + 8 * d, top + h / 2 - (p.ascent() + p.descent()) / 2, p)
        }
        if (edges != 0) arrow(c)
    }

    /** Mũi tên hai chiều đen viền trắng, lệch khỏi con trỏ của máy tính để không bị che. */
    private fun arrow(c: Canvas) {
        c.save(); c.translate(x + 14 * d, y + 14 * d); c.rotate(angle(edges)); c.scale(d, d)
        val path = Path().apply {
            moveTo(-10f, 0f); lineTo(-4f, -5f); lineTo(-4f, -1.5f); lineTo(4f, -1.5f); lineTo(4f, -5f); lineTo(10f, 0f)
            lineTo(4f, 5f); lineTo(4f, 1.5f); lineTo(-4f, 1.5f); lineTo(-4f, 5f); close()
        }
        p.strokeJoin = Paint.Join.ROUND; p.style = Paint.Style.STROKE; p.strokeWidth = 3f; p.color = Color.WHITE; c.drawPath(path, p)
        p.style = Paint.Style.FILL; p.color = Color.BLACK; c.drawPath(path, p); c.restore()
    }

    companion object {
        private const val FILL = 0x1F2F6FE8; private const val LABEL = 0xE6262B36.toInt()
        /** Góc xoay mũi tên theo cạnh đang kéo: ngang, dọc, chéo ↘ hoặc chéo ↗. */
        fun angle(edges: Int): Float = when (edges) {
            WindowResize.LEFT, WindowResize.RIGHT -> 0f
            WindowResize.TOP, WindowResize.BOTTOM -> 90f
            WindowResize.TOP or WindowResize.LEFT, WindowResize.BOTTOM or WindowResize.RIGHT -> 45f
            else -> -45f
        }
    }
}

/** Hiện [ResizeGuide] trên mọi cửa sổ; chưa có quyền nổi thì vẽ trong Desktop. Mọi toạ độ theo màn hình. */
internal class GuideLayer(private val act: Activity, private val front: FrontLayer, private val fallback: () -> FrameLayout?) {
    private var view: ResizeGuide? = null
    private val at = IntArray(2)
    private fun ensure(): ResizeGuide? {
        view?.let { return it }
        val v = ResizeGuide(act)
        if (front.available && front.add(v, 0, 0, -1, -1, "guide", touchable = false)) at.fill(0)
        else { val box = fallback() ?: return null; box.getLocationOnScreen(at); v.elevation = 99 * act.resources.displayMetrics.density; box.addView(v, FrameLayout.LayoutParams(-1, -1)) }
        view = v
        return v
    }
    fun hover(x: Float, y: Float, edges: Int) { ensure()?.show(null, x - at[0], y - at[1], edges) }
    fun drag(r: Rect, x: Float, y: Float, edges: Int) { ensure()?.show(RectF(r).apply { offset(-at[0].toFloat(), -at[1].toFloat()) }, x - at[0], y - at[1], edges) }
    fun hide() { val v = view ?: return; view = null; front.remove(v); (v.parent as? FrameLayout)?.removeView(v) }

    /** Gắn dấu hiệu rê chuột cho một dải kéo dãn. */
    fun watch(strip: EdgeStrip) = strip.setOnHoverListener { _, e ->
        when (e.actionMasked) {
            MotionEvent.ACTION_HOVER_ENTER, MotionEvent.ACTION_HOVER_MOVE -> hover(e.rawX, e.rawY, strip.edgesAt(e.x, e.y))
            MotionEvent.ACTION_HOVER_EXIT -> hide()
        }
        false
    }
}
