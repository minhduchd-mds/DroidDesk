package com.droiddesk.workspace

import android.content.Context
import android.graphics.*
import android.graphics.drawable.Drawable
import android.view.Gravity
import android.view.View
import android.widget.ImageView
import android.widget.LinearLayout

/** Original vector assets, no Apple artwork or downloaded dependencies. */
internal class AuroraWallpaper(private val theme:Int=0) : Drawable() {
    private val p = Paint(3)
    override fun draw(c: Canvas) {
        c.save(); c.translate(bounds.left.toFloat(),bounds.top.toFloat()); c.scale(bounds.width()/1000f,bounds.height()/650f)
        val palettes = arrayOf(
            intArrayOf(0xff101e36.toInt(),0xff395a88.toInt(),0xff9b7cb7.toInt()),
            intArrayOf(0xff102b37.toInt(),0xff357e83.toInt(),0xffb7dfce.toInt()),
            intArrayOf(0xff201a38.toInt(),0xff674d88.toInt(),0xffd2a6b8.toInt()))
        val palette=palettes[theme.coerceIn(0,2)]
        p.shader=LinearGradient(0f,0f,1000f,650f,palette,null,Shader.TileMode.CLAMP); c.drawRect(0f,0f,1000f,650f,p)
        p.shader=RadialGradient(730f,160f,450f,intArrayOf(0x75ffffff,0x00ffffff),null,Shader.TileMode.CLAMP);c.drawRect(0f,0f,1000f,650f,p)
        fun ribbon(colors:IntArray, y:Float, bend:Float) {
            val path=Path().apply { moveTo(-120f,y+180); cubicTo(170f,y-290,410f,y+bend,650f,y-70); cubicTo(840f,y-200,990f,y-210,1120f,y-90); lineTo(1120f,760f); lineTo(-120f,760f); close() }
            p.shader=LinearGradient(0f,y-130,950f,y+300,colors,null,Shader.TileMode.CLAMP); c.drawPath(path,p)
        }
        ribbon(intArrayOf(palette[1],palette[0],palette[2]),305f,110f)
        ribbon(intArrayOf(palette[0],palette[1],palette[2]),455f,-120f)
        ribbon(intArrayOf(palette[0],palette[1],palette[0]),590f,35f)
        p.shader=null; c.restore()
    }
    override fun setAlpha(alpha:Int) { p.alpha=alpha }
    override fun setColorFilter(filter:ColorFilter?) { p.colorFilter=filter }
    @Deprecated("Deprecated in Android") override fun getOpacity()=PixelFormat.TRANSLUCENT
}
internal class DeskIcon(private val kind:String): Drawable() {
    private val p=Paint(3)
    override fun draw(c:Canvas) {
        c.save(); c.translate(bounds.left.toFloat(),bounds.top.toFloat()); c.scale(bounds.width()/64f,bounds.height()/64f)
        val colors=when(kind){"files"->intArrayOf(0xff70d4ff.toInt(),0xff137be0.toInt());"notes"->intArrayOf(0xffffd96b.toInt(),0xffe5aa26.toInt());"apps"->intArrayOf(0xffa5b5ff.toInt(),0xff6555da.toInt());"display"->intArrayOf(0xffb4c7d8.toInt(),0xff55677e.toInt());"windows"->intArrayOf(0xff93e1db.toInt(),0xff267f9d.toInt());"settings"->intArrayOf(0xffc4d0e2.toInt(),0xff65758e.toInt());else->intArrayOf(0xfff79c9b.toInt(),0xffc74e67.toInt())}
        p.shader=LinearGradient(0f,0f,0f,64f,colors,null,Shader.TileMode.CLAMP); c.drawRoundRect(3f,3f,61f,61f,15f,15f,p); p.shader=null;
        p.color=0x45ffffff; p.style=Paint.Style.STROKE;p.strokeWidth=1.2f;c.drawRoundRect(3.8f,3.8f,60.2f,60.2f,14f,14f,p);p.style=Paint.Style.FILL; p.color=Color.WHITE; p.style=Paint.Style.FILL
        when(kind){
            "files"->{val path=Path().apply{moveTo(13f,20f);lineTo(27f,20f);lineTo(32f,25f);lineTo(51f,25f);lineTo(51f,44f);lineTo(13f,44f);close()};c.drawPath(path,p);p.color=0xffbbecff.toInt();c.drawRoundRect(13f,28f,51f,47f,4f,4f,p)}
            "notes"->{c.drawRoundRect(15f,13f,49f,51f,5f,5f,p);p.color=0xffd4b66b.toInt();p.strokeWidth=2f;for(y in listOf(25f,32f,39f,46f))c.drawLine(21f,y,43f,y,p)}
            "apps"->{for(i in 0..8){val x=15f+i%3*13;val y=15f+i/3*13;c.drawRoundRect(x,y,x+9,y+9,2f,2f,p)}}
            "display"->{p.style=Paint.Style.STROKE;p.strokeWidth=3f;c.drawRoundRect(12f,15f,52f,43f,4f,4f,p);c.drawLine(32f,43f,32f,50f,p);c.drawLine(23f,50f,41f,50f,p)}
            "windows"->{p.style=Paint.Style.STROKE;p.strokeWidth=3f;c.drawRoundRect(12f,15f,43f,40f,4f,4f,p);c.drawRoundRect(23f,25f,52f,49f,4f,4f,p)}
            "settings"->{p.style=Paint.Style.STROKE;p.strokeWidth=3f;c.drawCircle(32f,32f,13f,p);c.drawCircle(32f,32f,5f,p);p.strokeWidth=5f;for(i in 0..7){c.save();c.rotate(i*45f,32f,32f);c.drawLine(32f,15f,32f,20f,p);c.restore()}}
            else->{p.style=Paint.Style.STROKE;p.strokeWidth=4f;p.strokeCap=Paint.Cap.ROUND;c.drawArc(17f,17f,47f,47f,-45f,270f,false,p);c.drawLine(32f,13f,32f,31f,p)}
        };p.style=Paint.Style.FILL;c.restore()
    }
    override fun setAlpha(alpha:Int){p.alpha=alpha}
    override fun setColorFilter(filter:ColorFilter?){p.colorFilter=filter}
    @Deprecated("Deprecated in Android") override fun getOpacity()=PixelFormat.TRANSLUCENT
}
internal fun iconTile(c:Context,title:String,icon:Drawable, size:Int=46, showLabel:Boolean=true, action:()->Unit):LinearLayout = Ui.column(c).apply {
    gravity=Gravity.CENTER; isClickable=true; isFocusable=true; contentDescription=title; foreground=android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x30ffffff),null,Ui.shape(c,Color.WHITE,12)); tooltipText=title
    setPadding(Ui.dp(c,5),Ui.dp(c,3),Ui.dp(c,5),Ui.dp(c,3)); setOnClickListener { action() }
    addView(ImageView(c).apply{setImageDrawable(icon);scaleType=ImageView.ScaleType.FIT_CENTER;importantForAccessibility=View.IMPORTANT_FOR_ACCESSIBILITY_NO},LinearLayout.LayoutParams(Ui.dp(c,size),Ui.dp(c,size)))
    if(showLabel) addView(Ui.label(c,title,11f,Color.WHITE).apply{gravity=Gravity.CENTER;maxLines=2;setShadowLayer(2f,0f,1f,Color.BLACK)},LinearLayout.LayoutParams(-1,-2))
}
