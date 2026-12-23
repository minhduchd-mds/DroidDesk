"""Chỉ cho một bản DroidDesk chạy. Mở lần hai thì nhờ bản đang chạy hiện cửa sổ lên.

Dùng khoá tệp của hệ điều hành (msvcrt trên Windows, fcntl trên macOS/Linux):
khoá tự nhả khi tiến trình thoát, kể cả khi bị tắt đột ngột.
"""
import os
from pathlib import Path


class SingleInstance:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.lock_path = self.folder / "instance.lock"
        self.show_path = self.folder / "show.request"
        self.handle = None

    def acquire(self):
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            handle = open(self.lock_path, "a+b")
        except OSError:
            return True  # Không khoá được thì vẫn cho chạy, không chặn người dùng.
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False
        self.handle = handle
        try:
            self.show_path.unlink()
        except OSError:
            pass
        return True

    def request_show(self):
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            self.show_path.write_text("show", encoding="utf-8")
        except OSError:
            pass

    def consume_show(self):
        try:
            self.show_path.unlink()
            return True
        except OSError:
            return False

    def release(self):
        if self.handle is not None:
            self.handle.close()
            self.handle = None
