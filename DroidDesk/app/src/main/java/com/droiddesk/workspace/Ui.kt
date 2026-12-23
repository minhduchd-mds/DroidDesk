package com.droiddesk.workspace

import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.view.View
import android.view.WindowInsets
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

internal object Ui {
    val bg = MxTokens.BG
    val panel = MxTokens.SURFACE
    val text = MxTokens.TEXT
    val muted = MxTokens.MUTED
    val accent = MxTokens.ACCENT
    fun dp(c: Context, n: Int) = (n * c.resources.displayMetrics.density + .5f).toInt()
    fun shape(c: Context, color: Int, radius: Int = 12): GradientDrawable = GradientDrawable().apply { setColor(color); cornerRadius = dp(c,radius).toFloat() }
    fun glass(c: Context, color: Int = 0xdc0f2d32.toInt(), radius: Int = MxTokens.R_LG): GradientDrawable = shape(c,color,radius).apply { setStroke(dp(c,1),0x40ffffff) }
    fun label(c: Context, value: String, size: Float = 14f, color: Int = text, bold: Boolean = false) = TextView(c).apply {
        this.text = value; textSize = size; setTextColor(color); if (bold) setTypeface(null, Typeface.BOLD)
    }
    fun button(c: Context, value: String, action: () -> Unit) = Button(c).apply { text = value; isAllCaps = false; setTextColor(textColor()); setOnClickListener { action() }; backgroundTintList=null; background = android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x25ffffff),glass(c,panel,MxTokens.R_SM),null); setPadding(dp(c,12),dp(c,8),dp(c,12),dp(c,8)); minHeight = dp(c,48) }
    fun primaryButton(c: Context, value: String, action: () -> Unit) = Button(c).apply {
        text=value; isAllCaps=false; setTextColor(MxTokens.ON_BRAND); setTypeface(null,Typeface.BOLD)
        backgroundTintList=null
        background=android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x30000000),shape(c,MxTokens.BRAND,MxTokens.R_MD),null)
        minHeight=dp(c,52);setPadding(dp(c,14),dp(c,10),dp(c,14),dp(c,10));setOnClickListener { action() }
    }
    fun pill(c: Context, value: String, selected: Boolean, action: () -> Unit) = TextView(c).apply {
        text = value; textSize = 13f; gravity = android.view.Gravity.CENTER
        setTextColor(if (selected) MxTokens.ON_BRAND else MxTokens.TEXT)
        background = shape(c, if (selected) MxTokens.BRAND else MxTokens.SURFACE2, 999)
        minHeight = dp(c,40); setPadding(dp(c,16),dp(c,8),dp(c,16),dp(c,8)); isClickable = true; isFocusable = true
        setOnClickListener { action() }
    }
    fun link(c: Context, value: String, action: () -> Unit) = TextView(c).apply {
        text = value; textSize = 14f; gravity = android.view.Gravity.CENTER; setTextColor(MxTokens.ACCENT)
        minHeight = dp(c,48); isClickable = true; isFocusable = true
        background = android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x25ffffff), shape(c,0x00000000,MxTokens.R_MD), null)
        setOnClickListener { action() }
    }
    fun listRow(c: Context, title: String, sub: String = "", action: () -> Unit): LinearLayout = row(c).apply {
        minimumHeight = dp(c,56); setPadding(dp(c,14),dp(c,8),dp(c,10),dp(c,8)); isClickable = true; isFocusable = true; contentDescription = title
        background = android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x25ffffff), shape(c,0x00000000,MxTokens.R_MD), null)
        val t = column(c); t.addView(label(c,title,15f))
        if (sub.isNotEmpty()) t.addView(label(c,sub,12f,muted).apply { setPadding(0,dp(c,2),0,0) })
        addView(t, LinearLayout.LayoutParams(0,-2,1f)); addView(label(c,"›",22f,muted))
        setOnClickListener { action() }
    }
    private fun textColor() = text
    fun column(c: Context) = LinearLayout(c).apply { orientation = LinearLayout.VERTICAL }
    fun row(c: Context) = LinearLayout(c).apply { orientation = LinearLayout.HORIZONTAL; gravity = android.view.Gravity.CENTER_VERTICAL }
    /** Hình nền phủ cả vùng tai thỏ khi xoay ngang; nội dung vẫn né nhờ [safeInsets]. */
    fun underCutout(a: android.app.Activity) { a.window.attributes = a.window.attributes.apply { layoutInDisplayCutoutMode = android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES } }
    fun safeInsets(view: View, extra: Int = 0) {
        view.setOnApplyWindowInsetsListener { v, insets ->
            @Suppress("DEPRECATION")
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                val bars = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                v.setPadding(bars.left+extra,bars.top+extra,bars.right+extra,bars.bottom+extra)
            } else {
                v.setPadding(insets.systemWindowInsetLeft+extra,insets.systemWindowInsetTop+extra,insets.systemWindowInsetRight+extra,insets.systemWindowInsetBottom+extra)
            }
            insets
        }
        view.requestApplyInsets()
    }
}
