"""MXUI v0.15 cho Android: màn hình chính chỉ còn 1 việc chính (Mở Desktop).
Chạy sau v0.14.0-mxui-android.py:  python3 -I v0.15.0-mxui-simple.py <thư mục gốc dự án>
Màn hình chính: từ ~20 nút xuống 4 điểm chạm (Mở Desktop, Mở ứng dụng, công tắc tự mở, Công cụ).
Mọi công cụ phần cứng/chẩn đoán/ứng dụng đồng hành chuyển vào một bảng nổi "Công cụ & chẩn đoán"."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
src=root/"app/src/main/java/com/droiddesk/workspace"

def change(path,old,new):
    s=path.read_text(encoding="utf-8")
    if s.count(old)!=1:raise SystemExit(f"Expected one anchor in {path.name}: {old[:90]}")
    path.write_text(s.replace(old,new,1),encoding="utf-8")

change(root/"app/build.gradle.kts",'versionCode = 14\n        versionName = "0.14.0"','versionCode = 15\n        versionName = "0.15.0"')

UI_HELPERS='''    fun pill(c: Context, value: String, selected: Boolean, action: () -> Unit) = TextView(c).apply {
        text = value; textSize = 13f; gravity = android.view.Gravity.CENTER
        setTextColor(if (selected) Mx.ON_BRAND else Mx.TEXT)
        background = shape(c, if (selected) Mx.BRAND else Mx.SURFACE2, 999)
        minHeight = dp(c,40); setPadding(dp(c,16),dp(c,8),dp(c,16),dp(c,8)); isClickable = true; isFocusable = true
        setOnClickListener { action() }
    }
    fun link(c: Context, value: String, action: () -> Unit) = TextView(c).apply {
        text = value; textSize = 14f; gravity = android.view.Gravity.CENTER; setTextColor(Mx.ACCENT)
        minHeight = dp(c,48); isClickable = true; isFocusable = true
        background = android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x25ffffff), shape(c,0x00000000,Mx.R_MD), null)
        setOnClickListener { action() }
    }
    fun listRow(c: Context, title: String, sub: String = "", action: () -> Unit): LinearLayout = row(c).apply {
        minimumHeight = dp(c,56); setPadding(dp(c,14),dp(c,8),dp(c,10),dp(c,8)); isClickable = true; isFocusable = true; contentDescription = title
        background = android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x25ffffff), shape(c,0x00000000,Mx.R_MD), null)
        val t = column(c); t.addView(label(c,title,15f))
        if (sub.isNotEmpty()) t.addView(label(c,sub,12f,muted).apply { setPadding(0,dp(c,2),0,0) })
        addView(t, LinearLayout.LayoutParams(0,-2,1f)); addView(label(c,"›",22f,muted))
        setOnClickListener { action() }
    }
'''
change(src/"Ui.kt","    private fun textColor() = text\n",UI_HELPERS+"    private fun textColor() = text\n")

NEW_RENDER='''    private var selectedId=Display.INVALID_DISPLAY
    private fun showText(title:String,message:String)=android.app.AlertDialog.Builder(this).setTitle(title).setMessage(message).setPositiveButton("Đóng",null).show()
    private fun showUsbInfo(usb:List<String>)=showText("USB & khả năng thiết bị",buildString{
        appendLine("USB Host: ${if(engine.supportsUsb)"Có khai báo" else "Không khai báo"}")
        appendLine("Activity phụ: ${if(engine.supportsSecondary)"Có khai báo" else "Không khai báo"}")
        appendLine("Freeform: ${if(engine.supportsFreeform)"Có khai báo" else "Không khai báo"}")
        appendLine();appendLine("Thiết bị USB (${usb.size}):")
        if(usb.isEmpty())appendLine("  (không có)") else usb.forEach{appendLine("  $it")}
        appendLine();append("Nhận USB không đồng nghĩa hỗ trợ HDMI. Android không có API công khai xác nhận DP Alt Mode trên mọi máy.")
    })
    private fun openTools(screens:List<Screen>,usb:List<String>,target:Screen?){
        val dialog=android.app.Dialog(this)
        dialog.requestWindowFeature(android.view.Window.FEATURE_NO_TITLE)
        val col=Ui.column(this).apply{setPadding(dp(12),dp(14),dp(12),dp(16))}
        fun head(t:String)=col.addView(Ui.label(this,t.uppercase(),11f,Mx.MUTED,true).apply{setPadding(dp(14),dp(14),0,dp(2))})
        fun item(t:String,s:String="",a:()->Unit)=col.addView(Ui.listRow(this,t,s){dialog.dismiss();a()})
        col.addView(Ui.label(this,"Công cụ & chẩn đoán",20f,Ui.text,true).apply{setPadding(dp(14),0,0,dp(2))})
        head("Kiểm tra màn hình")
        if(target!=null){
            item("Thông số màn hình","${target.name} · ${target.width}×${target.height}"){showText(target.name,engine.screenDetails(target.id))}
            item("Kiểm tra 2 cửa sổ Android thật","Hiện mã 6 số trên monitor"){runWindowTest(target.id)}
        }
        if(ValidationStore.target>=0){
            item("Xác nhận mã trên monitor","Chỉ nhập mã nếu thấy trên màn hình thật"){confirmVisual()}
            item("Kết thúc phiên kiểm tra"){ValidationStore.invalidate(ValidationStore.target);render()}
        }
        item("Kết quả kiểm tra phần cứng","Bằng chứng thực tế, không suy đoán"){showText("Hardware & Window Lab",ValidationStore.report())}
        val spare=screens.firstOrNull{it.presentation}
        if(spare!=null && presentation==null)item("Trình chiếu dự phòng","Chỉ ghi chú và thông tin, không phải desktop"){showPresentation(spare.id)}
        if(presentation!=null){
            item("Hiện ghi chú trên màn hình ngoài"){presentation?.showNotes()}
            item("Hiện thông tin màn hình ngoài"){presentation?.showInfo()}
            item("Dừng trình chiếu"){stopPresentation();render()}
        }
        head("Chẩn đoán")
        item("USB & khả năng thiết bị","${usb.size} thiết bị USB"){showUsbInfo(usb)}
        item("Sao chép báo cáo + nhật ký","Kiểm tra trước khi chia sẻ"){getSystemService(ClipboardManager::class.java)?.setPrimaryClip(ClipData.newPlainText("DroidDesk hardware lab",engine.report()+"\\n"+ValidationStore.timeline()));toast("Đã sao chép báo cáo. Kiểm tra trước khi chia sẻ.")}
        item("Hướng dẫn kết nối nâng cao","Native · PC Bridge · Shizuku"){showText("Native / PC Bridge / Shizuku","Native: cần màn hình Android nhận. Bật desktop/freeform nếu OEM có tùy chọn. PC Bridge: dùng scrcpy trên máy tính và USB debugging. Shizuku: có thể dùng Android Display Extend như app đồng hành; DroidDesk chưa gọi API quyền cao. Không cách nào bổ sung DP Alt Mode bằng APK.")}
        head("Ứng dụng đồng hành (tùy chọn)")
        item("Display Extend","Touchpad và bàn phím"){openCompanion("io.github.jqssun.displayextend","https://github.com/jqssun/android-display-extend")}
        item("Display Mirror","Màn hình qua mạng hoặc USB"){openLink("https://github.com/jqssun/android-display-mirror")}
        item("Shizuku","Thiết lập quyền nâng cao"){openCompanion("moe.shizuku.privileged.api","https://shizuku.rikka.app/")}
        head("Hệ thống")
        item("Xem thử desktop trên điện thoại"){launch(Display.DEFAULT_DISPLAY)}
        item("Tùy chọn nhà phát triển"){runCatching{startActivity(Intent(Settings.ACTION_APPLICATION_DEVELOPMENT_SETTINGS))}.onFailure{toast("Hãy mở Tùy chọn nhà phát triển trong Cài đặt.")}}
        item("Cài đặt hiển thị Android"){runCatching{startActivity(Intent(Settings.ACTION_DISPLAY_SETTINGS))}.onFailure{toast("Không mở được cài đặt")}}
        col.addView(Ui.label(this,"DroidDesk 0.15 · Không root · Không mạng · Không tự cấp quyền USB",11f,Mx.MUTED).apply{setPadding(dp(14),dp(14),dp(14),0)})
        val sheet=ScrollView(this).apply{background=Ui.glass(this@MainActivity,0xf20b2427.toInt(),Mx.R_XL);addView(col)}
        val frame=android.widget.FrameLayout(this).apply{setPadding(dp(8),dp(8),dp(8),dp(8));addView(sheet)}
        dialog.setContentView(frame)
        dialog.window?.apply{setBackgroundDrawable(android.graphics.drawable.ColorDrawable(0));setGravity(android.view.Gravity.BOTTOM);setLayout(-1,-2);setDimAmount(0.55f)}
        dialog.show()
    }
    private fun render(){
        lastSnapshot=engine.report();body.removeAllViews()
        fun add(view:View,margin:Int=12){body.addView(view,LinearLayout.LayoutParams(-1,-2).apply{bottomMargin=dp(margin)})}
        val screens=engine.screens();val usb=engine.usbDevices()
        val usable=screens.filter{!it.privateDisplay && it.state==Display.STATE_ON}
        val target=usable.firstOrNull{it.id==selectedId} ?: usable.firstOrNull()
        add(Ui.label(this,"DroidDesk",30f,Ui.text,true),2)
        add(Ui.label(this,"Biến điện thoại thành máy tính để bàn",14f,Ui.muted),18)
        val hero=Ui.column(this).apply{background=Ui.glass(this@MainActivity,0xe614383e.toInt(),Mx.R_XL);setPadding(dp(20),dp(20),dp(20),dp(12))}
        val top=Ui.row(this)
        top.addView(android.widget.ImageView(this).apply{setImageDrawable(DeskIcon("display"));importantForAccessibility=View.IMPORTANT_FOR_ACCESSIBILITY_NO},LinearLayout.LayoutParams(dp(56),dp(56)))
        val txt=Ui.column(this)
        val title=if(target!=null)"Sẵn sàng" else if(screens.isNotEmpty())"Màn hình chưa dùng được" else "Chưa có màn hình ngoài"
        val sub=if(target!=null)"${target.name} · ${target.width}×${target.height} · ${target.hz.toInt()} Hz"
            else if(screens.isNotEmpty())"Màn hình đang tắt hoặc là màn hình riêng tư."
            else if(usb.isNotEmpty())"Đã thấy USB nhưng chưa có màn hình. Kiểm tra cáp, hub và nguồn."
            else "Cắm cáp USB-C/HDMI tới màn hình, hoặc thử ngay trên điện thoại."
        txt.addView(Ui.label(this,title,20f,if(target!=null)Mx.OK else Ui.text,true))
        txt.addView(Ui.label(this,sub,13f,Ui.muted).apply{setPadding(0,dp(3),0,0)})
        top.addView(txt,LinearLayout.LayoutParams(0,-2,1f).apply{leftMargin=dp(14)})
        hero.addView(top)
        if(usable.size>1){
            val chips=Ui.row(this).apply{setPadding(0,dp(14),0,0)}
            usable.forEach{s->chips.addView(Ui.pill(this,"${s.name.take(14)} · ${s.id}",s.id==target?.id){selectedId=s.id;render()},LinearLayout.LayoutParams(-2,-2).apply{rightMargin=dp(8)})}
            hero.addView(chips)
        }
        if(target!=null)hero.addView(Ui.primaryButton(this,"Mở Desktop"){launch(target.id)},LinearLayout.LayoutParams(-1,-2).apply{topMargin=dp(18)})
        else if(screens.isEmpty())hero.addView(Ui.primaryButton(this,"Thử desktop trên điện thoại"){launch(Display.DEFAULT_DISPLAY)},LinearLayout.LayoutParams(-1,-2).apply{topMargin=dp(18)})
        if(target!=null)hero.addView(Ui.link(this,"Mở ứng dụng trên màn hình này"){showRemoteApps(target.id)},LinearLayout.LayoutParams(-1,-2).apply{topMargin=dp(2)})
        hero.addView(android.widget.Switch(this).apply{
            text="Tự mở desktop khi cắm màn hình";textSize=13f;setTextColor(Ui.muted);isChecked=prefs.getBoolean("auto_launch",false);minHeight=dp(48)
            setOnCheckedChangeListener{_,checked->prefs.edit().putBoolean("auto_launch",checked).apply();if(checked)maybeAutoLaunch()}
        },LinearLayout.LayoutParams(-1,-2).apply{topMargin=dp(4)})
        add(hero,14)
        if(presentation!=null)add(Ui.link(this,"Đang trình chiếu trên màn hình ngoài · Dừng"){stopPresentation();render()},8)
        add(Ui.listRow(this,"Công cụ & chẩn đoán","Kiểm tra HDMI, báo cáo, ứng dụng đồng hành"){openTools(screens,usb,target)}.apply{background=Ui.glass(this@MainActivity,0xcc0f2d32.toInt(),Mx.R_LG)},14)
        add(Ui.label(this,"Không root · Không mạng · Không tự cấp quyền USB",12f,Ui.muted).apply{gravity=android.view.Gravity.CENTER})
    }
}
'''
mp=src/"MainActivity.kt"
s=mp.read_text(encoding="utf-8")
i=s.index("    private fun render(){")
mp.write_text(s[:i]+NEW_RENDER,encoding="utf-8")
print("Android MXUI v0.15 đã áp dụng: màn hình chính 4 điểm chạm, công cụ vào bảng nổi. Cần build và thử trên máy thật.")
