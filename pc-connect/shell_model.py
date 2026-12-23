"""Khung chờ Desktop C: trạng thái kết nối → nội dung hiển thị. Hàm thuần, không Tk, không ADB.

Một cửa sổ duy nhất: khung chờ hiện ngay khi mở DroidDesk, đi qua các pha dưới đây,
rồi Desktop Android thay vào đúng vị trí. Rút cáp hay lỗi thì khung chờ quay lại.
"""
from dataclasses import dataclass, field

# Mốc chuẩn bị Desktop (connect.launch_session cập nhật host.open_stage).
STAGE_ALLOWED, STAGE_VERSION, STAGE_INSTALL, STAGE_WINDOWS, STAGE_OPEN = 1, 2, 3, 4, 5

GUIDE = ("Bật Gỡ lỗi USB trong Tùy chọn nhà phát triển trên điện thoại.",
         "Dùng cáp USB hỗ trợ truyền dữ liệu để nối điện thoại với máy tính.",
         "Mở khóa điện thoại và chọn “Cho phép” khi thấy yêu cầu gỡ lỗi USB.",
         "DroidDesk sẽ cài hoặc cập nhật ứng dụng, sau đó mở Desktop.")


@dataclass(frozen=True)
class Facts:
    """Những gì Connect biết tại một thời điểm."""
    tools: bool = True              # có adb + DroidDesk Engine
    states: dict = field(default_factory=dict)   # serial → device / unauthorized / offline
    serial: str = ""
    stage: int = 0                  # mốc chuẩn bị, 0 = chưa mở
    opening: bool = False           # đã yêu cầu mở, Desktop chưa hiện hình
    closing: bool = False
    restarting: bool = False
    lost: bool = False              # vừa mất kết nối khi đang dùng
    by_phone: bool = False          # người dùng ngắt từ điện thoại
    error: str = ""
    device_name: str = ""
    level: str = "4K"
    locked: bool = False            # màn hình điện thoại đang khóa, chờ mở khóa
    updating: bool = False          # điện thoại cần cài / cập nhật ứng dụng


@dataclass(frozen=True)
class Shell:
    phase: str
    badge: str
    tone: str                       # wait / info / ok / bad
    title: str
    steps: tuple = ()               # (trạng thái todo|now|ok, chữ)
    caption: str = ""
    hint: str = ""
    progress: object = None         # None = không có, "wait" = đang dò, 0..1
    main: tuple = None              # (nhãn, hành động)
    second: tuple = None
    device: str = ""
    choose: bool = False            # nhiều điện thoại: cho chọn


def phase(f):
    if not f.tools: return "tools"
    ready = f.states.get(f.serial) == "device"
    if ready and f.locked: return "locked"
    if ready and (f.restarting or f.closing): return "restarting" if f.restarting else "closing"
    if ready and f.opening: return "preparing"
    if f.lost: return "lost"      # vừa rút cáp: adb báo trễ vài giây, không nói "sẵn sàng" nhầm
    if ready and f.error: return "error"
    if ready: return "ready"
    if sum(v == "device" for v in f.states.values()) > 1: return "choose"
    if "unauthorized" in f.states.values(): return "unauthorized"
    return "searching"


def preparing_steps(f):
    stage = max(f.stage, STAGE_ALLOWED)
    texts = ("Điện thoại đã cho phép gỡ lỗi USB", "Kiểm tra phiên bản DroidDesk trên điện thoại",
             "Cập nhật DroidDesk trên điện thoại" if f.updating else "Ứng dụng trên điện thoại sẵn sàng",
             "Chuẩn bị chế độ cửa sổ", f"Mở Desktop ở độ phân giải {f.level}")
    # Mốc 1 (đã cho phép) luôn xong; mốc đang làm là stage + 0, các mốc trước đó đã xong.
    current = max(stage, STAGE_VERSION)
    return tuple(("ok" if i < current else "now" if i == current else "todo", t) for i, t in enumerate(texts, 1))


def build(f):
    p = phase(f)
    if p == "tools":
        return Shell(p, "Thiếu công cụ", "bad", "DroidDesk chưa cài đủ", caption="Thiếu ADB hoặc DroidDesk Engine.",
                     hint="Cài lại DroidDesk bằng bộ cài rồi mở lại.", second=("Dò lại ngay", "refresh"))
    if p == "choose":
        return Shell(p, "Nhiều điện thoại", "info", "Chọn điện thoại để mở Desktop", choose=True,
                     caption="Có nhiều điện thoại đang kết nối.", hint="DroidDesk mở một Desktop tại một thời điểm.")
    if p == "unauthorized":
        steps = tuple(("ok" if i < 3 else "now" if i == 3 else "todo", t) for i, t in enumerate(GUIDE, 1))
        return Shell(p, "Chờ cho phép USB", "wait", "Kết nối điện thoại lần đầu", steps, "Đang chờ bạn bấm “Cho phép” trên điện thoại…",
                     "Chọn “Luôn cho phép từ máy tính này” để lần sau tự vào Desktop.", "wait", second=("Dò lại ngay", "refresh"))
    if p in ("searching", "lost"):
        lost = p == "lost"
        return Shell(p, "Mất kết nối" if lost else "Chưa tìm thấy điện thoại", "bad" if lost else "wait",
                     "Mất kết nối với điện thoại" if lost else "Kết nối điện thoại lần đầu", tuple(("todo", t) for t in GUIDE),
                     "Cắm lại cáp USB và mở khóa điện thoại…" if lost else "Đang chờ điện thoại…",
                     "Desktop tự mở lại khi có kết nối." if lost else "DroidDesk tự tìm thiết bị mỗi 2 giây.", "wait", second=("Dò lại ngay", "refresh"))
    if p == "preparing":
        done = max(f.stage, STAGE_ALLOWED)
        return Shell(p, "Đã cấp quyền USB", "info", "Đang chuẩn bị Desktop", preparing_steps(f), progress=done / 5 - 0.08, device=f.device_name,
                     caption="Giữ cáp kết nối và mở khóa điện thoại." if f.updating else "Desktop sẽ hiện ngay tại cửa sổ này.")
    if p == "locked":
        return Shell(p, "Đã kết nối", "wait", "Mở khóa điện thoại", device=f.device_name, caption="Desktop tự mở ngay khi bạn mở khóa.",
                     hint="Điện thoại không cho mở Desktop khi màn hình đang khóa.", progress="wait", second=("Cài đặt", "settings"))
    if p in ("restarting", "closing"):
        again = p == "restarting"
        return Shell(p, "Đã kết nối", "ok", "Đang mở lại Desktop" if again else "Đang đóng Desktop", device=f.device_name,
                     caption="Áp dụng cài đặt mới, vài giây là xong." if again else "Đang dừng phiên trên điện thoại…", progress="wait")
    if p == "error":
        return Shell(p, "Đã kết nối", "ok", "Không mở được Desktop", device=f.device_name, caption=f.error,
                     hint="Thử lại, hoặc chọn độ phân giải thấp hơn trong Cài đặt.", main=("Thử lại", "open"), second=("Cài đặt", "settings"))
    return Shell(p, "Đã kết nối", "ok", "Đã ngắt từ điện thoại" if f.by_phone else "Sẵn sàng mở Desktop", device=f.device_name,
                 caption="Desktop Android sẽ hiện ngay tại cửa sổ này.", main=("Mở Desktop", "open"), second=("Cài đặt", "settings"))


def fit(width, height, ratio=16 / 9, share=0.86, smallest=(1000, 640)):
    """Cỡ vùng nội dung 16:9 vừa màn hình; dùng chung cho khung chờ và Desktop để thay chỗ không nhảy hình."""
    w = min(width * share, (height - 72) * ratio)
    w = min(max(w, smallest[0]), max(width - 16, 320))
    return int(w), int(w / ratio)
