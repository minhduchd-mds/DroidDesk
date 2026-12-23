"""v0.20.0: sửa lỗi văng ứng dụng khi mở Desktop.

Nguyên nhân (có từ v0.18): DesktopActivity đọc SharedPreferences ngay trong
bộ khởi tạo thuộc tính `preset`. Lúc Android dựng Activity, Context gốc (mBase)
chưa được gắn, nên getSharedPreferences ném NullPointerException và ứng dụng
đóng đột ngột. Mọi đường mở Desktop đều đi qua đây: nút "Mở Desktop" trên
điện thoại, ô "Desktop", và Desktop mở từ máy tính (scrcpy --start-app).

Sửa:
- `preset` khởi tạo bằng SYSTEM, đọc giá trị đã lưu trong onCreate.
- Lấy display id an toàn (có dự phòng) ở MainActivity và DesktopActivity.
- MainActivity giải mã ảnh nền một lần thay vì mỗi lần vẽ lại.
- versionCode 20 / 0.20.0.

Dùng: python v0.20.0-launch-fix.py <thư mục dự án DroidDesk>
"""
import pathlib
import sys


def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected 1 match, found {count}")
    return text.replace(old, new)


def main(root):
    root = pathlib.Path(root)
    src = root / "app/src/main/java/com/droiddesk/workspace"

    desk = src / "DesktopActivity.kt"
    t = desk.read_text(encoding="utf-8")
    t = replace_once(
        t,
        '    private var preset = WindowPreset.values().getOrElse(getSharedPreferences("workspace",MODE_PRIVATE).getInt("preset",0)){WindowPreset.SYSTEM}\n',
        "    // Không đọc SharedPreferences ở đây: lúc dựng Activity, Context chưa sẵn sàng (gây văng ứng dụng ở v0.18–v0.19).\n"
        "    private var preset = WindowPreset.SYSTEM\n",
        "preset initialiser")
    t = replace_once(
        t,
        "        super.onCreate(savedInstanceState)\n        requestedDisplay =",
        "        super.onCreate(savedInstanceState)\n"
        "        preset = WindowPreset.values().getOrElse(prefs.getInt(\"preset\",0)){WindowPreset.SYSTEM}\n"
        "        requestedDisplay =",
        "preset load")
    t = replace_once(
        t,
        "    private fun displayId(): Int = if (android.os.Build.VERSION.SDK_INT >= 30) display?.displayId ?: Display.INVALID_DISPLAY else windowManager.defaultDisplay.displayId\n",
        "    private fun displayId(): Int =\n"
        "        (if (android.os.Build.VERSION.SDK_INT >= 30) runCatching { display?.displayId }.getOrNull() else null)\n"
        "            ?: runCatching { windowManager.defaultDisplay.displayId }.getOrDefault(Display.INVALID_DISPLAY)\n",
        "desktop displayId")
    desk.write_text(t, encoding="utf-8")

    main_kt = src / "MainActivity.kt"
    t = main_kt.read_text(encoding="utf-8")
    t = replace_once(
        t,
        "        val id=if(Build.VERSION.SDK_INT>=30) display?.displayId ?: Display.INVALID_DISPLAY else windowManager.defaultDisplay.displayId\n",
        "        val id=(if(Build.VERSION.SDK_INT>=30) runCatching{display?.displayId}.getOrNull() else null)\n"
        "            ?: runCatching{windowManager.defaultDisplay.displayId}.getOrDefault(Display.DEFAULT_DISPLAY)\n",
        "main displayId")
    t = replace_once(
        t,
        "        (body.parent as? View)?.background=CoverDrawable(android.graphics.BitmapFactory.decodeResource(resources,R.drawable.bg_main))\n",
        "        if(background==null)background=runCatching{CoverDrawable(android.graphics.BitmapFactory.decodeResource(resources,R.drawable.bg_main))}.getOrNull()\n"
        "        (body.parent as? View)?.let{ if(it.background!==background) it.background=background ?: Ui.shape(this,0xFFF4F7FC.toInt(),0) }\n",
        "background cache")
    t = replace_once(
        t,
        "    private var selectedId=Display.INVALID_DISPLAY\n",
        "    private var selectedId=Display.INVALID_DISPLAY\n"
        "    private var background:android.graphics.drawable.Drawable?=null\n",
        "background field")
    t = replace_once(t, "Phiên bản 0.19.0", "Phiên bản 0.20.0", "about")
    main_kt.write_text(t, encoding="utf-8")

    gradle = root / "app/build.gradle.kts"
    t = gradle.read_text(encoding="utf-8")
    t = replace_once(t, "versionCode = 19", "versionCode = 20", "versionCode")
    t = replace_once(t, 'versionName = "0.19.0"', 'versionName = "0.20.0"', "versionName")
    gradle.write_text(t, encoding="utf-8")
    print("v0.20.0 applied to", root)


if __name__ == "__main__":
    main(sys.argv[1])
