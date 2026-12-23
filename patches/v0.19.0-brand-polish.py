"""v0.19: bám sát mẫu hình 1 của Đức: icon nét mảnh thật trong nút/chip/ô, chữ đậm vừa, bóng nhẹ, ảnh minh họa tràn viền, công tắc tự mở nằm cuối màn hình.
Chạy sau v0.18.0-brand-light.py."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);src=root/"app/src/main/java/com/droiddesk/workspace"
def once(s,old,new):
    if s.count(old)!=1:raise SystemExit(f"Expected one anchor: {old[:90]}")
    return s.replace(old,new,1)
b=root/"app/build.gradle.kts";b.write_text(once(b.read_text(encoding="utf-8"),'versionCode = 18\n        versionName = "0.18.0"','versionCode = 19\n        versionName = "0.19.0"'),encoding="utf-8")

(src/"MxLight.kt").write_text('''package com.droiddesk.workspace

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
    val B1 = 0xFF3D8BFF.toInt()
    val B2 = 0xFF1554E6.toInt()
    val TINT = 0xFFEEF4FF.toInt()
    val FOLDER = 0xFFDCE8FF.toInt()
    val OK = 0xFF22A447.toInt()
    val OK_TEXT = 0xFF1F7A3A.toInt()
    val CARD = 0xF0FFFFFF.toInt()
    val LINE = 0x140E1A33
    val MEDIUM: Typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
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
''',encoding="utf-8")

NEW='''    private var selectedId=Display.INVALID_DISPLAY
    private fun showText(title:String,message:String)=android.app.AlertDialog.Builder(this).setTitle(title).setMessage(message).setPositiveButton("Đóng",null).show()
    private fun openSettingsScreen(action:String,fail:String){runCatching{startActivity(Intent(action))}.onFailure{toast(fail)}}
    private fun showDisplayInfo(title:String,target:Screen?){
        if(target==null){showText(title,"Chưa có màn hình ngoài để đọc thông số.");return}
        android.app.AlertDialog.Builder(this).setTitle(title).setMessage(engine.screenDetails(target.id)+"\\nAndroid không cho ứng dụng tự đổi độ phân giải hoặc tốc độ quét. Hãy đổi trong cài đặt hiển thị nếu màn hình hỗ trợ.")
            .setPositiveButton("Cài đặt hiển thị"){_,_->openSettingsScreen(Settings.ACTION_DISPLAY_SETTINGS,"Không mở được cài đặt")}.setNegativeButton("Đóng",null).show()
    }
    private fun showLayoutPicker(){
        val values=WindowPreset.values();val ws=getSharedPreferences("workspace",MODE_PRIVATE)
        android.app.AlertDialog.Builder(this).setTitle("Bố cục cửa sổ ứng dụng")
            .setSingleChoiceItems(values.map{it.label}.toTypedArray(),ws.getInt("preset",0).coerceIn(0,values.lastIndex)){d,i->ws.edit().putInt("preset",i).apply();d.dismiss();toast(if(engine.supportsFreeform)"Đã lưu: ${values[i].label}" else "Đã lưu. Máy chưa khai báo cửa sổ tự do, nên có thể chưa áp dụng.")}
            .setNegativeButton("Đóng",null).show()
    }
    private fun showQuickGuide()=showText("Kết nối nhanh","1. Cắm cáp USB-C hỗ trợ xuất hình hoặc hub HDMI vào điện thoại, rồi nối với màn hình.\\n2. Nếu máy có Chế độ desktop trong Tùy chọn nhà phát triển, hãy bật.\\n3. Hoặc mở DroidDesk trên máy tính (Windows, macOS) và cắm cáp USB để Desktop tự mở.\\n4. Chiếu không dây: mở Truyền màn hình (Wi-Fi / Miracast) nếu máy hỗ trợ.\\n\\nKhông cần root. Không tự cấp quyền USB.")
    private fun showSettings(){
        val items=arrayOf("Tùy chọn nhà phát triển","Cài đặt hiển thị Android","Bố cục cửa sổ ứng dụng","Kết nối nhanh","Về DroidDesk")
        android.app.AlertDialog.Builder(this).setTitle("Cài đặt").setItems(items){_,i->when(i){
            0->openSettingsScreen(Settings.ACTION_APPLICATION_DEVELOPMENT_SETTINGS,"Hãy mở Tùy chọn nhà phát triển trong Cài đặt.")
            1->openSettingsScreen(Settings.ACTION_DISPLAY_SETTINGS,"Không mở được cài đặt")
            2->showLayoutPicker()
            3->showQuickGuide()
            else->showText("DroidDesk","Phiên bản 0.19.0\\nKhông root · Không mạng · Không tự cấp quyền USB.")
        }}.setNegativeButton("Đóng",null).show()
    }
    private fun cast()=openSettingsScreen(Settings.ACTION_CAST_SETTINGS,"Máy không có tính năng truyền màn hình")
    private fun files()=openSettingsScreen(android.app.DownloadManager.ACTION_VIEW_DOWNLOADS,"Không mở được trình quản lý tệp")
    private fun render(){
        lastSnapshot=engine.report();body.removeAllViews()
        body.gravity=android.view.Gravity.TOP;body.clipToPadding=false;body.setPadding(dp(20),dp(6),dp(20),dp(14))
        window.statusBarColor=0;window.navigationBarColor=0
        @Suppress("DEPRECATION") window.decorView.systemUiVisibility=View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        (body.parent as? View)?.background=CoverDrawable(android.graphics.BitmapFactory.decodeResource(resources,R.drawable.bg_main))
        fun add(view:View,top:Int=0,h:Int=-2,side:Int=0){body.addView(view,LinearLayout.LayoutParams(-1,h).apply{topMargin=dp(top);leftMargin=-dp(side);rightMargin=-dp(side)})}
        val white=0xFFFFFFFF.toInt()
        val screens=engine.screens();val usb=engine.usbDevices()
        val usable=screens.filter{!it.privateDisplay && it.state==Display.STATE_ON}
        val target=usable.firstOrNull{it.id==selectedId} ?: usable.firstOrNull()
        val multi=usable.size>1
        fun open(){if(target!=null)launch(target.id) else launch(Display.DEFAULT_DISPLAY)}
        // Đầu trang: logo và nút cài đặt.
        val top=Ui.row(this)
        top.addView(android.widget.ImageView(this).apply{setImageResource(R.drawable.logo);adjustViewBounds=true;scaleType=android.widget.ImageView.ScaleType.FIT_START;contentDescription="DroidDesk"},LinearLayout.LayoutParams(0,dp(58),1f))
        top.addView(android.widget.FrameLayout(this).apply{contentDescription="Cài đặt";isClickable=true;isFocusable=true;setOnClickListener{showSettings()}
            addView(iconView(this@MainActivity,"gear",L.ICON,24),android.widget.FrameLayout.LayoutParams(dp(24),dp(24),android.view.Gravity.CENTER))},LinearLayout.LayoutParams(dp(48),dp(48)))
        add(top,4)
        // Trạng thái: dấu tích xanh, tiêu đề, dòng thông số có icon màn hình.
        fun statusBlock():LinearLayout=Ui.column(this).apply{
            val line=Ui.row(this@MainActivity)
            line.addView(android.widget.FrameLayout(this@MainActivity).apply{background=Ui.shape(this@MainActivity,L.OK,999);addView(iconView(this@MainActivity,"check",white,20),android.widget.FrameLayout.LayoutParams(dp(20),dp(20),android.view.Gravity.CENTER))},LinearLayout.LayoutParams(dp(28),dp(28)))
            line.addView(Ui.label(this@MainActivity,"Sẵn sàng",23f,L.OK_TEXT,true).apply{setPadding(dp(10),0,0,0)})
            addView(line)
            val spec=Ui.row(this@MainActivity).apply{setPadding(0,dp(6),0,0)}
            spec.addView(iconView(this@MainActivity,"desktop",L.ICON,16))
            spec.addView(Ui.label(this@MainActivity,"${target!!.name} · ${target.width} × ${target.height} · ${target.hz.toInt()} Hz",13.5f,L.MUTE).apply{setPadding(dp(8),0,0,0)})
            addView(spec)
        }
        if(target!=null && !multi){
            add(android.widget.ImageView(this).apply{setImageResource(R.drawable.hero);scaleType=android.widget.ImageView.ScaleType.FIT_CENTER;importantForAccessibility=View.IMPORTANT_FOR_ACCESSIBILITY_NO},6,dp(206),20)
            add(statusBlock().apply{background=lightCard(this@MainActivity,22);elevation=dp(1).toFloat();setPadding(dp(18),dp(14),dp(18),dp(14))},6)
            add(bluePill(this,"Mở Desktop","desktop",false){open()},16)
            val row=Ui.row(this)
            listOf(Triple("Desktop","apps",{open()}),Triple("Truyền màn hình","mirror",{cast()}),Triple("Tệp tin","files",{files()}),Triple("Cài đặt","gear",{showSettings()})).forEachIndexed{i,t->
                row.addView(tileView(this,t.first,t.second,i==0,t.third),LinearLayout.LayoutParams(0,-2,1f).apply{leftMargin=dp(if(i==0)0 else 5);rightMargin=dp(if(i==3)0 else 5)})}
            add(row,16)
        } else if(target!=null){
            add(statusBlock().apply{setPadding(dp(4),0,0,0)},34)
            val chips=Ui.row(this)
            usable.forEachIndexed{i,s->
                val sel=s.id==target.id;val fg=if(sel)white else L.INK
                val chip=Ui.row(this).apply{gravity=android.view.Gravity.CENTER;isClickable=true;isFocusable=true;contentDescription=s.name
                    background=if(sel)android.graphics.drawable.GradientDrawable(android.graphics.drawable.GradientDrawable.Orientation.LEFT_RIGHT,intArrayOf(L.B1,L.B2)).apply{cornerRadius=dp(26).toFloat()} else lightCard(this@MainActivity,26)
                    elevation=dp(1).toFloat();setOnClickListener{selectedId=s.id;render()}
                    addView(iconView(this@MainActivity,"desktop",fg,20,if(sel)L.B2 else white))
                    addView(Ui.label(this@MainActivity,"${s.name.take(12)} · ${s.id}",14f,fg).apply{typeface=L.MEDIUM;setPadding(dp(8),0,0,0)})}
                chips.addView(chip,LinearLayout.LayoutParams(0,dp(50),1f).apply{leftMargin=dp(if(i==0)0 else 5);rightMargin=dp(if(i==usable.lastIndex)0 else 5)})
            }
            add(chips,22)
            add(bluePill(this,"Mở Desktop","desktop",false){open()},14)
            val tiles=listOf(Triple("Bố cục màn hình","layout",{showLayoutPicker()}),Triple("Độ phân giải","res",{showDisplayInfo("Độ phân giải",target)}),Triple("Tốc độ quét","rate",{showDisplayInfo("Tốc độ quét",target)}),
                Triple("Truyền màn hình","cast",{cast()}),Triple("Tệp tin","files",{files()}),Triple("Cài đặt nâng cao","sliders",{showSettings()}))
            tiles.chunked(3).forEachIndexed{r,items->
                val row=Ui.row(this)
                items.forEachIndexed{i,t->row.addView(tileView(this,t.first,t.second,false,t.third),LinearLayout.LayoutParams(0,-2,1f).apply{leftMargin=dp(if(i==0)0 else 5);rightMargin=dp(if(i==2)0 else 5)})}
                add(row,if(r==0)16 else 10)
            }
        } else {
            add(android.widget.ImageView(this).apply{setImageResource(R.drawable.hero);scaleType=android.widget.ImageView.ScaleType.FIT_CENTER;importantForAccessibility=View.IMPORTANT_FOR_ACCESSIBILITY_NO
                alpha=0.5f;colorFilter=android.graphics.ColorMatrixColorFilter(android.graphics.ColorMatrix().apply{setSaturation(0.1f)})},6,dp(206),20)
            val title=if(screens.isNotEmpty())"Màn hình chưa dùng được" else "Chưa có màn hình ngoài"
            val sub=if(screens.isNotEmpty())"Màn hình đang tắt hoặc là màn hình riêng tư."
                else if(usb.isNotEmpty())"Đã thấy USB nhưng chưa có màn hình. Kiểm tra cáp, hub và nguồn."
                else "Cắm cáp USB-C hoặc HDMI vào màn hình, hoặc thử chiếu không dây (Wi-Fi / Miracast)."
            add(Ui.label(this,title,24f,L.INK,true).apply{gravity=android.view.Gravity.CENTER},8)
            add(Ui.label(this,sub,14f,L.MUTE).apply{gravity=android.view.Gravity.CENTER;setPadding(dp(12),0,dp(12),0);setLineSpacing(0f,1.15f)},8)
            if(screens.isEmpty())add(bluePill(this,"Thử trên điện thoại","cast",true){open()},20)
            val guide=Ui.row(this).apply{background=lightCard(this@MainActivity,18);setPadding(dp(16),dp(14),dp(14),dp(14));isClickable=true;isFocusable=true;setOnClickListener{showQuickGuide()}
                addView(iconView(this@MainActivity,"book",L.ICON,20))
                addView(Ui.label(this@MainActivity,"Hướng dẫn kết nối nhanh",14.5f,L.INK).apply{typeface=L.MEDIUM;setPadding(dp(10),0,0,0)},LinearLayout.LayoutParams(0,-2,1f))
                addView(iconView(this@MainActivity,"chevron",L.MUTE,18))}
            add(guide,12)
        }
        // Đẩy công tắc tự mở xuống cuối màn hình.
        body.addView(View(this),LinearLayout.LayoutParams(-1,0,1f))
        val auto=Ui.row(this).apply{background=lightCard(this@MainActivity,20);elevation=dp(1).toFloat();setPadding(dp(18),dp(12),dp(14),dp(12))}
        val texts=Ui.column(this)
        texts.addView(Ui.label(this,"Tự mở khi cắm màn hình",15f,L.INK).apply{typeface=L.MEDIUM})
        texts.addView(Ui.label(this,"Tự động khởi chạy DroidDesk",12.5f,L.MUTE).apply{setPadding(0,dp(2),0,0)})
        auto.addView(texts,LinearLayout.LayoutParams(0,-2,1f))
        val states=arrayOf(intArrayOf(android.R.attr.state_checked),intArrayOf())
        auto.addView(android.widget.Switch(this).apply{
            isChecked=prefs.getBoolean("auto_launch",false);contentDescription="Tự mở khi cắm màn hình"
            trackTintList=android.content.res.ColorStateList(states,intArrayOf(L.B2,0xFFC3CCDD.toInt()));thumbTintList=android.content.res.ColorStateList(states,intArrayOf(white,white))
            setOnCheckedChangeListener{_,checked->prefs.edit().putBoolean("auto_launch",checked).apply();if(checked)maybeAutoLaunch()}
        })
        add(auto,18)
    }
}
'''
mp=src/"MainActivity.kt";s=mp.read_text(encoding="utf-8")
i=s.index("    private var selectedId=Display.INVALID_DISPLAY");mp.write_text(s[:i]+NEW,encoding="utf-8")
print("v0.19: bám sát mẫu đã áp dụng")
