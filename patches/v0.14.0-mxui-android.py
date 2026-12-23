"""MXUI cho Android Desktop: token màu/bo góc và chất liệu kính trong suốt. Chạy sau v0.13.0. Cần build và thử trên máy thật."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]); tokens=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parent.parent/"design/mxui/android"
src="app/src/main/java/com/droiddesk/workspace/"
def change(file,old,new):
    p=root/file;s=p.read_text(encoding="utf-8")
    if s.count(old)!=1:raise SystemExit(f"Expected one anchor in {file}: {old[:100]}")
    p.write_text(s.replace(old,new,1),encoding="utf-8")
shutil.copy(tokens/"MxuiTokens.kt",root/src/"MxuiTokens.kt")
for d in ("values","values-night"):
    out=root/"app/src/main/res"/d;out.mkdir(parents=True,exist_ok=True)
    if (out/"mxui.xml").exists():(out/"mxui.xml").unlink()
    shutil.copy(tokens/d/"mxui.xml",out/"mxui.xml")
change("app/build.gradle.kts",'versionCode = 13\n        versionName = "0.13.0"','versionCode = 14\n        versionName = "0.14.0"')
u=src+"Ui.kt"
change(u,'val bg = Color.rgb(14,19,29)','val bg = Mx.BG')
change(u,'val panel = Color.rgb(31,38,50)','val panel = Mx.SURFACE')
change(u,'val text = Color.rgb(236,243,250)','val text = Mx.TEXT')
change(u,'val muted = Color.rgb(169,188,207)','val muted = Mx.MUTED')
change(u,'val accent = Color.rgb(149,204,255)','val accent = Mx.ACCENT')
change(u,'fun glass(c: Context, color: Int = 0xdc212a3b.toInt(), radius: Int = 18)','fun glass(c: Context, color: Int = 0xdc0f2d32.toInt(), radius: Int = Mx.R_LG)')
change(u,'glass(c,panel,12),null)','glass(c,panel,Mx.R_SM),null)')
change(u,'setTextColor(0xff091a30.toInt()); setTypeface(null,Typeface.BOLD)','setTextColor(Mx.ON_BRAND); setTypeface(null,Typeface.BOLD)')
change(u,'shape(c,0xffa5d5ff.toInt(),14),null)','shape(c,Mx.BRAND,Mx.R_MD),null)')
f=src+"DesktopActivity.kt"
change(f,'setBackgroundColor(0xe61c2431.toInt())','setBackgroundColor(0xe60b2427.toInt())')
change(f,'Ui.glass(this@DesktopActivity,0xa51e2837.toInt(),22)','Ui.glass(this@DesktopActivity,0xa50f2d32.toInt(),Mx.R_LG)')
change(f,'Ui.glass(this@DesktopActivity,0xb8303b4d.toInt(),22)','Ui.glass(this@DesktopActivity,0xb814383e.toInt(),Mx.R_LG)')
change(f,'setBackgroundColor(0xff2c3543.toInt())','setBackgroundColor(0xff14383e.toInt())')
change(f,'Ui.glass(this@DesktopActivity,Ui.panel,20)','Ui.glass(this@DesktopActivity,Ui.panel,Mx.R_LG)')
change(f,'Ui.glass(this@DesktopActivity,0xe02a3648.toInt(),14)','Ui.glass(this@DesktopActivity,0xe014383e.toInt(),Mx.R_MD)')
print("Android MXUI v0.14 overlay applied (token, bo góc, màu); chưa có làm mờ nền thật, cần build và thử trên máy thật")
