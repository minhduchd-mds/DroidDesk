"""DroidDesk launcher for the Windows installer.

Starts the Connect app with the bundled Python, and writes any start-up error
to %LOCALAPPDATA%\\DroidDesk\\logs\\start-error.log and shows it in a dialog,
so a failed start never ends silently.
"""
import os
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(HERE)
LOG_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "DroidDesk" / "logs"


def _report(text):
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        (LOG_DIR / "start-error.log").write_text(text, encoding="utf-8")
    except OSError:
        pass
    try:
        import tkinter
        from tkinter import messagebox
        root = tkinter.Tk()
        root.withdraw()
        messagebox.showerror(
            "DroidDesk",
            "DroidDesk không khởi động được.\n\n" + text[-1200:] +
            "\n\nChi tiết: " + str(LOG_DIR / "start-error.log"))
        root.destroy()
    except Exception:
        pass


def main():
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("DroidDesk.Connect")
        except Exception:
            pass
    import connect
    if "--self-test" in sys.argv:
        connect.self_test()
        return
    app = connect.main()
    if app is None:  # Đã có DroidDesk đang chạy: bản đó tự hiện cửa sổ.
        return
    ico = HERE.parent / "DroidDesk.ico"
    if ico.is_file():
        try:
            app.iconbitmap(default=str(ico))
        except Exception:
            pass
    app.mainloop()


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        _report(traceback.format_exc())
        sys.exit(1)
