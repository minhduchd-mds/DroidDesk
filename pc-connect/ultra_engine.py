"""Ultra release diagnostics and explicit isolated Lab validation."""
import os,subprocess,sys
from pathlib import Path
APP_VERSION="0.23.7"
LAB_VERSION="5.0.1-ddlab.2"
BRANDING=Path(__file__).resolve().parent/"branding"
# Máy chủ scrcpy 5.0.1 build lại để điện thoại hiện tên "DroidDesk" thay cho "scrcpy" (engine/build_server.py).
ENGINE_SERVER=Path(__file__).resolve().parent/"engine"/"scrcpy-server"
def clean_engine_env(adb=None):
    env=os.environ.copy()
    for key in ("SCRCPY_SERVER_PATH","DROIDDESK_LAB_SUSPEND","DROIDDESK_LAB_ADAPTIVE"):
        env.pop(key,None)
    if adb:env["ADB"]=adb
    # Icon DroidDesk cho cửa sổ scrcpy (thanh tiêu đề và thanh tác vụ) thay cho icon mặc định.
    if (BRANDING/"scrcpy.png").is_file():env["SCRCPY_ICON_DIR"]=str(BRANDING)
    if ENGINE_SERVER.is_file():env["SCRCPY_SERVER_PATH"]=str(ENGINE_SERVER)
    return env
def validate_lab(root,run):
    folder=Path(root).resolve()
    exe=folder/("scrcpy.exe" if os.name=="nt" else "scrcpy")
    server=folder/"scrcpy-server"
    if not exe.is_file() or not server.is_file():raise ValueError("Thiếu client/server Lab tương ứng.")
    version=run([str(exe),"--version"])
    if LAB_VERSION not in version.split():raise ValueError("Sai phiên bản Lab.")
    return str(exe),str(server)
def lab_args(exe,serial,package):
    from workspace_core import PKG
    if not PKG.fullmatch(package) or package=="com.droiddesk.workspace":raise ValueError("Chọn ứng dụng Android thông thường.")
    if not serial or any(c.isspace() for c in serial):raise ValueError("Thiết bị không hợp lệ.")
    return [exe,"--serial="+serial,"--new-display=720x1280/240","--start-app="+package,"--max-fps=30","--video-bit-rate=2M","--no-audio","--print-fps"]
def read_log_tail(log,limit=65536):
    return log.tail(limit).decode("utf-8","replace")
