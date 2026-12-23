package com.droiddesk.workspace

import android.content.Context
import android.content.pm.ApplicationInfo
import android.content.res.ColorStateList
import android.graphics.*
import android.graphics.drawable.Drawable
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.view.Gravity
import android.view.View
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView

/** Tuỳ chọn Desktop: kiểu (macOS / Windows), giao diện (sáng / tối), thông báo, hình nền. */
internal class DeskPrefs(c: Context) {
    private val p = c.getSharedPreferences("desk", Context.MODE_PRIVATE)
    var style: String get() = p.getString("style", "mac") ?: "mac"; set(v) { p.edit().putString("style", v).apply() }
    var theme: String get() = p.getString("theme", "light") ?: "light"; set(v) { p.edit().putString("theme", v).apply() }
    var notify: Boolean get() = p.getBoolean("notify", true); set(v) { p.edit().putBoolean("notify", v).apply() }
    var wallpaper: Int get() = p.getInt("wallpaper", 0); set(v) { p.edit().putInt("wallpaper", v).apply() }
    var bannerDismissed: Boolean get() = p.getBoolean("freeform_banner", false); set(v) { p.edit().putBoolean("freeform_banner", v).apply() }
    val windows get() = style == "windows"
    val dark get() = theme == "dark"
}

/** Bảng màu cho cửa sổ: kính xanh (như cửa sổ Ứng dụng) hoặc trắng (Tệp tin, Cài đặt khi giao diện Sáng). */
internal class DeskPalette(val glass: Boolean) {
    val text = if (glass) Color.WHITE else 0xFF0E1A33.toInt()
    val muted = if (glass) 0xCCE3ECFF.toInt() else 0xFF5B6B85.toInt()
    val field = if (glass) 0x29FFFFFF else 0xFFF1F4F9.toInt()
    val fieldLine = if (glass) 0x47FFFFFF else 0x140E1A33
    val chip = if (glass) 0x24FFFFFF else 0xFFF1F4F9.toInt()
    val hover = if (glass) 0x1FFFFFFF else 0x143D8BFF
    val select = if (glass) 0x33FFFFFF else 0x1F3D8BFF
    val selectText = if (glass) Color.WHITE else 0xFF1554E6.toInt()
    val line = if (glass) 0x24FFFFFF else 0x120E1A33
    val icon = if (glass) Color.WHITE else 0xFF334155.toInt()
    fun body(c: Context, radius: Int): Drawable = if (glass)
        GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, intArrayOf(0xC23468B8.toInt(), 0xCC1E4690.toInt())).apply {
            cornerRadius = Ui.dp(c, radius).toFloat(); setStroke(Ui.dp(c, 1), 0x73FFFFFF)
        }
    else GradientDrawable().apply { setColor(0xFAFBFDFF.toInt()); cornerRadius = Ui.dp(c, radius).toFloat(); setStroke(Ui.dp(c, 1), 0x1F0E1A33) }
    companion object {
        const val BLUE = 0xFF3D8BFF.toInt()
        const val BLUE2 = 0xFF1554E6.toInt()
        fun blueGradient(c: Context, radius: Int) = GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT, intArrayOf(BLUE, BLUE2)).apply { cornerRadius = Ui.dp(c, radius).toFloat() }
    }
}

/** Bộ icon nét mảnh khung 24, vẽ bằng Canvas. */
internal class LineIcon(private val kind: String, private val color: Int, private val level: Float = 1f) : Drawable() {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG).apply { strokeCap = Paint.Cap.ROUND; strokeJoin = Paint.Join.ROUND }
    private fun s(w: Float = 1.8f) { p.style = Paint.Style.STROKE; p.strokeWidth = w; p.color = color }
    private fun f(col: Int = color) { p.style = Paint.Style.FILL; p.color = col }
    private fun rr(c: Canvas, l: Float, t: Float, r: Float, b: Float, rad: Float) = c.drawRoundRect(RectF(l, t, r, b), rad, rad, p)
    override fun draw(c: Canvas) {
        c.save(); c.translate(bounds.left.toFloat(), bounds.top.toFloat()); c.scale(bounds.width() / 24f, bounds.height() / 24f); s()
        when (kind) {
            "bell" -> { c.drawPath(Path().apply { moveTo(6f, 16.5f); lineTo(6f, 11f); cubicTo(6f, 7.4f, 8.6f, 5f, 12f, 5f); cubicTo(15.4f, 5f, 18f, 7.4f, 18f, 11f); lineTo(18f, 16.5f); lineTo(19.5f, 18f); lineTo(4.5f, 18f); close() }, p); c.drawLine(10.3f, 20.5f, 13.7f, 20.5f, p) }
            "wifi" -> { for (r in listOf(4.2f, 7.6f, 11f)) c.drawArc(RectF(12 - r, 19 - r, 12 + r, 19 + r), 225f, 90f, false, p); f(); c.drawCircle(12f, 18.6f, 1.4f, p) }
            "volume" -> { c.drawPath(Path().apply { moveTo(4f, 9.5f); lineTo(7.5f, 9.5f); lineTo(12f, 5.5f); lineTo(12f, 18.5f); lineTo(7.5f, 14.5f); lineTo(4f, 14.5f); close() }, p); c.drawArc(RectF(12f, 8.5f, 17f, 15.5f), -55f, 110f, false, p); c.drawArc(RectF(12f, 5.5f, 20.5f, 18.5f), -55f, 110f, false, p) }
            "battery" -> { rr(c, 2.5f, 7.5f, 19.5f, 16.5f, 2.6f); f(); rr(c, 20.3f, 10.3f, 21.8f, 13.7f, 0.8f); rr(c, 4.5f, 9.5f, 4.5f + 13f * level.coerceIn(0.08f, 1f), 14.5f, 1.2f) }
            "phone" -> { rr(c, 7f, 3f, 17f, 21f, 2.6f); c.drawLine(10.5f, 18f, 13.5f, 18f, p) }
            "search" -> { c.drawCircle(10.5f, 10.5f, 6f, p); c.drawLine(15f, 15f, 20f, 20f, p.apply { strokeWidth = 2.1f }) }
            "grid" -> for ((x, y) in listOf(4f to 4f, 13.5f to 4f, 4f to 13.5f, 13.5f to 13.5f)) rr(c, x, y, x + 6.5f, y + 6.5f, 1.6f)
            "list" -> for (y in listOf(6f, 12f, 18f)) { c.drawLine(9f, y, 20f, y, p); f(); c.drawCircle(5f, y, 1.3f, p); s() }
            "all" -> { rr(c, 4f, 4.5f, 20f, 19.5f, 2.5f); c.drawLine(8f, 9.5f, 16f, 9.5f, p); c.drawLine(8f, 14.5f, 13f, 14.5f, p) }
            "work" -> { rr(c, 3.5f, 7.5f, 20.5f, 19f, 2.4f); c.drawPath(Path().apply { moveTo(9f, 7.5f); lineTo(9f, 5.5f); lineTo(15f, 5.5f); lineTo(15f, 7.5f) }, p); c.drawLine(3.5f, 12.5f, 20.5f, 12.5f, p) }
            "play" -> { c.drawCircle(12f, 12f, 8.5f, p); c.drawPath(Path().apply { moveTo(10.2f, 8.6f); lineTo(15.6f, 12f); lineTo(10.2f, 15.4f); close() }, p) }
            "tools" -> for ((x, y) in listOf(4f to 4f, 13.5f to 4f, 4f to 13.5f, 13.5f to 13.5f)) rr(c, x, y, x + 6.5f, y + 6.5f, 1.6f)
            "gear" -> {
                val path = Path()
                for (i in 0 until 8) {
                    val a = i * 2 * Math.PI / 8
                    for ((j, pair) in listOf(-0.27 to 6.3, -0.16 to 8.6, 0.16 to 8.6, 0.27 to 6.3).withIndex()) {
                        val x = (12 + pair.second * Math.cos(a + pair.first)).toFloat(); val y = (12 + pair.second * Math.sin(a + pair.first)).toFloat()
                        if (i == 0 && j == 0) path.moveTo(x, y) else path.lineTo(x, y)
                    }
                }
                path.close(); c.drawPath(path, p); c.drawCircle(12f, 12f, 2.8f, p)
            }
            "clock" -> { c.drawCircle(12f, 12f, 8.5f, p); c.drawPath(Path().apply { moveTo(12f, 7.5f); lineTo(12f, 12f); lineTo(15f, 14f) }, p) }
            "download" -> { c.drawLine(12f, 4f, 12f, 14.5f, p); c.drawPath(Path().apply { moveTo(7.5f, 10.5f); lineTo(12f, 15f); lineTo(16.5f, 10.5f) }, p); c.drawPath(Path().apply { moveTo(4.5f, 15.5f); lineTo(4.5f, 19.5f); lineTo(19.5f, 19.5f); lineTo(19.5f, 15.5f) }, p) }
            "image" -> { rr(c, 3.5f, 5f, 20.5f, 19f, 2.4f); c.drawCircle(9f, 10f, 1.7f, p); c.drawPath(Path().apply { moveTo(4f, 17.5f); lineTo(9.5f, 12.5f); lineTo(13f, 15.5f); lineTo(15.5f, 13.5f); lineTo(20f, 17.5f) }, p) }
            "video" -> { rr(c, 3.5f, 6f, 15.5f, 18f, 2.4f); c.drawPath(Path().apply { moveTo(15.5f, 10.5f); lineTo(20.5f, 7.5f); lineTo(20.5f, 16.5f); lineTo(15.5f, 13.5f) }, p) }
            "doc" -> { c.drawPath(Path().apply { moveTo(6f, 3.5f); lineTo(14f, 3.5f); lineTo(18.5f, 8f); lineTo(18.5f, 20.5f); lineTo(6f, 20.5f); close() }, p); c.drawLine(9f, 12f, 15.5f, 12f, p); c.drawLine(9f, 16f, 15.5f, 16f, p) }
            "music" -> { c.drawPath(Path().apply { moveTo(9.5f, 17f); lineTo(9.5f, 5.5f); lineTo(19f, 4f); lineTo(19f, 15.5f) }, p); c.drawCircle(7.3f, 17f, 2.3f, p); c.drawCircle(16.8f, 15.5f, 2.3f, p) }
            "android" -> { c.drawArc(RectF(5f, 7f, 19f, 21f), 180f, 180f, true, p); f(); c.drawCircle(9.4f, 11.2f, 1f, p); c.drawCircle(14.6f, 11.2f, 1f, p); s(); c.drawLine(8f, 7.5f, 6.5f, 5f, p); c.drawLine(16f, 7.5f, 17.5f, 5f, p) }
            "share" -> { c.drawCircle(17.5f, 6f, 2.4f, p); c.drawCircle(6.5f, 12f, 2.4f, p); c.drawCircle(17.5f, 18f, 2.4f, p); c.drawLine(8.6f, 10.8f, 15.4f, 7.2f, p); c.drawLine(8.6f, 13.2f, 15.4f, 16.8f, p) }
            "more" -> { f(); for (x in listOf(6f, 12f, 18f)) c.drawCircle(x, 12f, 1.8f, p) }
            "folder" -> c.drawPath(Path().apply { moveTo(3.5f, 7f); lineTo(9.5f, 7f); lineTo(11.5f, 9f); lineTo(20.5f, 9f); lineTo(20.5f, 19f); lineTo(3.5f, 19f); close() }, p)
            "back" -> c.drawPath(Path().apply { moveTo(15f, 5f); lineTo(8f, 12f); lineTo(15f, 19f) }, p)
            "forward", "chevron" -> c.drawPath(Path().apply { moveTo(9f, 5f); lineTo(16f, 12f); lineTo(9f, 19f) }, p)
            "close" -> { c.drawLine(6.5f, 6.5f, 17.5f, 17.5f, p); c.drawLine(17.5f, 6.5f, 6.5f, 17.5f, p) }
            "min" -> c.drawLine(6f, 12.5f, 18f, 12.5f, p)
            "max" -> rr(c, 6.5f, 6.5f, 17.5f, 17.5f, 1.5f)
            "monitor" -> { rr(c, 3f, 4.5f, 21f, 16f, 2f); c.drawLine(12f, 16f, 12f, 19.5f, p); c.drawLine(8f, 19.5f, 16f, 19.5f, p) }
            "link" -> { rr(c, 2.5f, 5f, 15f, 14.5f, 1.6f); rr(c, 16.5f, 8f, 21.5f, 18.5f, 1.4f); c.drawLine(8.75f, 14.5f, 8.75f, 18f, p); c.drawLine(5.5f, 18f, 12f, 18f, p) }
            "keyboard" -> { rr(c, 2.5f, 6f, 21.5f, 18f, 2.2f); f(); for (x in listOf(6f, 9.3f, 12.6f, 15.9f)) c.drawCircle(x, 10f, 0.9f, p); s(); c.drawLine(7.5f, 14.5f, 16.5f, 14.5f, p) }
            "sliders" -> for ((y, x) in listOf(6.5f to 15f, 12f to 8.5f, 17.5f to 13f)) { c.drawLine(4f, y, 20f, y, p); f(Color.TRANSPARENT); s(); c.drawCircle(x, y, 2f, p) }
            "moon" -> c.drawPath(Path().apply { moveTo(15.5f, 4.5f); cubicTo(10f, 5f, 7.5f, 11f, 10.5f, 15.5f); cubicTo(13f, 19f, 18f, 19.5f, 20f, 17f); cubicTo(14f, 17f, 11.5f, 10f, 15.5f, 4.5f); close() }, p)
            "windows" -> { rr(c, 3.5f, 3.5f, 11f, 11f, 1f); rr(c, 13f, 3.5f, 20.5f, 11f, 1f); rr(c, 3.5f, 13f, 11f, 20.5f, 1f); rr(c, 13f, 13f, 20.5f, 20.5f, 1f) }
        }
        c.restore()
    }
    override fun setAlpha(a: Int) { p.alpha = a }
    override fun setColorFilter(cf: ColorFilter?) { p.colorFilter = cf }
    @Deprecated("Deprecated in Android") override fun getOpacity() = PixelFormat.TRANSLUCENT
}

/** Icon bóng kiểu Dock: ô bo tròn có dải màu, vệt sáng phía trên và hình nét trắng. */
internal class GlossIcon(private val kind: String, private val top: Int, private val bottom: Int, private val folder: Boolean = false) : Drawable() {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    override fun draw(c: Canvas) {
        val b = bounds; if (b.isEmpty) return
        c.save(); c.translate(b.left.toFloat(), b.top.toFloat()); c.scale(b.width() / 64f, b.height() / 64f)
        p.style = Paint.Style.FILL
        if (folder) {
            p.shader = LinearGradient(0f, 10f, 0f, 56f, top, bottom, Shader.TileMode.CLAMP)
            c.drawPath(Path().apply { moveTo(6f, 16f); quadTo(6f, 11f, 11f, 11f); lineTo(24f, 11f); lineTo(29f, 16f); lineTo(53f, 16f); quadTo(58f, 16f, 58f, 21f); lineTo(58f, 50f); quadTo(58f, 55f, 53f, 55f); lineTo(11f, 55f); quadTo(6f, 55f, 6f, 50f); close() }, p)
            p.shader = LinearGradient(0f, 22f, 0f, 55f, lighten(top, 0.18f), bottom, Shader.TileMode.CLAMP)
            c.drawRoundRect(RectF(6f, 22f, 58f, 55f), 5f, 5f, p)
        } else {
            p.shader = LinearGradient(0f, 4f, 0f, 60f, top, bottom, Shader.TileMode.CLAMP)
            c.drawRoundRect(RectF(4f, 4f, 60f, 60f), 15f, 15f, p)
            p.shader = LinearGradient(0f, 4f, 0f, 34f, 0x66FFFFFF, 0x00FFFFFF, Shader.TileMode.CLAMP)
            c.drawRoundRect(RectF(6f, 5f, 58f, 34f), 13f, 13f, p)
            p.shader = null; p.style = Paint.Style.STROKE; p.strokeWidth = 1f; p.color = 0x55FFFFFF
            c.drawRoundRect(RectF(4.5f, 4.5f, 59.5f, 59.5f), 14.5f, 14.5f, p)
        }
        p.shader = null; p.style = Paint.Style.FILL
        if (kind == "apps9") {
            p.color = Color.WHITE
            for (i in 0..8) { val x = 19f + (i % 3) * 10.5f; val y = 19f + (i / 3) * 10.5f; c.drawRoundRect(RectF(x, y, x + 6.5f, y + 6.5f), 1.8f, 1.8f, p) }
        } else if (kind.isNotEmpty()) {
            val g = LineIcon(kind, Color.WHITE); val o = if (folder) 22 else 16
            g.setBounds(o, if (folder) 25 else 16, 64 - o, if (folder) 53 else 48); g.draw(c)
        }
        c.restore()
    }
    private fun lighten(col: Int, t: Float): Int = Color.argb(Color.alpha(col), (Color.red(col) + (255 - Color.red(col)) * t).toInt(), (Color.green(col) + (255 - Color.green(col)) * t).toInt(), (Color.blue(col) + (255 - Color.blue(col)) * t).toInt())
    override fun setAlpha(a: Int) { p.alpha = a }
    override fun setColorFilter(cf: ColorFilter?) { p.colorFilter = cf }
    @Deprecated("Deprecated in Android") override fun getOpacity() = PixelFormat.TRANSLUCENT
    companion object {
        fun dock(kind: String): GlossIcon = when (kind) {
            "desktop" -> GlossIcon("monitor", 0xFF5AB0FF.toInt(), 0xFF1463E6.toInt())
            "apps" -> GlossIcon("apps9", 0xFFA796FF.toInt(), 0xFF5B44DD.toInt())
            "files" -> GlossIcon("folder", 0xFF7CC8FF.toInt(), 0xFF2A7FEF.toInt())
            "settings" -> GlossIcon("gear", 0xFFD0D9E8.toInt(), 0xFF7E8BA3.toInt())
            else -> GlossIcon("more", 0xFFB8C2D3.toInt(), 0xFF6B778C.toInt())
        }
    }
}

internal fun lineIcon(c: Context, kind: String, color: Int, size: Int, level: Float = 1f) = ImageView(c).apply {
    setImageDrawable(LineIcon(kind, color, level)); importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO
    layoutParams = LinearLayout.LayoutParams(Ui.dp(c, size), Ui.dp(c, size))
}

internal fun deskText(c: Context, value: String, size: Float, color: Int, medium: Boolean = false) = TextView(c).apply {
    text = value; textSize = size; setTextColor(color); if (medium) typeface = L.MEDIUM; maxLines = 1; ellipsize = android.text.TextUtils.TruncateAt.END
}

internal fun pressable(c: Context, view: View, palette: DeskPalette, radius: Int, base: Int = Color.TRANSPARENT) {
    view.isClickable = true; view.isFocusable = true
    view.background = RippleDrawable(ColorStateList.valueOf(palette.hover), GradientDrawable().apply { setColor(base); cornerRadius = Ui.dp(c, radius).toFloat() }, GradientDrawable().apply { setColor(Color.WHITE); cornerRadius = Ui.dp(c, radius).toFloat() })
}

/** Nhóm ứng dụng cho các thẻ Tất cả / Làm việc / Giải trí / Tiện ích / Hệ thống. */
internal object AppGroups {
    val names = listOf("Tất cả" to "all", "Làm việc" to "work", "Giải trí" to "play", "Tiện ích" to "tools", "Hệ thống" to "gear")
    private val systemPrefixes = listOf("com.android.", "com.google.android.", "com.miui.", "com.xiaomi.", "com.samsung.", "com.sec.", "com.oplus.", "com.coloros.")
    fun of(c: Context, pkg: String): String {
        val info = runCatching { c.packageManager.getApplicationInfo(pkg, 0) }.getOrNull() ?: return "tools"
        val system = (info.flags and ApplicationInfo.FLAG_SYSTEM) != 0
        return when (info.category) {
            ApplicationInfo.CATEGORY_PRODUCTIVITY, ApplicationInfo.CATEGORY_SOCIAL -> "work"
            ApplicationInfo.CATEGORY_GAME, ApplicationInfo.CATEGORY_AUDIO, ApplicationInfo.CATEGORY_VIDEO, ApplicationInfo.CATEGORY_IMAGE, ApplicationInfo.CATEGORY_NEWS -> "play"
            ApplicationInfo.CATEGORY_MAPS, ApplicationInfo.CATEGORY_ACCESSIBILITY -> "tools"
            else -> if (system || systemPrefixes.any { pkg.startsWith(it) }) "gear" else "tools"
        }
    }
}
