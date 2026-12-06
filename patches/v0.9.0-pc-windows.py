"""v0.9: opt-in PC window routing for scrcpy displays, never overlay third-party apps."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def replace(file,old,new):
    p=root/file
    s=p.read_text(encoding="utf-8")
    if s.count(old)!=1:
        raise SystemExit("Expected one anchor: "+file+" "+old[:80])
    p.write_text(s.replace(old,new,1),encoding="utf-8")
replace("app/build.gradle.kts",'versionCode = 8\n        versionName = "0.8.0"','versionCode = 9\n        versionName = "0.9.0"')
src="app/src/main/java/com/droiddesk/workspace/"
replace(src+"MainActivity.kt",'DROIDDESK  /  0.8  ·  WORKSPACE','DROIDDESK  /  0.9  ·  WINDOWS')
replace(src+"DisplayEngine.kt",'DroidDesk 0.8.0 — chẩn đoán cục bộ','DroidDesk 0.9.0 — chẩn đoán cục bộ')
replace(src+"DesktopActivity.kt",'''    private fun launchApp(app:AppEntry) {
        if(!verifySessionDisplay()) return
        when(val result=engine.launch(app.intent(),requestedDisplay,preset)) {''','''    private fun isPcDisplay():Boolean =
        requestedDisplay != Display.DEFAULT_DISPLAY &&
            engine.manager.getDisplay(requestedDisplay)?.name?.equals("scrcpy",ignoreCase=true)==true

    private fun routePcApp(app:AppEntry):Boolean {
        if(!isPcDisplay()) return false
        val sent=runCatching {
            val marker=java.io.File(filesDir,"pc-window-session")
            val token=marker.readText().trim()
            val age=System.currentTimeMillis()-marker.lastModified()
            require(token.matches(Regex("[a-f0-9]{32}")) && age in 0L..20_000L)
            val queue=java.io.File(filesDir,"pc-window-requests")
            require(queue.length()<48_000L)
            val id=java.util.UUID.randomUUID().toString()
            queue.appendText("$token|$id|"+app.component.packageName+"\\n")
        }.isSuccess
        if(sent) {
            shortcutsStore.record(app); refreshAppDock()
            notice("Đã gửi yêu cầu mở cửa sổ riêng trên máy tính.")
        } else {
            notice("Không có PC Connect v0.4 đang hoạt động. Mở lại Desktop từ Connect; không mở toàn màn hình để tránh mất Dock.")
        }
        return true
    }
    private fun launchApp(app:AppEntry) {
        if(!verifySessionDisplay()) return
        if(routePcApp(app)) return
        when(val result=engine.launch(app.intent(),requestedDisplay,preset)) {'''.replace('+"\\\\n"','+"\\n"'))
replace(src+"DesktopActivity.kt",'content.addView(Ui.label(this,if(engine.supportsFreeform) "Vị trí chỉ là yêu cầu; Android có thể bỏ qua." else "Máy không khai báo freeform; ứng dụng mở theo chế độ hệ thống.",12f,Ui.muted))','content.addView(Ui.label(this,if(isPcDisplay()) "PC Connect: ứng dụng mở thành cửa sổ riêng trên máy tính, đóng hoặc thu nhỏ bằng thanh tiêu đề Windows/macOS." else if(engine.supportsFreeform) "Vị trí chỉ là yêu cầu; Android có thể bỏ qua." else "Máy không khai báo freeform; ứng dụng mở theo chế độ hệ thống.",12f,Ui.muted))')
replace(src+"DesktopActivity.kt",'presetButton.isEnabled=engine.supportsFreeform','presetButton.isEnabled=engine.supportsFreeform && !isPcDisplay()')
print("v0.9 PC window bridge overlay applied.")
