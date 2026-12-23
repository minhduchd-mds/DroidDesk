"""Bộ điều khiển cửa sổ ứng dụng trên Desktop Android (WmHelper trong APK DroidDesk).

Máy tính chạy nó qua ADB với quyền shell, để Desktop kéo / thu nhỏ / phóng to / đóng được
cửa sổ ứng dụng Android. Mọi giá trị đưa vào dòng lệnh shell đều được kiểm tra chặt.
"""
import os
import re
import time
from pathlib import Path

PACKAGE = "com.droiddesk.workspace"
HELPER_CLASS = PACKAGE + ".WmHelper"
_APK = re.compile(r"^package:(/data/app/[A-Za-z0-9._~=+/-]+/base\.apk)$")
_UID = re.compile(r"^package:" + re.escape(PACKAGE) + r"\s+uid:(\d{5,7})(?:\s|$)")
OVERLAY_GRANT = ("appops", "set", PACKAGE, "SYSTEM_ALERT_WINDOW", "allow")


def apk_path(output):
    """Đường dẫn base.apk từ `pm path`, hoặc None nếu lạ (không bao giờ đưa chuỗi lạ vào shell)."""
    for line in (output or "").splitlines():
        m = _APK.match(line.strip())
        if m and ".." not in m[1]:
            return m[1]
    return None


def app_uid(output):
    """uid ứng dụng từ `pm list packages -U <gói>`."""
    for line in (output or "").splitlines():
        m = _UID.match(line.strip())
        if m:
            return int(m[1])
    return None


def helper_command(adb, serial, apk, uid):
    if not apk or apk_path("package:" + apk) != apk:
        raise ValueError("apk path")
    if not isinstance(uid, int) or not 10000 <= uid <= 9999999:
        raise ValueError("uid")
    return [adb, "-s", serial, "shell", f"CLASSPATH={apk} app_process /system/bin {HELPER_CLASS} {uid}"]


LOG_LIMIT = 256 * 1024


def log_path(env=None):
    """%LOCALAPPDATA%\\DroidDesk\\logs\\wm-helper.log (cùng chỗ với start-error.log)."""
    env = os.environ if env is None else env
    return Path(env.get("LOCALAPPDATA") or Path.home()) / "DroidDesk" / "logs" / "wm-helper.log"


def open_log(path, serial):
    """Mở nhật ký để ghi thêm (giữ tối đa ~256 KB, bản cũ đổi tên .1). Lỗi thì trả None."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > LOG_LIMIT:
            old = path.with_name(path.name + ".1")
            if old.exists(): old.unlink()
            path.rename(old)
        f = open(path, "ab")
        f.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} WmHelper {serial} ===\n".encode("utf-8"))
        f.flush()
        return f
    except OSError:
        return None


def overlay_command(adb, serial):
    return [adb, "-s", serial, "shell", *OVERLAY_GRANT]
