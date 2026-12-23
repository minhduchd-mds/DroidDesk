package com.droiddesk.workspace

import android.content.Context
import android.content.res.ColorStateList
import android.graphics.*
import android.graphics.drawable.Drawable
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.view.Gravity
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView

/** Màu và thành phần của giao diện sáng theo mẫu. Ảnh minh họa, logo, nền do chủ dự án cung cấp. */
internal object L {
    val INK = 0xFF0E1A33.toInt()
    val MUTE = 0xFF5B6B85.toInt()
    val ICON = 0xFF334155.toInt()
    val B1 = 0xFF2F6FE8.toInt()
    val B2 = 0xFF1554E6.toInt()
    val TINT = 0xFFEEF4FF.toInt()
    val FOLDER = 0xFFDCE8FF.toInt()
    val OK = 0xFF22A447.toInt()
    val OK_TEXT = 0xFF1F7A3A.toInt()
    val CARD = 0xF0FFFFFF.toInt()
    val LINE = 0x140E1A33
    val BAD = 0xFFB3261E.toInt()
    val BAD_LINE = 0xFFF0C4C0.toInt()
    val BLUE_LINE = 0xFFBAD1FF.toInt()
    val MEDIUM: Typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
    /** Chữ trên thanh menu (Figma: SF Pro 590 và 860). */
    val SEMIBOLD: Typeface = Typeface.create(Typeface.DEFAULT, 600, false)
    val HEAVY: Typeface = Typeface.create(Typeface.DEFAULT, 800, false)
}

internal class CoverDrawable(private val bmp: Bitmap) : Drawable() {
    private val p = Paint(Paint.FILTER_BITMAP_FLAG)
    override fun draw(c: Canvas) {
        val b = bounds; if (b.isEmpty) return
        val s = maxOf(b.width().toFloat() / bmp.width, b.height().toFloat() / bmp.height)
        val w = bmp.width * s; val h = bmp.height * s
        c.save(); c.clipRect(b)
        c.drawBitmap(bmp, null, RectF(b.left + (b.width() - w) / 2, b.top + (b.height() - h) / 2, b.left + (b.width() + w) / 2, b.top + (b.height() + h) / 2), p)
        c.restore()
    }
    override fun setAlpha(a: Int) { p.alpha = a }
    override fun setColorFilter(f: ColorFilter?) { p.colorFilter = f }
    @Deprecated("Deprecated in Android") override fun getOpacity() = PixelFormat.OPAQUE
}

/** Bộ icon nét mảnh (khung 48), vẽ bằng Canvas, cùng hình với ảnh xem trước. fill tô nền cho phần chồng lên nhau. */
internal class GlyphIcon(private val kind: String, private val color: Int, private val fill: Int = Color.WHITE) : Drawable() {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG).apply { strokeCap = Paint.Cap.ROUND; strokeJoin = Paint.Join.ROUND }
    private fun stroke() { p.style = Paint.Style.STROKE; p.color = color; p.strokeWidth = 3f }
    private fun solid(col: Int) { p.style = Paint.Style.FILL; p.color = col }
    private fun monitor(c: Canvas, l: Float, t: Float, r: Float, b: Float) { c.drawRoundRect(RectF(l, t, r, b), 3.5f, 3.5f, p); val mx = (l + r) / 2; c.drawLine(mx, b, mx, b + 6f, p); c.drawLine(mx - 7f, b + 6f, mx + 7f, b + 6f, p) }
    override fun draw(c: Canvas) {
        c.save(); c.translate(bounds.left.toFloat(), bounds.top.toFloat()); c.scale(bounds.width() / 48f, bounds.height() / 48f)
        stroke()
        when (kind) {
            "desktop", "res" -> monitor(c, 6f, 10f, 42f, 32f)
            "apps" -> for ((x, y) in listOf(9f to 9f, 27f to 9f, 9f to 27f, 27f to 27f)) c.drawRoundRect(RectF(x, y, x + 12f, y + 12f), 3.5f, 3.5f, p)
            "mirror" -> { monitor(c, 5f, 9f, 36f, 30f); val ph = RectF(30f, 19f, 42f, 39f); solid(fill); c.drawRoundRect(ph, 2.5f, 2.5f, p); stroke(); c.drawRoundRect(ph, 2.5f, 2.5f, p) }
            "files" -> { val path = Path().apply { moveTo(7f, 14f); lineTo(19f, 14f); lineTo(23f, 18f); lineTo(41f, 18f); lineTo(41f, 37f); lineTo(7f, 37f); close() }; solid(L.FOLDER); c.drawPath(path, p); stroke(); c.drawPath(path, p) }
            "gear" -> {
                val path = Path()
                for (i in 0 until 8) {
                    val a = i * 2 * Math.PI / 8
                    var first = true
                    for ((da, r) in listOf(-0.26 to 12.5, -0.15 to 17.0, 0.15 to 17.0, 0.26 to 12.5)) {
                        val x = (24 + r * Math.cos(a + da)).toFloat(); val y = (24 + r * Math.sin(a + da)).toFloat()
                        if (i == 0 && first) path.moveTo(x, y) else path.lineTo(x, y); first = false
                    }
                }
                path.close(); c.drawPath(path, p); c.drawCircle(24f, 24f, 5.5f, p)
            }
            "cast" -> {
                for (r in listOf(9f, 16f)) { val o = RectF(24f - r, 24f - r, 24f + r, 24f + r); c.drawArc(o, 135f, 90f, false, p); c.drawArc(o, -45f, 90f, false, p) }
                solid(color); c.drawCircle(24f, 24f, 3.2f, p)
            }
            "layout" -> { c.drawRoundRect(RectF(6f, 11f, 22f, 37f), 3f, 3f, p); c.drawRoundRect(RectF(26f, 11f, 42f, 37f), 3f, 3f, p) }
            "rate" -> {
                c.drawPath(Path().apply { moveTo(11f, 13f); lineTo(6f, 13f); lineTo(6f, 35f); lineTo(11f, 35f) }, p)
                c.drawPath(Path().apply { moveTo(37f, 13f); lineTo(42f, 13f); lineTo(42f, 35f); lineTo(37f, 35f) }, p)
                c.drawPath(Path().apply { moveTo(11f, 25f); lineTo(17f, 25f); lineTo(20f, 17f); lineTo(25f, 32f); lineTo(28f, 25f); lineTo(37f, 25f) }, p)
            }
            "sliders" -> for ((y, x) in listOf(14f to 30f, 24f to 18f, 34f to 26f)) { c.drawLine(8f, y, 40f, y, p); solid(fill); c.drawCircle(x, y, 3.8f, p); stroke(); c.drawCircle(x, y, 3.8f, p) }
            "check" -> c.drawPath(Path().apply { moveTo(14f, 25f); lineTo(21f, 32f); lineTo(34f, 17f) }, p.apply { strokeWidth = 4.5f })
            "book" -> {
                c.drawPath(Path().apply { moveTo(24f, 15f); cubicTo(19f, 12f, 13f, 12f, 7f, 13f); lineTo(7f, 35f); cubicTo(13f, 34f, 19f, 34f, 24f, 37f); cubicTo(29f, 34f, 35f, 34f, 41f, 35f); lineTo(41f, 13f); cubicTo(35f, 12f, 29f, 12f, 24f, 15f); close() }, p)
                c.drawLine(24f, 15f, 24f, 37f, p)
            }
            "chevron" -> c.drawPath(Path().apply { moveTo(19f, 12f); lineTo(31f, 24f); lineTo(19f, 36f) }, p)
        }
        c.restore()
    }
    override fun setAlpha(a: Int) { p.alpha = a }
    override fun setColorFilter(f: ColorFilter?) { p.colorFilter = f }
    @Deprecated("Deprecated in Android") override fun getOpacity() = PixelFormat.TRANSLUCENT
}

/** Núm công tắc: chấm trắng nằm gọn trong rãnh, chừa viền 1/8 (không dùng InsetDrawable vì Switch coi lề là bóng và đẩy núm ra ngoài). */
private class Knob(private val size: Int) : Drawable() {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.WHITE }
    override fun draw(c: Canvas) = c.drawCircle(bounds.exactCenterX(), bounds.exactCenterY(), minOf(bounds.width(), bounds.height()) * 0.38f, p)
    override fun getIntrinsicWidth() = size
    override fun getIntrinsicHeight() = size
    override fun setAlpha(a: Int) { p.alpha = a }
    override fun setColorFilter(f: ColorFilter?) { p.colorFilter = f }
    @Deprecated("Deprecated in Android") override fun getOpacity() = PixelFormat.TRANSLUCENT
}

/** Công tắc theo Figma: rãnh 44 × 26 xanh đậm khi bật, núm trắng (công tắc Material mặc định làm nhạt màu rãnh). */
internal fun blueSwitch(c: Context, label: String, on: Boolean, change: (Boolean) -> Unit) = android.widget.Switch(c).apply {
    fun track(color: Int) = GradientDrawable().apply { setColor(color); cornerRadius = Ui.dp(c, 13).toFloat(); setSize(Ui.dp(c, 44), Ui.dp(c, 26)) }
    trackDrawable = android.graphics.drawable.StateListDrawable().apply { addState(intArrayOf(android.R.attr.state_checked), track(L.B2)); addState(intArrayOf(), track(MX.TRACK_OFF)) }
    thumbTextPadding = 0; thumbDrawable = Knob(Ui.dp(c, 26)); trackTintList = null; thumbTintList = null; switchMinWidth = Ui.dp(c, 44)
    background = null; isChecked = on; contentDescription = label; setOnCheckedChangeListener { _, v -> change(v) }
}

internal fun lightCard(c: Context, radius: Int = 22, color: Int = L.CARD): GradientDrawable = GradientDrawable().apply {
    setColor(color); cornerRadius = Ui.dp(c, radius).toFloat(); setStroke(Ui.dp(c, 1), L.LINE)
}

internal fun iconView(c: Context, kind: String, color: Int, size: Int, fill: Int = Color.WHITE) = ImageView(c).apply {
    setImageDrawable(GlyphIcon(kind, color, fill)); importantForAccessibility = android.view.View.IMPORTANT_FOR_ACCESSIBILITY_NO
    layoutParams = LinearLayout.LayoutParams(Ui.dp(c, size), Ui.dp(c, size))
}

/** Nút viên thuốc: icon + chữ ở giữa, mũi tên bên phải. outline: nền xanh nhạt, viền xanh. */
internal fun bluePill(c: Context, label: String, icon: String, outline: Boolean, action: () -> Unit): FrameLayout = FrameLayout(c).apply {
    val r = Ui.dp(c, 28).toFloat()
    val face = if (outline) GradientDrawable().apply { setColor(L.TINT); setStroke(Ui.dp(c, 1) + 1, L.B1); cornerRadius = r }
               else GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT, intArrayOf(L.B1, L.B2)).apply { cornerRadius = r }
    background = RippleDrawable(ColorStateList.valueOf(0x30FFFFFF), face, null)
    elevation = if (outline) 0f else Ui.dp(c, 2).toFloat()
    minimumHeight = Ui.dp(c, 56); isClickable = true; isFocusable = true; contentDescription = label
    val fg = if (outline) L.B2 else Color.WHITE
    val mid = Ui.row(c).apply { gravity = Gravity.CENTER }
    mid.addView(iconView(c, icon, fg, 24, if (outline) L.TINT else L.B2))
    mid.addView(TextView(c).apply { text = label; textSize = 17f; setTextColor(fg); typeface = L.MEDIUM; setPadding(Ui.dp(c, 10), 0, 0, 0) })
    addView(mid, FrameLayout.LayoutParams(-1, Ui.dp(c, 56), Gravity.CENTER))
    addView(iconView(c, "chevron", fg, 22), FrameLayout.LayoutParams(Ui.dp(c, 22), Ui.dp(c, 22), Gravity.END or Gravity.CENTER_VERTICAL).apply { rightMargin = Ui.dp(c, 20) })
    setOnClickListener { action() }
}

internal fun tileView(c: Context, label: String, icon: String, selected: Boolean, action: () -> Unit): LinearLayout = Ui.column(c).apply {
    gravity = Gravity.CENTER; isClickable = true; isFocusable = true; contentDescription = label; minimumHeight = Ui.dp(c, 78)
    background = RippleDrawable(ColorStateList.valueOf(0x220B5BE0),
        if (selected) GradientDrawable(GradientDrawable.Orientation.TL_BR, intArrayOf(L.B1, L.B2)).apply { cornerRadius = Ui.dp(c, 18).toFloat() } else lightCard(c, 18), null)
    elevation = Ui.dp(c, 1).toFloat(); setPadding(Ui.dp(c, 4), Ui.dp(c, 10), Ui.dp(c, 4), Ui.dp(c, 8))
    val fg = if (selected) Color.WHITE else L.B2
    addView(iconView(c, icon, fg, 26, if (selected) L.B2 else Color.WHITE))
    addView(Ui.label(c, label, 12f, if (selected) Color.WHITE else L.INK).apply { typeface = L.MEDIUM; gravity = Gravity.CENTER; maxLines = 2; setPadding(0, Ui.dp(c, 6), 0, 0) }, LinearLayout.LayoutParams(-1, -2))
    setOnClickListener { action() }
}
