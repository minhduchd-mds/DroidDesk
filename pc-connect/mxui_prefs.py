"""Chọn giao diện MXUI hay giao diện cũ. Không cần Tk, ghi tệp nhỏ trong thư mục người dùng."""
import json,os
from pathlib import Path
MODES=("mxui","legacy")
def prefs_path():
    return Path(os.environ.get("DROIDDESK_HOME") or Path.home()/".droiddesk")/"ui.json"
def load_mode(path=None,env=None):
    env=os.environ if env is None else env
    forced=str(env.get("DROIDDESK_UI","")).strip().lower()
    if forced in MODES:return forced
    try:
        value=json.loads(Path(path or prefs_path()).read_text("utf-8")).get("ui")
        return value if value in MODES else "mxui"
    except (OSError,ValueError,AttributeError):return "mxui"
def _read(path=None):
    try:
        data=json.loads(Path(path or prefs_path()).read_text("utf-8"))
        return data if isinstance(data,dict) else {}
    except (OSError,ValueError):return {}
def _write(data,path=None):
    p=Path(path or prefs_path());p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(data),encoding="utf-8");os.replace(tmp,p)
def save_mode(mode,path=None):
    if mode not in MODES:raise ValueError("Giao diện không hợp lệ")
    data=_read(path);data["ui"]=mode;_write(data,path)
def load_auto_open(path=None):
    """Tự mở Desktop khi thấy điện thoại. Mặc định bật."""
    value=_read(path).get("auto_open",True)
    return value if isinstance(value,bool) else True
def save_auto_open(value,path=None):
    data=_read(path);data["auto_open"]=bool(value);_write(data,path)
def load_desktop_level(path=None):
    """Độ phân giải Desktop. Mặc định Tự động (khớp cửa sổ)."""
    from desktop_quality import LABELS,DEFAULT_LEVEL
    value=_read(path).get("desktop_level",DEFAULT_LEVEL)
    return value if value in LABELS else DEFAULT_LEVEL
def save_desktop_level(value,path=None):
    from desktop_quality import LABELS
    if value not in LABELS:raise ValueError("Độ phân giải không hợp lệ")
    data=_read(path);data["desktop_level"]=value;_write(data,path)
def switch_message(mode):
    return "Đã chọn giao diện "+("MXUI" if mode=="mxui" else "cũ")+" · đóng và mở lại DroidDesk Connect để áp dụng."
