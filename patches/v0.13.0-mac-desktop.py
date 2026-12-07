"""Preserve original Android desktop; refine its menu, dock and in-desktop app browser."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
src="app/src/main/java/com/droiddesk/workspace/"
def change(file,old,new):
    p=root/file;s=p.read_text(encoding="utf-8")
    if s.count(old)!=1:raise SystemExit(f"Expected one anchor in {file}: {old[:100]}")
    p.write_text(s.replace(old,new,1),encoding="utf-8")
change("app/build.gradle.kts",'versionCode = 12\n        versionName = "0.12.0"','versionCode = 13\n        versionName = "0.13.0"')
change(src+"MainActivity.kt","DROIDDESK  /  0.12  ·  ENCODER LAB","DROIDDESK  /  0.13  ·  DESKTOP")
f=src+"DesktopActivity.kt"
change(f,'setPadding(dp(14),0,dp(14),0); setBackgroundColor(0xd9161d2b.toInt())','setPadding(dp(18),0,dp(18),0); setBackgroundColor(0xe61c2431.toInt())')
change(f,'Ui.label(this,"◈  DroidDesk",15f,Ui.text,true)','Ui.label(this,"◈  DroidDesk",14f,Ui.text,true)')
change(f,'root.addView(top,LinearLayout.LayoutParams(-1,dp(42)))','root.addView(top,LinearLayout.LayoutParams(-1,dp(36)))')
change(f,'menu("Control Center"){openControlCenter()}','menu("  Điều khiển  "){openControlCenter()}')
change(f,'shortcut("Tệp","files"){openFiles()}; shortcut("Ứng dụng","apps"){openApps()}; shortcut("Ghi chú","notes"){openNotes()}','shortcut("Tệp","files"){openFiles()}; shortcut("Ghi chú","notes"){openNotes()}')
change(f,'val widget=Ui.column(this).apply { background=Ui.glass(this@DesktopActivity,0xa3212b3d.toInt(),24);setPadding(dp(22),dp(18),dp(22),dp(18)) }','val widget=Ui.column(this).apply { background=Ui.glass(this@DesktopActivity,0xa51e2837.toInt(),22);setPadding(dp(18),dp(14),dp(18),dp(14)) }')
change(f,'widget.addView(Ui.label(this,"WORKSPACE  /  01",11f,Ui.accent,true))','widget.addView(Ui.label(this,"HÔM NAY",10f,Ui.accent,true))')
change(f,'widget.addView(Ui.button(this,"Mở Launchpad") { openApps() })','widget.addView(Ui.label(this,"Mở ứng dụng từ Dock",12f,Ui.muted))')
change(f,'FrameLayout.LayoutParams(dp(260),-2,Gravity.TOP or Gravity.START)','FrameLayout.LayoutParams(dp(222),-2,Gravity.TOP or Gravity.START)')
change(f,'setPadding(dp(8),dp(4),dp(8),dp(10))','setPadding(dp(12),dp(4),dp(12),dp(12))')
change(f,'background=Ui.glass(this@DesktopActivity,0xc72b3546.toInt(),25); elevation=dp(8).toFloat()','background=Ui.glass(this@DesktopActivity,0xb8303b4d.toInt(),22); elevation=dp(9).toFloat()')
change(f,'task("Launchpad","apps"){openApps()}','task("Ứng dụng","apps"){openApps()}')
change(f,'val content=padColumn(); content.addView(Ui.label(this,"Launchpad",23f,Ui.text,true))','val content=padColumn(); content.addView(Ui.label(this,"Ứng dụng",22f,Ui.text,true))')
change(f,'hint="Tìm ứng dụng · giữ icon để ghim"','hint="Tìm theo tên ứng dụng"')
change(f,'content.addView(presetButton)','if(!isPcDisplay()) content.addView(presetButton)')
change(f,'PC Connect: ứng dụng mở thành cửa sổ riêng trên máy tính, đóng hoặc thu nhỏ bằng thanh tiêu đề Windows/macOS.','Chọn ứng dụng để mở cửa sổ riêng · giữ icon để ghim vào Dock.')
change(f,'content.addView(Ui.primaryButton(this,"Launchpad · ứng dụng thật"){openApps()})','content.addView(Ui.primaryButton(this,"Ứng dụng"){openApps()})')
change(f,'val header=Ui.row(this).apply { setBackgroundColor(0xff303a4b.toInt()); setPadding(dp(8),0,dp(4),0) }','val header=Ui.row(this).apply { setBackgroundColor(0xff2c3543.toInt()); setPadding(dp(10),0,dp(6),0) }')
change(f,'background=Ui.glass(this@DesktopActivity,Ui.panel,16); elevation=dp(12).toFloat()','background=Ui.glass(this@DesktopActivity,Ui.panel,20); elevation=dp(14).toFloat()')
change(f,'FrameLayout.LayoutParams(dp(17),dp(17),Gravity.CENTER)','FrameLayout.LayoutParams(dp(15),dp(15),Gravity.CENTER)')
change(f,'header.addView(hit,LinearLayout.LayoutParams(dp(34),dp(44)))','header.addView(hit,LinearLayout.LayoutParams(dp(30),dp(40)))')
change(f,'header.addView(View(this),LinearLayout.LayoutParams(dp(102),1))','header.addView(View(this),LinearLayout.LayoutParams(dp(90),1))')
change(f,'        if(sent) {\n            shortcutsStore.record(app); refreshAppDock()\n            notice("Đã gửi yêu cầu mở cửa sổ riêng trên máy tính.")','        if(sent) {\n            shortcutsStore.record(app); refreshAppDock()\n            panels.remove("Ứng dụng")?.let { canvas.removeView(it) }; updateCount()\n            desktopMessage("Đang yêu cầu mở "+app.name+" trên máy tính…")')
change(f,'    private fun notice(text: String) = Toast.makeText(this,text,Toast.LENGTH_LONG).show()','''    private fun notice(text: String) = Toast.makeText(this,text,Toast.LENGTH_LONG).show()
    private var messageView:TextView?=null
    private fun desktopMessage(text:String) {
        if(!::canvas.isInitialized) return
        messageView?.let { canvas.removeView(it) }
        val v=Ui.label(this,text,12f,Ui.text).apply {
            background=Ui.glass(this@DesktopActivity,0xe02a3648.toInt(),14)
            setPadding(dp(16),dp(10),dp(16),dp(10))
            gravity=Gravity.CENTER
        }
        messageView=v
        canvas.addView(v,FrameLayout.LayoutParams(-2,-2,Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL).apply{bottomMargin=dp(12)})
        handler.postDelayed({ if(messageView===v){canvas.removeView(v);messageView=null} },3000)
    }''')
change(src+"Ui.kt",'background = glass(c, panel, 12);','backgroundTintList=null; background = android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x25ffffff),glass(c,panel,12),null);')
change(src+"MacVisuals.kt",'intArrayOf(0xff0c1529.toInt(),0xff29456d.toInt(),0xffad7595.toInt())','intArrayOf(0xff101e36.toInt(),0xff395a88.toInt(),0xff9b7cb7.toInt())')
change(src+"MacVisuals.kt",'intArrayOf(0xff071e26.toInt(),0xff236a71.toInt(),0xffb7e7cc.toInt())','intArrayOf(0xff102b37.toInt(),0xff357e83.toInt(),0xffb7dfce.toInt())')
change(src+"MacVisuals.kt",'intArrayOf(0xff17112b.toInt(),0xff584274.toInt(),0xffd3a288.toInt())','intArrayOf(0xff201a38.toInt(),0xff674d88.toInt(),0xffd2a6b8.toInt())')
print("Android desktop UI v0.13 overlay applied")
