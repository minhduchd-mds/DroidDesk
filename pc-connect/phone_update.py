"""Tự cài / cập nhật ứng dụng DroidDesk trên điện thoại từ APK đi kèm bộ cài máy tính.

Bộ cài Windows mang sẵn app/android/DroidDesk.apk và version.json (versionCode, sha256).
Khi điện thoại chưa có DroidDesk hoặc có bản cũ hơn, máy tính chạy `adb install -r` (giữ dữ liệu).
Không bao giờ gỡ ứng dụng hay hạ phiên bản.
"""
import hashlib
import json
import re
from pathlib import Path

BUNDLE_DIR = Path(__file__).resolve().parent / "android"


def bundled(directory=BUNDLE_DIR):
    """Thông tin APK đi kèm, hoặc None nếu không có / hỏng."""
    try:
        meta = json.loads((Path(directory) / "version.json").read_text("utf-8"))
        apk = Path(directory) / meta["file"]
        code = int(meta["versionCode"])
        digest = str(meta["sha256"]).lower()
        if apk.name != "DroidDesk.apk" or not apk.is_file() or not re.fullmatch(r"[0-9a-f]{64}", digest):
            return None
        return {"path": str(apk), "versionCode": code, "versionName": str(meta.get("versionName", "")), "sha256": digest}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def verified(bundle):
    """Chỉ cài khi tệp đúng là APK đã đóng gói (chống tệp bị thay)."""
    h = hashlib.sha256()
    try:
        with open(bundle["path"], "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        return False
    return h.hexdigest() == bundle["sha256"]


def installed_version(dumpsys):
    m = re.search(r"\bversionCode=(\d+)", dumpsys or "")
    return int(m[1]) if m else None


def needs_update(installed, bundle):
    return bool(bundle) and (installed is None or installed < bundle["versionCode"])


def install_command(adb, serial, bundle):
    return [adb, "-s", serial, "install", "-r", bundle["path"]]


def install_result(output):
    """(thành công?, câu báo cho người dùng)."""
    text = output or ""
    if re.search(r"^Success\s*$", text, re.M):
        return True, "Đã cập nhật DroidDesk trên điện thoại."
    if "INSTALL_FAILED_USER_RESTRICTED" in text or "USER_RESTRICTED" in text:
        return False, ("Điện thoại chặn cài qua USB. Trên điện thoại: Cài đặt › Cài đặt bổ sung › Tùy chọn nhà phát triển › "
                       "bật \"Cài đặt qua USB\", rồi rút ra cắm lại. Hoặc cài tay tệp DroidDesk.apk.")
    if "INSTALL_FAILED_UPDATE_INCOMPATIBLE" in text or "INCONSISTENT_CERTIFICATES" in text:
        return False, ("Bản DroidDesk trên điện thoại được ký khác nên không cài đè được. "
                       "Gỡ DroidDesk trên điện thoại (mất cài đặt của DroidDesk) rồi cắm lại để máy tính cài bản mới.")
    if "INSTALL_FAILED_VERIFICATION_FAILURE" in text or "INSTALL_FAILED_ABORTED" in text:
        return False, ("Điện thoại dừng việc cài DroidDesk (lớp quét bảo mật hoặc bạn bấm Từ chối). "
                       "Mở điện thoại, chọn \"Vẫn cài đặt\" nếu bạn tin bản này, rồi rút ra cắm lại.")
    if "INSUFFICIENT_STORAGE" in text:
        return False, "Điện thoại không đủ dung lượng để cập nhật DroidDesk."
    last = [l for l in text.strip().splitlines() if l.strip()]
    return False, "Không cập nhật được DroidDesk trên điện thoại: " + (last[-1][:160] if last else "không rõ lỗi")
