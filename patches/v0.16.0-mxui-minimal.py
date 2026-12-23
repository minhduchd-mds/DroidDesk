"""MXUI v0.16 cho Android: bỏ mọi thứ không cần cho người dùng thường. Chạy sau v0.15.0-mxui-simple.py.
Màn hình chính: trạng thái + Mở Desktop (+ Mở ứng dụng + công tắc tự mở). Bỏ bảng Công cụ, HDMI Lab, Shizuku, chẩn đoán.
Desktop: bỏ menu trên trùng với dock, cột lối tắt trùng dock, nút Control Center, nút 'Đóng · Về Desktop'."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);src=root/"app/src/main/java/com/droiddesk/workspace"
def rw(p,fn):
    s=p.read_text(encoding="utf-8");t=fn(s);p.write_text(t,encoding="utf-8")
def once(s,old,new):
    if s.count(old)!=1:raise SystemExit(f"Expected one anchor: {old[:90]}")
    return s.replace(old,new,1)
b=root/"app/build.gradle.kts"
rw(b,lambda s:once(s,'versionCode = 15\n        versionName = "0.15.0"','versionCode = 16\n        versionName = "0.16.0"'))

NEW='''    private var selectedId=Display.INVALID_DISPLAY
    private fun render(){
        lastSnapshot=engine.report();body.removeAllViews()
        body.gravity=android.view.Gravity.CENTER_VERTICAL
        fun add(view:View,top:Int=0,w:Int=-1,h:Int=-2){body.addView(view,LinearLayout.LayoutParams(w,h).apply{topMargin=dp(top);gravity=android.view.Gravity.CENTER_HORIZONTAL})}
        val screens=engine.screens();val usb=engine.usbDevices()
        val usable=screens.filter{!it.privateDisplay && it.state==Display.STATE_ON}
        val target=usable.firstOrNull{it.id==selectedId} ?: usable.firstOrNull()
        add(android.widget.ImageView(this).apply{setImageDrawable(DeskIcon("display"));importantForAccessibility=View.IMPORTANT_FOR_ACCESSIBILITY_NO},0,dp(96),dp(96))
        val title=if(target!=null)"Sẵn sàng" else if(screens.isNotEmpty())"Màn hình chưa dùng được" else "Chưa có màn hình ngoài"
        val sub=if(target!=null)"${target.name} · ${target.width}×${target.height} · ${target.hz.toInt()} Hz"
            else if(screens.isNotEmpty())"Màn hình đang tắt hoặc là màn hình riêng tư."
            else if(usb.isNotEmpty())"Đã thấy USB nhưng chưa có màn hình. Kiểm tra cáp, hub và nguồn."
            else "Cắm cáp USB-C hoặc HDMI tới màn hình."
        add(Ui.label(this,title,28f,if(target!=null)Mx.OK else Ui.text,true).apply{gravity=android.view.Gravity.CENTER},22)
        add(Ui.label(this,sub,14f,Ui.muted).apply{gravity=android.view.Gravity.CENTER;setPadding(dp(12),0,dp(12),0)},6)
        if(usable.size>1){
            val chips=Ui.row(this).apply{gravity=android.view.Gravity.CENTER}
            usable.forEach{s->chips.addView(Ui.pill(this,"${s.name.take(14)} · ${s.id}",s.id==target?.id){selectedId=s.id;render()},LinearLayout.LayoutParams(-2,-2).apply{leftMargin=dp(4);rightMargin=dp(4)})}
            add(chips,16)
        }
        if(target!=null)add(Ui.primaryButton(this,"Mở Desktop"){launch(target.id)}.apply{textSize=17f;minHeight=dp(60)},28)
        else if(screens.isEmpty())add(Ui.primaryButton(this,"Thử trên điện thoại"){launch(Display.DEFAULT_DISPLAY)}.apply{textSize=17f;minHeight=dp(60)},28)
        if(target!=null)add(Ui.link(this,"Mở ứng dụng trên màn hình này"){showRemoteApps(target.id)},6)
        add(android.widget.Switch(this).apply{
            text="Tự mở khi cắm màn hình";textSize=13f;setTextColor(Ui.muted);isChecked=prefs.getBoolean("auto_launch",false);minHeight=dp(48)
            setOnCheckedChangeListener{_,checked->prefs.edit().putBoolean("auto_launch",checked).apply();if(checked)maybeAutoLaunch()}
        },30)
    }
}
'''
def main(s):
    i=s.index("    private var selectedId=Display.INVALID_DISPLAY");return s[:i]+NEW
rw(src/"MainActivity.kt",main)

def desk(s):
    out=[];n=0
    for ln in s.split("\n"):
        t=ln.lstrip()
        if t.startswith("val shortcuts = Ui.column") or t.startswith("fun shortcut(title") or t.startswith('shortcut("Tệp"') or t.startswith("canvas.addView(shortcuts") or t.startswith("if(resources.configuration.screenWidthDp>=600) { menu(") or t.startswith('content.addView(Ui.button(this,"Đóng · Về Desktop")'):
            n+=1;continue
        out.append(ln)
    if n!=6:raise SystemExit(f"Expected to drop 6 lines, dropped {n}")
    s="\n".join(out)
    s=once(s,'top.addView(status); menu("  Điều khiển  "){openControlCenter()}','top.addView(status)')
    s=once(s,'task("Control Center","display"){openControlCenter()}; task("Giao diện"','task("Giao diện"')
    return s
rw(src/"DesktopActivity.kt",desk)
print("Android MXUI v0.16 đã áp dụng: bản tối giản.")
