"""Chất lượng hình Desktop Android: độ phân giải, mật độ điểm ảnh, bitrate. Mặc định Tự động.

Tự động: dựng Desktop gấp 1,5 lần cỡ cửa sổ trên máy tính, tối đa 2560. Đo trên Redmi Note 10 Pro khi kéo bản đồ:
2560 × 1440 đạt 50 hình/giây, bằng Full HD (48); 4K chỉ 21. MIUI bo góc cửa sổ cố định 50 điểm ảnh, dựng to hơn thì góc nhìn nhỏ lại.

Mật độ (dpi) tăng theo độ phân giải để giao diện Desktop giữ cùng kích thước
(1512 dp chiều ngang, bằng khung Desktop trong Figma Section C) và chỉ nét hơn. Nếu điện thoại không mã hoá nổi mức đã
chọn, Connect tự hạ một bậc (4K → 2K → Full HD → HD).
"""
AUTO_LEVEL = "Tự động · khớp cửa sổ"
# Figma Section C vẽ Desktop rộng 1512; mọi cỡ trong mã Android lấy từ Figma. Dựng 1920 dp thì mọi thứ nhỏ đi 21%.
DESKTOP_DP = 1512
AUTO_SHARPNESS = 1.5
AUTO_MAX_WIDTH = 2560   # bộ mã hoá điện thoại tầm trung không theo kịp quá mức này
DESKTOP_LEVELS = (
    # tên hiển thị,              new-display,      bitrate, mã yêu cầu từ Desktop Android
    (AUTO_LEVEL,                "1920x1080/203", "16M", "resauto"),
    ("4K · 3840 × 2160",        "3840x2160/406", "40M", "res2160"),
    ("2K · 2560 × 1440",        "2560x1440/271", "24M", "res1440"),
    ("Full HD · 1920 × 1080",   "1920x1080/203", "16M", "res1080"),
    ("HD · 1280 × 720",         "1280x720/135",  "8M",  "res720"),
)
DEFAULT_LEVEL = DESKTOP_LEVELS[0][0]
DESKTOP_FPS = 60
LABELS = tuple(level[0] for level in DESKTOP_LEVELS)
REQUEST_PREFIX = "com.droiddesk."
FREEFORM_REQUEST = "com.droiddesk.freeform"
# Cài đặt nhà phát triển cho phép ứng dụng mở thành cửa sổ trên màn hình Desktop.
FREEFORM_SETTINGS = (
    ("enable_freeform_support", "1"),
    ("force_resizable_activities", "1"),
)


def level(label):
    for item in DESKTOP_LEVELS:
        if item[0] == label:
            return item
    return DESKTOP_LEVELS[0]


def auto_display(width, height):
    """(new-display, bitrate) đúng tỉ lệ cửa sổ rộng x cao điểm ảnh; giữ giao diện 1512 dp chiều ngang."""
    k = min(AUTO_SHARPNESS, AUTO_MAX_WIDTH / max(width, 1))
    w, h = (max(8, int(v * k) // 8 * 8) for v in (width, height))
    return f"{w}x{h}/{round(160 * w / DESKTOP_DP)}", "16M" if w <= 1920 else "24M"


def budget(label, window=None):
    """(new-display, fps, bitrate) cho mức đã chọn. window = (rộng, cao) điểm ảnh thật của cửa sổ Desktop."""
    item = level(label)
    if item[0] == AUTO_LEVEL and window and window[0] >= 640 and window[1] >= 360:
        size, bitrate = auto_display(*window)
        return size, DESKTOP_FPS, bitrate
    return item[1], DESKTOP_FPS, item[2]


def lower(label):
    """Mức thấp hơn kế tiếp, hoặc None nếu đã thấp nhất."""
    if level(label)[0] == AUTO_LEVEL: return next(l for l in LABELS if l.startswith("Full HD"))
    labels = LABELS
    index = labels.index(level(label)[0])
    return labels[index + 1] if index + 1 < len(labels) else None


def from_request(package):
    """Desktop Android xin đổi độ phân giải: com.droiddesk.res2160 → nhãn 4K."""
    for item in DESKTOP_LEVELS:
        if package == REQUEST_PREFIX + item[3]:
            return item[0]
    return None


def freeform_commands(adb, serial):
    cmds = [[adb, "-s", serial, "shell", "settings", "put", "global", key, value] for key, value in FREEFORM_SETTINGS]
    # Thanh tiêu đề DroidDesk vẽ trên cửa sổ ứng dụng cần quyền hiển thị trên ứng dụng khác.
    cmds.append([adb, "-s", serial, "shell", "appops", "set", "com.droiddesk.workspace", "SYSTEM_ALERT_WINDOW", "allow"])
    return cmds
