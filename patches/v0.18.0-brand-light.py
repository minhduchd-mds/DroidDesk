"""v0.18: giao diện sáng theo mẫu của Đức (logo, ảnh minh họa, nền, thẻ trắng, nút xanh dương).
Chạy sau v0.17.0:  python3 -I v0.18.0-brand-light.py <thư mục dự án> <thư mục assets-v018>"""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]);assets=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parent.parent/"design/mxui/assets-v018"
src=root/"app/src/main/java/com/droiddesk/workspace"
def once(s,old,new):
    if s.count(old)!=1:raise SystemExit(f"Expected one anchor: {old[:90]}")
    return s.replace(old,new,1)
b=root/"app/build.gradle.kts";b.write_text(once(b.read_text(encoding="utf-8"),'versionCode = 17\n        versionName = "0.17.0"','versionCode = 18\n        versionName = "0.18.0"'),encoding="utf-8")
d=root/"app/src/main/res/drawable-nodpi";d.mkdir(parents=True,exist_ok=True)
for n in ("logo.png","hero.png","bg_main.jpg"):shutil.copy(assets/n,d/n)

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

/** Màu và thành phần của giao diện sáng. Ảnh minh họa, logo, nền do chủ dự án cung cấp. */
internal object L {
    val INK = 0xFF0E1A33.toInt()
    val MUTE = 0xFF5B6B85.toInt()
    val B1 = 0xFF3D8BFF.toInt()
    val B2 = 0xFF0B5BE0.toInt()
    val OK = 0xFF16A34A.toInt()
    val CARD = 0xF2FFFFFF.toInt()
    val LINE = 0x1F0E1A33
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

/** Biểu tượng nét mảnh vẽ bằng Canvas, không dùng tài nguyên bên ngoài. */
internal class GlyphIcon(private val kind: String, private val color: Int) : Drawable() {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.STROKE; strokeCap = Paint.Cap.ROUND; strokeJoin = Paint.Join.ROUND }
    override fun draw(c: Canvas) {
        c.save(); c.translate(bounds.left.toFloat(), bounds.top.toFloat()); c.scale(bounds.width() / 48f, bounds.height() / 48f)
        p.color = color; p.strokeWidth = 3f
        when (kind) {
            "desktop" -> { c.drawRoundRect(RectF(6f, 9f, 42f, 32f), 4f, 4f, p); c.drawLine(24f, 32f, 24f, 39f, p); c.drawLine(16f, 39f, 32f, 39f, p) }
            "cast" -> {
                c.drawRoundRect(RectF(6f, 10f, 42f, 38f), 4f, 4f, p)
                for (r in listOf(7f, 14f)) c.drawArc(RectF(8f - r, 36f - r, 8f + r, 36f + r), -90f, 90f, false, p)
                p.style = Paint.Style.FILL; c.drawCircle(10f, 34f, 1.8f, p); p.style = Paint.Style.STROKE
            }
            "files" -> { val path = Path().apply { moveTo(7f, 14f); lineTo(19f, 14f); lineTo(23f, 18f); lineTo(41f, 18f); lineTo(41f, 37f); lineTo(7f, 37f); close() }; c.drawPath(path, p) }
            "gear" -> {
                val path = Path(); val steps = 8
                for (i in 0 until steps) {
                    val a = i * 2 * Math.PI / steps
                    var first = true
                    for ((da, r) in listOf(-0.26 to 12.5, -0.15 to 17.0, 0.15 to 17.0, 0.26 to 12.5)) {
                        val x = (24 + r * Math.cos(a + da)).toFloat(); val y = (24 + r * Math.sin(a + da)).toFloat()
                        if (i == 0 && first) path.moveTo(x, y) else path.lineTo(x, y); first = false
                    }
                }
                path.close(); c.drawPath(path, p); c.drawCircle(24f, 24f, 5.5f, p)
            }
            "layout" -> { c.drawRoundRect(RectF(6f, 10f, 22f, 38f), 3f, 3f, p); c.drawRoundRect(RectF(26f, 10f, 42f, 38f), 3f, 3f, p) }
            "res" -> { c.drawRoundRect(RectF(6f, 9f, 42f, 32f), 4f, 4f, p); c.drawLine(24f, 32f, 24f, 39f, p); c.drawLine(16f, 39f, 32f, 39f, p); c.drawLine(12f, 15f, 17f, 15f, p); c.drawLine(12f, 15f, 12f, 20f, p); c.drawLine(36f, 26f, 31f, 26f, p); c.drawLine(36f, 26f, 36f, 21f, p) }
            "rate" -> { val path = Path().apply { moveTo(5f, 26f); lineTo(14f, 26f); lineTo(19f, 12f); lineTo(27f, 38f); lineTo(32f, 26f); lineTo(43f, 26f) }; c.drawPath(path, p) }
        }
        c.restore()
    }
    override fun setAlpha(a: Int) { p.alpha = a }
    override fun setColorFilter(f: ColorFilter?) { p.colorFilter = f }
    @Deprecated("Deprecated in Android") override fun getOpacity() = PixelFormat.TRANSLUCENT
}

internal fun lightCard(c: Context, radius: Int = 24): GradientDrawable = GradientDrawable().apply {
    setColor(L.CARD); cornerRadius = Ui.dp(c, radius).toFloat(); setStroke(Ui.dp(c, 1), L.LINE)
}

internal fun bluePill(c: Context, label: String, outline: Boolean, action: () -> Unit): FrameLayout = FrameLayout(c).apply {
    val r = Ui.dp(c, 30).toFloat()
    val face = if (outline) GradientDrawable().apply { setColor(L.CARD); setStroke(Ui.dp(c, 2), L.B2); cornerRadius = r }
               else GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT, intArrayOf(L.B1, L.B2)).apply { cornerRadius = r }
    background = RippleDrawable(ColorStateList.valueOf(0x30FFFFFF), face, null)
    elevation = if (outline) 0f else Ui.dp(c, 2).toFloat()
    minimumHeight = Ui.dp(c, 60); isClickable = true; isFocusable = true; contentDescription = label
    val fg = if (outline) L.B2 else Color.WHITE
    addView(TextView(c).apply { text = label; textSize = 17f; setTextColor(fg); setTypeface(null, Typeface.BOLD); gravity = Gravity.CENTER }, FrameLayout.LayoutParams(-1, Ui.dp(c, 60), Gravity.CENTER))
    addView(TextView(c).apply { text = "\\u203A"; textSize = 26f; setTextColor(fg) }, FrameLayout.LayoutParams(-2, -2, Gravity.END or Gravity.CENTER_VERTICAL).apply { rightMargin = Ui.dp(c, 22) })
    setOnClickListener { action() }
}

internal fun tileView(c: Context, label: String, icon: String, selected: Boolean, action: () -> Unit): LinearLayout = Ui.column(c).apply {
    gravity = Gravity.CENTER; isClickable = true; isFocusable = true; contentDescription = label; minimumHeight = Ui.dp(c, 88)
    background = if (selected) GradientDrawable(GradientDrawable.Orientation.TL_BR, intArrayOf(L.B1, L.B2)).apply { cornerRadius = Ui.dp(c, 20).toFloat() } else lightCard(c, 20)
    elevation = Ui.dp(c, 1).toFloat(); setPadding(Ui.dp(c, 6), Ui.dp(c, 12), Ui.dp(c, 6), Ui.dp(c, 10))
    val fg = if (selected) Color.WHITE else L.B2
    addView(ImageView(c).apply { setImageDrawable(GlyphIcon(icon, fg)); importantForAccessibility = android.view.View.IMPORTANT_FOR_ACCESSIBILITY_NO }, LinearLayout.LayoutParams(Ui.dp(c, 28), Ui.dp(c, 28)))
    addView(Ui.label(c, label, 12f, if (selected) Color.WHITE else L.INK).apply { gravity = Gravity.CENTER; maxLines = 2; setPadding(0, Ui.dp(c, 6), 0, 0) }, LinearLayout.LayoutParams(-1, -2))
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
    private fun showQuickGuide()=showText("Kết nối nhanh","1. Cắm cáp USB-C hỗ trợ xuất hình hoặc hub HDMI vào điện thoại, rồi nối với màn hình.\\n2. Nếu máy có Chế độ desktop trong Tùy chọn nhà phát triển, hãy bật.\\n3. Hoặc mở DroidDesk trên máy tính (Windows, macOS) và cắm cáp USB để Desktop tự mở.\\n\\nKhông cần root. Không tự cấp quyền USB.")
    private fun showSettings(){
        val items=arrayOf("Tùy chọn nhà phát triển","Cài đặt hiển thị Android","Bố cục cửa sổ ứng dụng","Kết nối nhanh","Về DroidDesk")
        android.app.AlertDialog.Builder(this).setTitle("Cài đặt").setItems(items){_,i->when(i){
            0->openSettingsScreen(Settings.ACTION_APPLICATION_DEVELOPMENT_SETTINGS,"Hãy mở Tùy chọn nhà phát triển trong Cài đặt.")
            1->openSettingsScreen(Settings.ACTION_DISPLAY_SETTINGS,"Không mở được cài đặt")
            2->showLayoutPicker()
            3->showQuickGuide()
            else->showText("DroidDesk","Phiên bản 0.18.0\\nKhông root · Không mạng · Không tự cấp quyền USB.")
        }}.setNegativeButton("Đóng",null).show()
    }
    private fun render(){
        lastSnapshot=engine.report();body.removeAllViews()
        body.gravity=android.view.Gravity.TOP
        window.statusBarColor=0;window.navigationBarColor=0
        @Suppress("DEPRECATION") window.decorView.systemUiVisibility=View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        (body.parent as? View)?.background=CoverDrawable(android.graphics.BitmapFactory.decodeResource(resources,R.drawable.bg_main))
        fun add(view:View,top:Int=0,w:Int=-1,h:Int=-2,gravity:Int=android.view.Gravity.NO_GRAVITY){body.addView(view,LinearLayout.LayoutParams(w,h).apply{topMargin=dp(top);this.gravity=gravity})}
        val screens=engine.screens();val usb=engine.usbDevices()
        val usable=screens.filter{!it.privateDisplay && it.state==Display.STATE_ON}
        val target=usable.firstOrNull{it.id==selectedId} ?: usable.firstOrNull()
        val multi=usable.size>1
        fun open(){if(target!=null)launch(target.id) else launch(Display.DEFAULT_DISPLAY)}
        // Đầu trang: logo và nút cài đặt.
        val top=Ui.row(this)
        top.addView(android.widget.ImageView(this).apply{setImageResource(R.drawable.logo);adjustViewBounds=true;contentDescription="DroidDesk"},LinearLayout.LayoutParams(0,dp(54),1f).apply{})
        (top.getChildAt(0) as android.widget.ImageView).scaleType=android.widget.ImageView.ScaleType.FIT_START
        top.addView(android.widget.ImageView(this).apply{setImageDrawable(GlyphIcon("gear",L.INK));setPadding(dp(12),dp(12),dp(12),dp(12));contentDescription="Cài đặt";isClickable=true;isFocusable=true;setOnClickListener{showSettings()}},LinearLayout.LayoutParams(dp(48),dp(48)))
        add(top,4)
        if(!multi){
            val hero=android.widget.ImageView(this).apply{setImageResource(R.drawable.hero);scaleType=android.widget.ImageView.ScaleType.FIT_CENTER;importantForAccessibility=View.IMPORTANT_FOR_ACCESSIBILITY_NO
                if(target==null){alpha=0.45f;colorFilter=android.graphics.ColorMatrixColorFilter(android.graphics.ColorMatrix().apply{setSaturation(0.15f)})}}
            add(hero,8,-1,dp(190))
        }
        if(target!=null){
            val card=Ui.column(this).apply{background=lightCard(this@MainActivity,24);elevation=dp(2).toFloat();setPadding(dp(18),dp(14),dp(18),dp(14))}
            val line=Ui.row(this)
            line.addView(Ui.label(this,"✓",16f,Color_WHITE,true).apply{gravity=android.view.Gravity.CENTER;background=Ui.shape(this@MainActivity,L.OK,999)},LinearLayout.LayoutParams(dp(30),dp(30)))
            line.addView(Ui.label(this,"Sẵn sàng",26f,L.OK,true).apply{setPadding(dp(12),0,0,0)})
            card.addView(line)
            card.addView(Ui.label(this,"${target.name} · ${target.width} × ${target.height} · ${target.hz.toInt()} Hz",14f,L.MUTE).apply{setPadding(0,dp(6),0,0)})
            add(card,if(multi)14 else 4)
        } else {
            val title=if(screens.isNotEmpty())"Màn hình chưa dùng được" else "Chưa có màn hình ngoài"
            val sub=if(screens.isNotEmpty())"Màn hình đang tắt hoặc là màn hình riêng tư."
                else if(usb.isNotEmpty())"Đã thấy USB nhưng chưa có màn hình. Kiểm tra cáp, hub và nguồn."
                else "Cắm cáp USB-C hoặc HDMI vào màn hình, hoặc thử chiếu không dây."
            add(Ui.label(this,title,26f,L.INK,true).apply{gravity=android.view.Gravity.CENTER},6)
            add(Ui.label(this,sub,14f,L.MUTE).apply{gravity=android.view.Gravity.CENTER;setPadding(dp(16),0,dp(16),0)},8)
        }
        if(multi){
            val chips=Ui.row(this)
            usable.forEach{s->
                val sel=s.id==target?.id
                val chip=Ui.label(this,"${s.name.take(12)} · ${s.id}",14f,if(sel)Color_WHITE else L.INK,true).apply{gravity=android.view.Gravity.CENTER;isClickable=true;isFocusable=true
                    background=if(sel)android.graphics.drawable.GradientDrawable(android.graphics.drawable.GradientDrawable.Orientation.LEFT_RIGHT,intArrayOf(L.B1,L.B2)).apply{cornerRadius=dp(28).toFloat()} else lightCard(this@MainActivity,28)
                    elevation=dp(1).toFloat();setOnClickListener{selectedId=s.id;render()}}
                chips.addView(chip,LinearLayout.LayoutParams(0,dp(56),1f).apply{leftMargin=dp(4);rightMargin=dp(4)})
            }
            add(chips,14)
        }
        if(target!=null)add(bluePill(this,"Mở Desktop",false){open()},16)
        else if(screens.isEmpty()){
            add(bluePill(this,"Thử trên điện thoại",true){open()},18)
            add(Ui.listRow(this,"Hướng dẫn kết nối nhanh"){showQuickGuide()}.apply{background=lightCard(this@MainActivity,20)},12)
        }
        if(target!=null){
            val tiles=if(multi)listOf(Triple("Bố cục màn hình","layout",{showLayoutPicker()}),Triple("Độ phân giải","res",{showDisplayInfo("Độ phân giải",target)}),Triple("Tốc độ quét","rate",{showDisplayInfo("Tốc độ quét",target)}),
                    Triple("Truyền màn hình","cast",{openSettingsScreen(Settings.ACTION_CAST_SETTINGS,"Máy không có tính năng truyền màn hình")}),Triple("Tệp tin","files",{openSettingsScreen(android.app.DownloadManager.ACTION_VIEW_DOWNLOADS,"Không mở được trình quản lý tệp")}),Triple("Cài đặt nâng cao","gear",{showSettings()}))
                else listOf(Triple("Desktop","desktop",{open()}),Triple("Truyền màn hình","cast",{openSettingsScreen(Settings.ACTION_CAST_SETTINGS,"Máy không có tính năng truyền màn hình")}),
                    Triple("Tệp tin","files",{openSettingsScreen(android.app.DownloadManager.ACTION_VIEW_DOWNLOADS,"Không mở được trình quản lý tệp")}),Triple("Cài đặt","gear",{showSettings()}))
            val per=if(multi)3 else 4
            tiles.chunked(per).forEachIndexed{r,rowItems->
                val row=Ui.row(this)
                rowItems.forEachIndexed{i,t->row.addView(tileView(this,t.first,t.second,!multi && i==0 && r==0,t.third),LinearLayout.LayoutParams(0,-2,1f).apply{leftMargin=dp(4);rightMargin=dp(4)})}
                add(row,if(r==0)16 else 8)
            }
        }
        // Công tắc tự mở.
        val auto=Ui.row(this).apply{background=lightCard(this@MainActivity,22);elevation=dp(1).toFloat();setPadding(dp(18),dp(12),dp(14),dp(12))}
        val texts=Ui.column(this)
        texts.addView(Ui.label(this,"Tự mở khi cắm màn hình",15f,L.INK,true))
        texts.addView(Ui.label(this,"Tự động khởi chạy DroidDesk",12f,L.MUTE).apply{setPadding(0,dp(2),0,0)})
        auto.addView(texts,LinearLayout.LayoutParams(0,-2,1f))
        val states=arrayOf(intArrayOf(android.R.attr.state_checked),intArrayOf())
        auto.addView(android.widget.Switch(this).apply{
            isChecked=prefs.getBoolean("auto_launch",false);contentDescription="Tự mở khi cắm màn hình"
            trackTintList=android.content.res.ColorStateList(states,intArrayOf(L.B2,0xFFC3CCDD.toInt()));thumbTintList=android.content.res.ColorStateList(states,intArrayOf(Color_WHITE,Color_WHITE))
            setOnCheckedChangeListener{_,checked->prefs.edit().putBoolean("auto_launch",checked).apply();if(checked)maybeAutoLaunch()}
        })
        add(auto,18)
    }
    private val Color_WHITE=0xFFFFFFFF.toInt()
}
'''
mp=src/"MainActivity.kt";s=mp.read_text(encoding="utf-8")
i=s.index("    private var selectedId=Display.INVALID_DISPLAY");mp.write_text(s[:i]+NEW,encoding="utf-8")
df=src/"DesktopActivity.kt";t=df.read_text(encoding="utf-8")
df.write_text(once(t,"    private var preset = WindowPreset.SYSTEM","    private var preset = WindowPreset.values().getOrElse(getSharedPreferences(\"workspace\",MODE_PRIVATE).getInt(\"preset\",0)){WindowPreset.SYSTEM}"),encoding="utf-8")
print("v0.18: giao diện sáng đã áp dụng")
