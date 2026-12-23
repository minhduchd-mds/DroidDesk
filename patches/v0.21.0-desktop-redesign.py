"""v0.21.0: Desktop mới theo mẫu (logo, thanh trên, cửa sổ Ứng dụng, Dock), kiểu macOS / Windows,
giao diện Sáng / Tối, cửa sổ Tệp tin và Cài đặt, mở ứng dụng thành cửa sổ (freeform) để đa nhiệm.

Dùng: python v0.21.0-desktop-redesign.py <thư mục dự án DroidDesk>   (sau v0.20.0)
"""
import pathlib, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent / "v0.21.0"

def replace_once(text, old, new, label):
    n = text.count(old)
    if n != 1: raise SystemExit(f"{label}: expected 1 match, found {n}")
    return text.replace(old, new)

def main(root):
    root = pathlib.Path(root)
    src = root / "app/src/main/java/com/droiddesk/workspace"
    res = root / "app/src/main/res/drawable-nodpi"
    for name in ("DeskKit.kt", "DesktopActivity.kt"):
        shutil.copy2(HERE / name, src / name)
    for name in ("wall_light.jpg", "wall_dark.jpg", "mark.png"):
        shutil.copy2(HERE / "assets" / name, res / name)
    eng = src / "DisplayEngine.kt"; t = eng.read_text(encoding="utf-8")
    t = replace_once(t, "    fun launch(intent:Intent,id:Int,preset:WindowPreset=WindowPreset.SYSTEM):LaunchResult {",
        "    fun launch(intent:Intent,id:Int,preset:WindowPreset=WindowPreset.SYSTEM,bounds:android.graphics.Rect?=null,windowed:Boolean=false):LaunchResult {", "launch signature")
    t = replace_once(t, """            if(supportsFreeform && preset != WindowPreset.SYSTEM) {
                @Suppress("DEPRECATION")
                val metrics = android.util.DisplayMetrics().also { target.getRealMetrics(it) }
                preset.bounds(metrics.widthPixels,metrics.heightPixels)?.let { options.setLaunchBounds(it) }
            }
            context.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),options.toBundle())""",
        """            if((supportsFreeform || windowed) && (bounds != null || preset != WindowPreset.SYSTEM)) {
                @Suppress("DEPRECATION")
                val metrics = android.util.DisplayMetrics().also { target.getRealMetrics(it) }
                (bounds ?: preset.bounds(metrics.widthPixels,metrics.heightPixels))?.let { options.setLaunchBounds(it) }
            }
            val bundle=options.toBundle()
            // Cửa sổ tự do (freeform) khi người dùng đã bật trong Tùy chọn nhà phát triển. Khoá công khai của ActivityOptions.
            if(windowed) bundle.putInt("android.activity.windowingMode",5)
            context.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),bundle)""", "launch body")
    eng.write_text(t, encoding="utf-8")
    m = src / "MainActivity.kt"; t = m.read_text(encoding="utf-8")
    t = replace_once(t, "Phiên bản 0.20.0", "Phiên bản 0.21.0", "about"); m.write_text(t, encoding="utf-8")
    g = root / "app/build.gradle.kts"; t = g.read_text(encoding="utf-8")
    t = replace_once(t, "versionCode = 20", "versionCode = 21", "code"); t = replace_once(t, 'versionName = "0.20.0"', 'versionName = "0.21.0"', "name")
    g.write_text(t, encoding="utf-8")
    print("v0.21.0 applied to", root)

if __name__ == "__main__":
    main(sys.argv[1])
