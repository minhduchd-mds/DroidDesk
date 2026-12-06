"""v0.8 overlay, applied after the verified v0.7 source upgrade."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def replace(file,old,new):
    p=root/file
    s=p.read_text(encoding="utf-8")
    if s.count(old)!=1:
        raise SystemExit("Expected exactly one anchor: "+file+" "+old[:80])
    p.write_text(s.replace(old,new,1),encoding="utf-8")
replace("app/build.gradle.kts",'versionCode = 7\n        versionName = "0.7.0"','versionCode = 8\n        versionName = "0.8.0"')
src="app/src/main/java/com/droiddesk/workspace/"
replace(src+"MainActivity.kt",'    override fun onResume(){super.onResume();foreground=true;if(active)refreshIfChanged();maybeAutoLaunch()}','''    private var secondaryEntryAttempted=false
    @Suppress("DEPRECATION")
    override fun onResume(){
        super.onResume()
        foreground=true
        // An explicit launch onto a secondary display is a desktop entry, including scrcpy virtual displays.
        val id=if(Build.VERSION.SDK_INT>=30) display?.displayId ?: Display.INVALID_DISPLAY else windowManager.defaultDisplay.displayId
        if(id>Display.DEFAULT_DISPLAY && !secondaryEntryAttempted){
            secondaryEntryAttempted=true
            val desktop=Intent(this,DesktopActivity::class.java).putExtra("requested_display",id)
            try {
                // Activity context defaults to the current display. No privileged API or global setting.
                startActivity(desktop, android.app.ActivityOptions.makeBasic().setLaunchDisplayId(id).toBundle())
                finish()
                return
            } catch(e:RuntimeException){toast("Android chặn Desktop trên màn hình này: ${e.javaClass.simpleName}")}
        }
        if(active)refreshIfChanged()
        maybeAutoLaunch()
    }''')
replace(src+"MainActivity.kt",'DROIDDESK  /  0.7  ·  CONNECTION CENTER','DROIDDESK  /  0.8  ·  WORKSPACE')
replace(src+"DisplayEngine.kt",'DroidDesk 0.7.0 — chẩn đoán cục bộ','DroidDesk 0.8.0 — chẩn đoán cục bộ')
print("v0.8 desktop secondary entry applied; physical device testing required.")
