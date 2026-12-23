"""v0.17: ứng dụng luôn mở bên trong Desktop (cùng màn hình), không gửi yêu cầu mở cửa sổ riêng sang máy tính.
Chạy sau v0.16.0-mxui-minimal.py."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);f=root/"app/src/main/java/com/droiddesk/workspace/DesktopActivity.kt"
def once(s,old,new):
    if s.count(old)!=1:raise SystemExit(f"Expected one anchor: {old[:90]}")
    return s.replace(old,new,1)
b=root/"app/build.gradle.kts";t=b.read_text(encoding="utf-8")
b.write_text(once(t,'versionCode = 16\n        versionName = "0.16.0"','versionCode = 17\n        versionName = "0.17.0"'),encoding="utf-8")
s=f.read_text(encoding="utf-8")
s=once(s,"        if(routePcApp(app)) return\n        when(val result=engine.launch(app.intent(),requestedDisplay,preset)) {\n            LaunchResult.Started -> { shortcutsStore.record(app); refreshAppDock() }",
"""        // Mở ngay trên màn hình của Desktop. Nếu Android hỗ trợ cửa sổ tự do thì đặt giữa màn hình để còn thấy Dock; nếu không, ứng dụng chiếm màn hình và nút Quay lại về Desktop.
        val placement=if(isPcDisplay() && engine.supportsFreeform && preset==WindowPreset.SYSTEM) WindowPreset.CENTER else preset
        when(val result=engine.launch(app.intent(),requestedDisplay,placement)) {
            LaunchResult.Started -> { shortcutsStore.record(app); refreshAppDock(); panels.remove("Ứng dụng")?.let { canvas.removeView(it) }; updateCount()
                if(!engine.supportsFreeform) desktopMessage("Đã mở "+app.name+" trong Desktop · bấm Quay lại để về Desktop") }""")
s=once(s,"Chọn ứng dụng để mở cửa sổ riêng · giữ icon để ghim vào Dock.","Chọn ứng dụng để mở ngay trong Desktop · giữ icon để ghim vào Dock.")
f.write_text(s,encoding="utf-8")
print("v0.17: ứng dụng mở trong Desktop")
