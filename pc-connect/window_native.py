"""Operate only on the live, owned scrcpy process supplied by Connect."""
import ctypes,platform,subprocess
from desktop_state import launch_geometry
def target_rect(width,height,layout):
    d=launch_geometry(width,height,0,layout)
    return tuple(d[k] for k in ("--window-x","--window-y","--window-width","--window-height"))
def windows_action(pid,action,rect=None):
    from ctypes import wintypes as w
    u=ctypes.WinDLL("user32",use_last_error=True)
    callback=ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    u.GetWindowThreadProcessId.argtypes=[w.HWND,ctypes.POINTER(w.DWORD)]
    u.EnumWindows.argtypes=[callback,w.LPARAM];u.EnumWindows.restype=w.BOOL
    u.IsWindowVisible.argtypes=[w.HWND];u.IsWindowVisible.restype=w.BOOL
    u.GetWindowTextLengthW.argtypes=[w.HWND];u.GetWindowTextLengthW.restype=ctypes.c_int
    u.ShowWindow.argtypes=[w.HWND,ctypes.c_int];u.ShowWindow.restype=w.BOOL
    u.SetForegroundWindow.argtypes=[w.HWND];u.SetForegroundWindow.restype=w.BOOL
    u.SetWindowPos.argtypes=[w.HWND,w.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,w.UINT];u.SetWindowPos.restype=w.BOOL
    handles=[]
    @callback
    def visit(hwnd,_):
        owner=w.DWORD();u.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
        if owner.value==pid and u.IsWindowVisible(hwnd) and u.GetWindowTextLengthW(hwnd)>0:handles.append(hwnd)
        return True
    u.EnumWindows(visit,0)
    if len(handles)!=1:raise RuntimeError("Không xác định duy nhất cửa sổ scrcpy đang chạy.")
    hwnd=handles[0]
    owner=w.DWORD();u.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
    if owner.value!=pid:raise RuntimeError("Cửa sổ đã thay đổi.")
    if action=="minimize":u.ShowWindow(hwnd,6);return "Đã yêu cầu thu nhỏ; encoder vẫn có thể hoạt động."
    u.ShowWindow(hwnd,9)
    if action=="snap":
        if not u.SetWindowPos(hwnd,None,*rect,0x0014):raise RuntimeError("Windows từ chối đặt vị trí.")
        return "Đã yêu cầu bố trí cửa sổ."
    if not u.SetForegroundWindow(hwnd):raise RuntimeError("Windows giới hạn chuyển foreground; chọn cửa sổ từ taskbar.")
    return "Đã chuyển cửa sổ."
def screen_scale(system=None):
    """Tỉ lệ phóng to của Windows khi tiến trình này không nhận biết DPI (Tk báo toạ độ đã chia tỉ lệ, DroidDesk Engine dùng điểm ảnh thật)."""
    if (system or platform.system())!="Windows":return 1.0
    try:
        if ctypes.windll.user32.IsProcessDPIAware():return 1.0
        return max(1.0,ctypes.windll.shcore.GetScaleFactorForDevice(0)/100)
    except (AttributeError,OSError):return 1.0
def windows_visible(pid):
    """Tiến trình đã có cửa sổ nhìn thấy được chưa."""
    from ctypes import wintypes as w
    u=ctypes.WinDLL("user32");callback=ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM);found=[]
    u.EnumWindows.argtypes=[callback,w.LPARAM];u.IsWindowVisible.argtypes=[w.HWND];u.GetWindowTextLengthW.argtypes=[w.HWND]
    u.GetWindowThreadProcessId.argtypes=[w.HWND,ctypes.POINTER(w.DWORD)]
    @callback
    def visit(hwnd,_):
        owner=w.DWORD();u.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
        if owner.value==pid and u.IsWindowVisible(hwnd) and u.GetWindowTextLengthW(hwnd)>0:found.append(hwnd);return False
        return True
    u.EnumWindows(visit,0);return bool(found)
MAX_WAIT=12.0   # quá mức này mà không thấy cửa sổ thì vẫn nhường chỗ, tránh kẹt khung chờ
def window_ready(process,age,system=None):
    """Cửa sổ của phiên đã hiện hình. Hệ khác Windows không hỏi được nếu chưa cấp quyền, nên chờ 2,5 giây."""
    if process.poll() is not None:return False
    if (system or platform.system())!="Windows":return age>=2.5
    try:return windows_visible(process.pid) or age>=MAX_WAIT
    except OSError:return age>=2.5
def mac_action(pid,action,rect=None):
    lines=['tell application "System Events"','set matchingProcesses to every application process whose unix id is '+str(pid),'if (count of matchingProcesses) is not 1 then error "Process unavailable"','set p to item 1 of matchingProcesses','tell p','if (count of windows) is not 1 then error "Window ambiguous"','set w to window 1']
    if action=="minimize":lines+=['set value of attribute "AXMinimized" of w to true']
    else:
        lines+=['if exists attribute "AXMinimized" of w then set value of attribute "AXMinimized" of w to false']
        if action=="snap":
            x,y,width,height=rect;lines+=['set position of w to {'+str(x)+','+str(y)+'}','set size of w to {'+str(width)+','+str(height)+'}']
        else:lines+=['set frontmost to true','perform action "AXRaise" of w']
    lines+=['end tell','end tell']
    result=subprocess.run(["/usr/bin/osascript","-e","\n".join(lines)],capture_output=True,text=True,timeout=12)
    if result.returncode:raise RuntimeError("macOS không điều khiển được cửa sổ. Kiểm tra quyền Accessibility/Automation nếu muốn cấp; "+result.stderr[:250])
    return "Đã yêu cầu "+("thu nhỏ (encoder vẫn chạy)." if action=="minimize" else "điều khiển cửa sổ.")
def operate(process,action,rect=None,system=None):
    if action not in ("focus","snap","minimize"):raise ValueError("Invalid action")
    if process.poll() is not None or type(process.pid) is not int or process.pid<=0:raise ValueError("Phiên đã đóng.")
    if action=="snap" and (not isinstance(rect,tuple) or len(rect)!=4 or any(type(v) is not int or v<0 or v>20000 for v in rect) or min(rect[2:])<100):raise ValueError("Invalid geometry")
    system=system or platform.system()
    if system=="Windows":return windows_action(process.pid,action,rect)
    if system=="Darwin":return mac_action(process.pid,action,rect)
    raise ValueError("Window control chưa hỗ trợ hệ điều hành này.")
