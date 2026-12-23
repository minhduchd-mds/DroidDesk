"""v0.22.0: thanh tiêu đề DroidDesk cho cửa sổ ứng dụng Android (kéo, thu nhỏ, phóng to, đóng) qua bộ điều khiển
WmHelper do máy tính khởi động bằng ADB; chuẩn MXUI 1.0 (một bộ token, lưới 4dp, thang chữ, bo góc).

Dùng: python v0.22.0-window-frames.py <thư mục dự án DroidDesk>   (sau v0.21.0)
"""
import pathlib, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent / "v0.22.0"

def replace_once(text, old, new, label):
    n = text.count(old)
    if n != 1: raise SystemExit(f"{label}: expected 1 match, found {n}")
    return text.replace(old, new)

def main(root):
    root = pathlib.Path(root)
    src = root / "app/src/main/java/com/droiddesk/workspace"
    for name in ("DeskKit.kt", "DesktopActivity.kt", "AppFrames.kt", "WmHelper.kt", "MxLight.kt"):
        shutil.copy2(HERE / name, src / name)
    man = root / "app/src/main/AndroidManifest.xml"; t = man.read_text(encoding="utf-8")
    t = replace_once(t, '    <uses-feature android:name="android.hardware.usb.host" android:required="false" />\n',
        '    <uses-feature android:name="android.hardware.usb.host" android:required="false" />\n'
        '    <!-- Thanh tiêu đề DroidDesk trên cửa sổ ứng dụng (chỉ cấp khi người dùng bật Đa nhiệm). -->\n'
        '    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />\n', "manifest")
    man.write_text(t, encoding="utf-8")
    m = src / "MainActivity.kt"; t = m.read_text(encoding="utf-8")
    t = replace_once(t, "Phiên bản 0.21.0", "Phiên bản 0.22.0", "about"); m.write_text(t, encoding="utf-8")
    g = root / "app/build.gradle.kts"; t = g.read_text(encoding="utf-8")
    t = replace_once(t, "versionCode = 21", "versionCode = 22", "code"); t = replace_once(t, 'versionName = "0.21.0"', 'versionName = "0.22.0"', "name")
    g.write_text(t, encoding="utf-8")
    print("v0.22.0 applied to", root)

if __name__ == "__main__":
    main(sys.argv[1])
