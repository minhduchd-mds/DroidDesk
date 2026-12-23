"""DroidDesk Connect: local-only desktop companion. Requires official adb and scrcpy."""
import os
import re
import shutil
import subprocess
import sys
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import json
import ipaddress
import secrets
import shlex
import platform
import time
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from pathlib import Path
from workspace_core import FILES_REQUEST, CLOSE_REQUEST, launcher_packages, window_geometry
import desktop_quality
import window_helper
import phone_update
from mxui_prefs import load_desktop_level, save_desktop_level
from finder_window import FinderWindow
from desktop_state import launch_geometry
from window_native import operate,target_rect,window_ready,screen_scale
from app_catalog import fetch_catalog,app_title
from lifecycle_state import Lifecycle
from lifecycle_ui import LifecycleWindow
from process_inspector import inspect_package,stop_package
from stream_quality import MODES,fetch_caps,plan,extra_flags
from stream_metrics import fps_summary,thermal_status
from quality_ui import QualityWindow
from host_media import decoder_args,audio_command,video_count
from desktop_audio import audio_requested,audio_state,audio_api_ok
from adaptive_scheduler import snapshot,admission,describe
from log_tail import LogTail
from bounded_io import bounded_command
from ultra_engine import APP_VERSION,clean_engine_env,validate_lab,lab_args,read_log_tail
from ultra_report import session_report
from launch_compat import compatible_window_args,launch_error, encoder_failed
from launch_queue import LaunchQueue
from dashboard import Dashboard
from mxui_dashboard import MxuiDashboard
from mxui_prefs import load_mode
from catalog_table import can_open

PACKAGE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
RESOLUTIONS = ("1280x800/160", "1920x1080/240", "720x1280/240", "1920x1080/160", "1280x720/120", "960x540/120", "540x960/180", "480x854/160")
DESKTOP_PACKAGE = "com.droiddesk.workspace"
DESKTOP_SIZE = "1920x1080/160"
def refresh_due(now,last,streaming):
    """Đang chạy Desktop thì dò máy thưa (10 giây) cho nhẹ; vừa hết phiên là dò lại mỗi 2 giây, để cắm lại cáp thấy máy ngay."""
    return now-last>=(10.0 if streaming else 2.0)

ADB_LOST = 255   # adb shell thoát mã 255 khi mất thiết bị
ENGINE_DISCONNECTED = 2   # scrcpy thoát mã 2 khi mất kết nối (rút cáp): không phải lỗi mã hoá, không hạ độ phân giải
PROFILES = {"Tablet · 1280 × 800": RESOLUTIONS[0], "Media · 1920 × 1080": RESOLUTIONS[1], "Mobile · 720 × 1280": RESOLUTIONS[2], "Desktop · 1920 × 1080": DESKTOP_SIZE}
AUDIO_MODES = ("Máy tính", "Điện thoại", "Cả hai (Android 13+)")

PERFORMANCE = {
    "Tiết kiệm": {"desktop":("960x540/120",12,"1M"),"app":("480x854/160",20,"1M"),"limit":3},
    "Cân bằng": {"desktop":("1280x720/120",15,"1M"),"app":("540x960/180",30,"2M"),"limit":3},
    "Chất lượng cao": {"desktop":("1920x1080/160",30,"4M"),"app":("720x1280/240",45,"4M"),"limit":4},
    "Mượt 60 FPS (thử)": {"desktop":("1280x720/120",15,"1M"),"app":("720x1280/240",60,"6M"),"limit":1},
}

def performance_options(flags,fps,bitrate):
    return [f"{name}={value}" for name,value in (("--max-fps",fps),("--video-bit-rate",bitrate),("--video-codec","h264"),("--video-buffer",0)) if name in flags]

def valid_resolution(resolution):
    match=re.fullmatch(r"(\d{2,4})x(\d{2,4})/(\d{2,3})",resolution or "")
    return bool(match and 320<=int(match[1])<=3840 and 320<=int(match[2])<=3840 and int(match[1])*int(match[2])<=3840*2160 and 80<=int(match[3])<=480)

def session_budget(mode,role,resolution=None):
    cfg=PERFORMANCE[mode]
    size,fps,bitrate=cfg["desktop" if role=="desktop" else "app"]
    if role=="manual" and resolution:
        wh,dpi=resolution.split("/")
        w,h=map(int,wh.split("x"))
        rw,rh=map(int,size.split("/")[0].split("x"))
        scale=min(1.0,max(rw,rh)/max(w,h))
        size=f"{max(320,int(w*scale)//2*2)}x{max(320,int(h*scale)//2*2)}/{max(80,round(int(dpi)*scale))}"
    return size,fps,bitrate

def device_states(output):
    states = {}
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[1] in ("device", "offline", "unauthorized", "recovery", "sideload", "bootloader"):
            states[fields[0]] = fields[1]
    return states

def device_models(output):
    """serial → tên máy từ "adb devices -l" (model:Redmi_Note_10_Pro)."""
    found={}
    for line in output.splitlines():
        m=re.search(r"\bmodel:(\S+)",line)
        if m:found[line.split()[0]]=m[1].replace("_"," ")
    return found

def hello_command(adb,serial,name):
    """Báo cho ứng dụng trên điện thoại biết máy tính đang chờ, đồng thời đọc lựa chọn của người dùng trên điện thoại."""
    clean=re.sub(r"[^A-Za-z0-9_.-]+","-",name or "")[:40].strip("-.") or "PC"
    return [adb,"-s",serial,"shell","content","call","--uri",CATALOG_URI,"--method","pcHello","--arg",clean]

def hello_reply(text):
    """Bundle[{open=true, auto=false}] → {"open":True,"auto":False}; không hiểu thì None."""
    pairs=dict(re.findall(r"\b(open|auto)=(true|false)\b",text or ""))
    return {"open":pairs.get("open")=="true","auto":pairs.get("auto","true")=="true"} if pairs else None

def desktop_geometry(x,y,width,height,scale=1.0):
    """Vị trí cửa sổ Desktop = đúng vùng nội dung của khung chờ (đổi sang điểm ảnh thật nếu Windows phóng to)."""
    return {"--window-"+k:str(round(v*scale)) for k,v in (("x",x),("y",y),("width",width),("height",height))}

def devices_from_output(output):
    return [serial for serial, state in device_states(output).items() if state == "device"]

def endpoint(value):
    host, sep, port = value.strip().rpartition(":")
    if not sep or not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise ValueError("Enter IPv4:port or [IPv6]:port from Android Wireless debugging.")
    address = ipaddress.ip_address(host.strip("[]"))
    if address.is_multicast or address.is_unspecified or address.is_loopback:
        raise ValueError("Invalid phone IP address.")
    return ("[" + str(address) + "]" if address.version == 6 else str(address)) + ":" + str(int(port))

def pair_command(adb, address, code):
    if not re.fullmatch(r"[0-9]{6}", code):
        raise ValueError("Enter the six-digit pairing code.")
    return [adb, "pair", endpoint(address)]

def connection_summary(states):
    ready = sum(s == "device" for s in states.values())
    unauthorized = sum(s == "unauthorized" for s in states.values())
    offline = sum(s == "offline" for s in states.values())
    return f"{ready} ready · {unauthorized} awaiting approval · {offline} offline"

def packages_from_output(output):
    return sorted({line[8:].strip() for line in output.splitlines()
                   if line.startswith("package:") and PACKAGE.fullmatch(line[8:].strip())})

def session_options(flags, audio=False, screen_off=False, keep_awake=False, duplicate=False, codec="opus", power_on=True):
    if codec not in ("opus","aac"):
        raise ValueError("Unsupported audio codec")
    args = []
    if not audio:
        args.append("--no-audio")
    else:
        args.extend(["--audio-codec="+codec, "--audio-buffer=100"])
        if duplicate:
            if "--audio-dup" not in flags:
                raise ValueError("DroidDesk Engine không hỗ trợ phát âm thanh ở cả hai nơi.")
            args.append("--audio-dup")
    # --keep-active giữ sáng mà không đổi cài đặt máy. --stay-awake đổi cài đặt "sáng khi sạc" và có thể không được trả lại
    # (hai phiên hình và tiếng mở sát nhau làm tiến trình dọn dẹp của scrcpy sập).
    awake="--keep-active" if "--keep-active" in flags else "--stay-awake"
    for enabled, flag in ((screen_off,"--turn-screen-off"),(keep_awake,awake),(not power_on,"--no-power-on")):
        if enabled:
            if flag not in flags:
                raise ValueError("DroidDesk Engine không hỗ trợ tùy chọn: "+flag)
            args.append(flag)
    return args

PHONE_LOCKED = "Điện thoại đang khóa. Mở khóa điện thoại để vào Desktop."

def keyguard_command(adb, serial):
    return [adb,"-s",serial,"shell","dumpsys activity activities | grep -m1 isKeyguardShowing; true"]

def keyguard_showing(text):
    """MIUI chặn Desktop mở sau màn hình khóa (cửa sổ đen), nên phải chờ người dùng mở khóa."""
    return "isKeyguardShowing=true" in (text or "")

def close_apps_with_display(cmd, miui):
    """MIUI: chuyển cửa sổ tự do về màn hình điện thoại khi đóng Desktop để lại "màn hình chết" vẫn giữ cửa sổ đó; SystemUI chạy lại
    là sập lặp ("Task appeared more than once") và máy tự khởi động lại. Trên MIUI thì đóng ứng dụng cùng màn hình ảo."""
    return [a for a in cmd if a!="--no-vd-destroy-content"] if miui else cmd

def app_command(scrcpy, serial, package, resolution, flags, audio=False, **options):
    if not serial or not PACKAGE.fullmatch(package) or not valid_resolution(resolution):
        raise ValueError("Select an authorized device, a valid package and a supported size.")
    if not all(f in flags for f in ("--new-display", "--start-app")):
        raise ValueError("DroidDesk Engine thiếu màn hình ảo. Cài lại DroidDesk.")
    args = [scrcpy, "--serial="+serial, "--new-display="+resolution,
            "--start-app="+package, "--window-title="+window_title(package)]
    if "--no-vd-destroy-content" in flags:
        args.append("--no-vd-destroy-content")
    if "--flex-display" in flags:
        args.append("--flex-display")
    args.extend(session_options(flags,audio=audio,**options))
    return args

def window_title(package):
    # Cửa sổ Desktop chỉ mang tên sản phẩm, đúng như trên thanh tác vụ.
    return "DroidDesk" if package == DESKTOP_PACKAGE else "DroidDesk · " + package

def mirror_command(scrcpy, serial, flags, **options):
    if not serial: raise ValueError("Select an authorized device.")
    return [scrcpy,"--serial="+serial,"--window-title=DroidDesk | Phone"] + session_options(flags,**options)

CATALOG_URI="content://com.droiddesk.workspace.catalog"

def bridge_command(adb, serial, token, initialize=False):
    # Bản APK phát hành không debuggable nên không dùng "run-as": đi qua ContentProvider chỉ cho ADB shell.
    if not re.fullmatch(r"[a-f0-9]{32}", token):
        raise ValueError("Invalid bridge token")
    method="bridgeInit" if initialize else "bridgePoll"
    return [adb,"-s",serial,"shell","content","call","--uri",CATALOG_URI,"--method",method,"--arg",token]

def bridge_requests(text, token):
    # "content call" in ra Bundle[{r=dòng1,dòng2}]; tách lại thành từng dòng "token|uuid|gói".
    found=re.search(r"\br=([^}\]]*)",text or "")
    if found: text=found[1].replace(",","\n")
    for line in text.splitlines():
        fields=line.split("|")
        if len(fields)==3 and fields[0]==token and re.fullmatch(r"[a-f0-9-]{36}",fields[1]) and PACKAGE.fullmatch(fields[2]) and fields[2]!=DESKTOP_PACKAGE:
            yield fields[1], fields[2]

def child_command(scrcpy, serial, package, flags, screen_width, screen_height, index, mode="Cân bằng"):
    size,fps,bitrate=session_budget(mode,"app")
    cmd=app_command(scrcpy,serial,package,size,flags,audio=False,power_on="--no-power-on" not in flags)
    cmd.extend(performance_options(flags,fps,bitrate))
    # Closing this host window removes its own virtual display; do not move content to main phone screen.
    cmd=[x for x in cmd if x!="--no-vd-destroy-content"]
    width=max(200,min(400,screen_width//3))
    height=max(300,min(700,screen_height-120))
    x=max(0,screen_width-width-55-(index%4)*45)
    y=45+(index%4)*35
    for flag,value in (("--window-width",width),("--window-height",height),("--window-x",x),("--window-y",y)):
        if flag in flags: cmd.append(f"{flag}={value}")
    return compatible_window_args(cmd)

def find_tools():
    home = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
    suffix = ".exe" if os.name == "nt" else ""
    candidates = [home / "tools", home]
    def locate(name):
        for directory in candidates:
            p = directory / (name + suffix)
            if p.is_file():
                # Prefer the bundled tool even if permissions are missing, so diagnostics can identify the real error.
                return str(p.resolve())
        return shutil.which(name)
    # Bản cài Windows đổi tên scrcpy.exe thành DroidDesk-Engine.exe (tệp gốc, không sửa nội dung).
    return locate("adb"), locate("DroidDesk-Engine") or locate("scrcpy")

def run(args, timeout=20, input_text=None):
    return bounded_command(args,timeout,input_text)

class Connect(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DroidDesk")
        self.geometry(f"{min(1400,self.winfo_screenwidth()-60)}x{min(960,self.winfo_screenheight()-90)}")
        self.minsize(min(1000,self.winfo_screenwidth()-60),min(650,self.winfo_screenheight()-90))
        self.configure(bg="#eef2fd")
        self.adb, self.scrcpy = find_tools()
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.results = Queue()
        self.processes = {}
        self.lifecycle=Lifecycle()
        self.inspect_queue={}
        self.terminate_deadlines={}
        self.exiting=False
        self.lifecycle_window=None
        self.encoder_caps={}
        self.quality_window=None
        self.ultra_mode=tk.StringVar(value="Tắt")
        self.video_codec=tk.StringVar(value="h264")
        self.ultra_orientation=tk.StringVar(value="Ngang")
        self.video_buffer=tk.StringVar(value="0")
        self.measure_fps=tk.BooleanVar(value=False)
        self.decoder=tk.StringVar(value="auto")
        self.adaptive=tk.BooleanVar(value=True)
        self.audio_buffer=tk.StringVar(value="100")
        self.sensor_samples={}
        self.sensor_label=tk.StringVar(value="Nhiệt/RAM: chưa đo")
        self.ultra_sessions=set()
        self.lab_sessions=set()
        self.lab_folder=None
        self.lab_suspend=tk.BooleanVar(value=False)
        self.lab_adaptive=tk.BooleanVar(value=False)
        self.packages = []
        self.busy = False
        self.states = {}
        self.refreshed_at = 0.0   # lần dò máy gần nhất
        self.loaded_serial = None
        self.connection = tk.StringVar(value="Checking bundled tools…")
        self.serial = tk.StringVar()
        self.profile = tk.StringVar(value=list(PROFILES)[0])
        self.audio_mode = tk.StringVar(value=AUDIO_MODES[0])
        self.codec = tk.StringVar(value="aac")
        self.audio_pending=set()
        self.audio_status=tk.StringVar(value="Âm thanh PC: chưa kết nối")
        self.screen_off = tk.BooleanVar(value=False)
        self.keep_awake = tk.BooleanVar(value=True)
        self.audio_owners = set()
        self.power_owners = set()
        self.bridges = {}
        self.bridge_cursor = 0
        self.performance = tk.StringVar(value="Cân bằng")
        self.window_stats = tk.StringVar(value="0 phiên hoạt động")
        self.session_configs = {}
        self.flags_cache = {}
        self.last_start = {}
        self.pending_children = []
        self.user_launches=LaunchQueue()
        self.launch_errors={}
        self.started_at={}
        # Desktop: mức độ phân giải đang dùng theo từng máy (có thể đã tự hạ), và cờ đang khởi động lại.
        self.desktop_level=load_desktop_level();self.desktop_active={};self.desktop_restarting=False;self.relaunch_serial=None;self.wm_helpers={}
        # Khung chờ đọc các mốc này để hiện tiến trình chuẩn bị Desktop.
        self.open_stage=0;self.open_updating=False;self.desktop_exit=0;self.closed_by_phone=set();self.unlock_wait=set();self.desktop_retry={}
        self.device_models={};self.phone_prefs={}
        self.error_text=tk.StringVar(value="")
        self.finder_window=None
        self.launch_layout=tk.StringVar(value="Tự động")
        self.catalog={}
        self.desktop_package=DESKTOP_PACKAGE
        self.run_tool=run
        self.status = tk.StringVar(value="Kết nối điện thoại Android và cấp quyền USB debugging.")
        self.dashboard=(MxuiDashboard if load_mode()=="mxui" else Dashboard)(self,PROFILES,AUDIO_MODES,PERFORMANCE)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(150, self.drain)
        self.refresh()
        self.after(2000, self.auto_refresh)
        self.after(900, self.poll_bridge)
        self.after(25000,self.monitor_resources)

    def submit(self, work, done, quiet=False, on_error=None):
        if self.busy or self.exiting:
            return False
        self.busy = True
        if not quiet:
            self.status.set("Đang xử lý…")
        def worker():
            try:
                self.results.put((done, work(), None, on_error))
            except Exception as exc:
                self.results.put((done, None, str(exc), on_error))
        self.pool.submit(worker)
        return True

    def drain(self):
        while not self.results.empty():
            done, value, error, on_error = self.results.get()
            self.busy = False
            if error:
                self.status.set(error)
                if on_error:on_error(error)
            else:
                done(value)
        for key, p in list(self.processes.items()):
            process, log = p
            deadline=self.terminate_deadlines.get(key)
            if deadline is not None and time.monotonic()>=deadline and process.poll() is None:
                try: process.kill()
                except OSError: pass
                # Keep closing state until the process has actually exited.
                self.terminate_deadlines[key]=time.monotonic()+3
            if process.poll() is not None:
                self.terminate_deadlines.pop(key,None)
                elapsed=time.monotonic()-self.started_at.pop(key,time.monotonic())
                self.ultra_sessions.discard(key)
                was_lab=key in self.lab_sessions
                self.lab_sessions.discard(key)
                if was_lab:self.lifecycle.allowed.discard(key)
                connected=self.states.get(key[0])=="device" and not self.exiting
                ask=self.lifecycle.ended(key,process.returncode,connected)
                if connected and key in self.lifecycle.records: self.inspect_queue[key]=ask
                del self.processes[key]
                self.session_configs.pop(key,None)
                self.audio_owners.discard(key)
                if key[1]=="audio-only" and self.serial.get()==key[0]:self.audio_status.set("Âm thanh PC: đã dừng; dùng Kết nối lại âm thanh nếu cần")
                self.power_owners.discard(key)
                if key[1]==DESKTOP_PACKAGE:
                    self.desktop_exit=process.returncode;self.open_stage=0
                    self.bridges.pop(key[0],None)
                    self.stop_wm_helper(key[0])
                    self.pending_children=[p for p in self.pending_children if p[0]!=key[0]]
                log.finish()
                details = log.tail(16000).decode("utf-8", errors="replace").strip().splitlines()
                log.close()
                if key[1]=="audio-only" and process.returncode and deadline is None and self.serial.get()==key[0]:
                    self.audio_status.set("Lỗi âm thanh: "+launch_error(details,process.returncode)+" · thử AAC / mở khóa máy")
                if key[1]!="audio-only" and video_count(self.processes,key[0])==0 and (key[0],"audio-only") in self.processes:
                    self.terminate_owned((key[0],"audio-only"),"exit")
                    self.audio_pending.discard(key[0])
                suffix = (" · " + details[-1][:300]) if details and process.returncode else ""
                measured=fps_summary("\n".join(details))
                if measured:suffix+=f" · FPS log: {measured['mean']} mean / {measured['count']} samples (tail)"
                if key[1]==DESKTOP_PACKAGE and connected and self.relaunch_serial==key[0]:
                    self.relaunch_serial=None;self.after(900,lambda s=key[0]:self.relaunch_desktop(s))
                    self.status.set("Đang mở lại Desktop với cài đặt mới…")
                elif key[1]==DESKTOP_PACKAGE and process.returncode not in (0,ENGINE_DISCONNECTED) and elapsed<15 and connected and deadline is None and desktop_quality.lower(self.desktop_active.get(key[0],self.desktop_level)):
                    self.log_engine(key[0],process.returncode,details);self.desktop_restarting=True
                    current=self.desktop_active.get(key[0],self.desktop_level);nxt=desktop_quality.lower(current)
                    if not encoder_failed(details) and time.monotonic()-self.desktop_retry.get(key[0],-99)>30:
                        # Lỗi tạm thời: thử lại một lần ở đúng mức cũ, không hạ chất lượng oan.
                        self.desktop_retry[key[0]]=time.monotonic();self.status.set("Desktop chưa mở được, đang thử lại…")
                    else:
                        # Máy không mã hoá nổi mức này: tự hạ một bậc rồi mở lại.
                        self.desktop_active[key[0]]=nxt
                        self.status.set(f"Điện thoại không chạy được {current.split(' ·')[0]}; chuyển sang {nxt.split(' ·')[0]}.")
                    self.after(900,lambda s=key[0]:self.relaunch_desktop(s))
                elif process.returncode not in (0,ENGINE_DISCONNECTED) and elapsed<15 and connected and deadline is None:
                    failure=launch_error(details,process.returncode)
                    self.launch_errors[key]=failure
                    self.error_text.set(key[1]+" · "+failure)
                    self.status.set(failure)
                else:self.status.set("Window closed: " + key[1] + " (exit " + str(process.returncode) + ")" + suffix)
        if not self.busy and not self.exiting and self.audio_pending:
            serial=self.serial.get()
            self.audio_pending.intersection_update({serial})
            if serial in self.audio_pending and (serial,"audio-only") not in self.processes and self.audio_may_start(serial):
                self.audio_pending.discard(serial)
                if self.states.get(serial)=="device" and audio_requested(self.audio_mode.get()) and video_count(self.processes,serial)>0:
                    self.start_desktop_audio(serial)
        if not self.busy and not self.exiting and self.user_launches.items:
            serial=self.serial.get()
            request=self.user_launches.take(serial,self.states.get(serial)=="device")
            if request:self.launch_session(*request)
            else:self.status.set("Yêu cầu mở đã hết hạn hoặc thiết bị thay đổi; chọn app lại.")
        if not self.busy and not self.exiting and self.inspect_queue:
            key,ask=self.inspect_queue.popitem()
            if key not in self.processes and self.states.get(key[0])=="device": self.inspect_lifecycle(key,ask=ask)
        self.update_window_stats()
        self.after(150, self.drain)

    def update_window_stats(self):
        serial=self.serial.get()
        count=video_count(self.processes,serial)
        audio=" + audio" if (serial,"audio-only") in self.processes else ""
        limit=1 if any(k[0]==serial for k in self.ultra_sessions) else PERFORMANCE[self.performance.get()]["limit"]
        value=f"{count}/{limit} video"+audio
        if self.window_stats.get()!=value:self.window_stats.set(value)

    def show_lifecycle(self):
        if self.lifecycle_window is not None and self.lifecycle_window.win.winfo_exists():
            self.lifecycle_window.win.deiconify();self.lifecycle_window.win.lift()
        else:self.lifecycle_window=LifecycleWindow(self)

    def terminate_owned(self,key,reason):
        if key not in self.processes or key in self.terminate_deadlines:return
        self.lifecycle.mark_close(key,reason)
        try:self.processes[key][0].terminate()
        except OSError:pass
        self.terminate_deadlines[key]=time.monotonic()+3

    def release_video(self,key,parent=None):
        if key not in self.processes or key not in self.lifecycle.records:return
        if messagebox.askyesno("Giải phóng video","Đóng luồng video và màn hình ảo, không Force Stop ứng dụng. Lưu dữ liệu trước: mở lại có thể tạo task mới, không bảo đảm giữ trạng thái. Tiếp tục?",parent=parent or self):
            self.terminate_owned(key,"park")

    def reopen_video(self,key):
        if key[0]!=self.serial.get() or self.states.get(key[0])!="device" or key not in self.lifecycle.records or key in self.processes:
            self.status.set("Chọn phiên đã đóng trên thiết bị đang kết nối.");return
        if key[1] not in self.packages:
            self.status.set("Đồng bộ danh sách ứng dụng trước khi mở lại.");return
        self.launch_session(key[1],PROFILES[self.profile.get()])

    def request_close_stream(self,key,parent=None):
        if key not in self.processes:return
        if messagebox.askyesno("Đóng cửa sổ","Đóng phiên truyền và màn hình ảo? Lưu dữ liệu trong app trước.",parent=parent or self):
            self.terminate_owned(key,"user")

    def inspect_lifecycle(self,key,ask=False):
        if key not in self.lifecycle.records or self.states.get(key[0])!="device" or self.exiting:return
        serial,pkg=key
        def work():return inspect_package(run,self.adb,serial,pkg)
        def done(data):
            if self.states.get(serial)!="device":return
            self.lifecycle.observed(key,data)
            suffix=" · RAM PSS cao" if data["warning"] else ""
            if key not in self.launch_errors:self.status.set(pkg+(" · còn tiến trình" if data["pids"] else " · không thấy tiến trình khớp")+suffix)
            if ask and data["pids"] and key not in self.processes and self.lifecycle.can_stop(key):
                self.confirm_stop(key)
        if not self.submit(work,done,quiet=True):
            self.status.set("Đang bận. Thử đo lại.")

    def confirm_stop(self,key,parent=None):
        if self.busy or self.exiting:
            self.status.set("Đang bận. Thử lại.");return
        if key in self.processes:
            self.status.set("Đóng phiên truyền trước khi dừng hoàn toàn.");return
        if self.states.get(key[0])!="device" or not self.lifecycle.can_stop(key):
            self.status.set("Chưa cấp phép, mất kết nối hoặc app được bảo vệ.");return
        serial,pkg=key
        if not messagebox.askyesno("Dừng hoàn toàn",f"Dừng {pkg} trên điện thoại? Force Stop ảnh hưởng mọi cửa sổ/dịch vụ của package, có thể mất dữ liệu chưa lưu và thông báo. Chỉ xác nhận nếu đã lưu và không dùng app trên điện thoại.",parent=parent or self):return
        # No delayed or reconnect stop. Fresh guard inside worker checks user, system and device.
        if self.states.get(serial)!="device" or key in self.processes or not self.lifecycle.can_stop(key):return
        def work():return stop_package(run,self.adb,serial,pkg)
        def done(data):
            if self.states.get(serial)!="device":return
            self.lifecycle.observed(key,data,stopped=True)
            self.status.set(pkg+(" · vẫn thấy PID khớp; kiểm tra lại" if data["pids"] else " · Force Stop đã chạy; không thấy PID khớp"))
        self.submit(work,done)

    def window_action(self,key,action,layout="Giữa"):
        if self.exiting or self.busy:
            self.status.set("Đang có tác vụ khác; thử lại.");return
        if key[0]!=self.serial.get() or key[1]=="audio-only" or key not in self.processes:
            self.status.set("Không có cửa sổ video phù hợp.");return
        process=self.processes[key][0]
        rect=target_rect(self.winfo_screenwidth(),self.winfo_screenheight(),layout) if action=="snap" else None
        def work():return operate(process,action,rect)
        self.submit(work,lambda result:self.status.set(result))

    def show_sessions(self):
        win=tk.Toplevel(self); win.title("Phiên đang chạy"); win.geometry("870x390")
        tree=ttk.Treeview(win,columns=("package","profile","size","fps"),show="headings",selectmode="browse")
        for col,label,width in (("package","Ứng dụng",280),("profile","Hiệu năng",120),("size","Kích thước",130),("fps","FPS giới hạn",90)):
            tree.heading(col,text=label); tree.column(col,width=width)
        tree.pack(fill="both",expand=True,padx=12,pady=8)
        keys={}
        def refresh_tree():
            tree.delete(*tree.get_children()); keys.clear()
            for key in self.processes:
                if key[0]!=self.serial.get(): continue
                config=self.session_configs.get(key,("—","—","—"))
                item=tree.insert("","end",values=(app_title(self.catalog,key[1]),*config)); keys[item]=key
        def close_selected():
            s=tree.selection()
            if not s or s[0] not in keys: return
            key=keys[s[0]]
            self.request_close_stream(key,parent=win)
            win.after(500,refresh_tree)
        def selected_action(action,layout="Giữa"):
            s=tree.selection()
            if s and s[0] in keys:self.window_action(keys[s[0]],action,layout)
        row=ttk.Frame(win); row.pack(fill="x",padx=12,pady=8)
        for label,action,layout in (("Đưa lên trước","focus","Giữa"),("Thu nhỏ","minimize","Giữa"),("Nửa trái","snap","Nửa trái"),("Nửa phải","snap","Nửa phải"),("Giữa","snap","Giữa")):
            ttk.Button(row,text=label,command=lambda a=action,l=layout:selected_action(a,l)).pack(side="left",padx=2)
        ttk.Button(row,text="Làm mới",command=refresh_tree).pack(side="left")
        ttk.Button(row,text="Đóng phiên đã chọn",command=close_selected).pack(side="right")
        refresh_tree()

    def measure_resources(self):
        serial=self.serial.get()
        if self.busy or not self.adb or self.states.get(serial)!="device": return
        snapshot=[(k[1],self.session_configs.get(k)) for k in self.processes if k[0]==serial]
        def work():
            lines=["DroidDesk performance snapshot (read-only)",f"Sessions: {snapshot}"]
            for title,args in (("Memory",["cat","/proc/meminfo"]),("CPU / process snapshot",["top","-b","-n","1","-m","12"]),("Thermal status",["dumpsys","thermalservice"])):
                try: lines.extend(["",title,run([self.adb,"-s",serial,"shell",*args],timeout=8)[:6000]])
                except Exception as exc: lines.extend([title,"Unavailable: "+str(exc)])
            return "\n".join(lines)
        def done(report):
            win=tk.Toplevel(self); win.title("Hiệu năng thiết bị"); win.geometry("760x500")
            body=tk.Text(win,wrap="word"); body.pack(fill="both",expand=True,padx=12,pady=8)
            body.insert("1.0",report); body.configure(state="disabled")
            ttk.Button(win,text="Sao chép",command=lambda:(win.clipboard_clear(),win.clipboard_append(report))).pack(pady=8)
        self.submit(work,done)

    def poll_bridge(self):
        self.update_window_stats()
        if self.exiting:return
        self.check_wm_helpers()
        if not self.busy and self.pending_children:
            serial,package,flags=self.pending_children[0]
            if serial not in self.bridges or self.states.get(serial)!="device":
                self.pending_children.pop(0)
            elif time.monotonic()-self.last_start.get(serial,0)>=1.2:
                self.pending_children.pop(0)
                mode=self.performance.get()
                if (serial,package) not in self.processes and not any(k[0]==serial for k in self.ultra_sessions) and video_count(self.processes,serial)<PERFORMANCE[mode]["limit"]:
                    active=video_count(self.processes,serial)
                    try:
                        mode,note=admission(mode,False,active,self.sensor_samples.get(serial,{}) if self.adaptive.get() else {},self.adaptive.get())
                        if active>=PERFORMANCE[mode]["limit"]:raise ValueError("Giới hạn phiên thích ứng.")
                        cmd=child_command(self.scrcpy,serial,package,flags,self.winfo_screenwidth(),self.winfo_screenheight(),len(self.processes),mode)
                        cmd.extend(decoder_args(flags,self.decoder.get(),platform.system()))
                        size,fps,_=session_budget(mode,"app")
                        self.start_window((serial,package),cmd,config=(mode,size,fps))
                        if note:self.status.set(note)
                    except ValueError as e:
                        self.error_text.set(package+" · "+str(e));self.status.set(str(e))
                else: self.status.set("Đã đạt giới hạn phiên hoặc ứng dụng đã mở.")
        if not self.busy and self.bridges:
            serials=list(self.bridges)
            serial=serials[self.bridge_cursor % len(serials)]
            self.bridge_cursor+=1
            token,flags,seen=self.bridges[serial]
            def work():
                return run(bridge_command(self.adb,serial,token),timeout=5)
            def done(output):
                if serial not in self.bridges or self.bridges[serial][0]!=token:
                    return
                if (serial,DESKTOP_PACKAGE) not in self.processes:
                    self.bridges.pop(serial,None); return
                for request,package in bridge_requests(output,token):
                    if request in seen: continue
                    seen.add(request)
                    if package==CLOSE_REQUEST:
                        # Người dùng bấm "Ngắt kết nối" trên điện thoại.
                        self.closed_by_phone.add(serial);self.terminate_owned((serial,DESKTOP_PACKAGE),"user");break
                    if package==FILES_REQUEST:
                        if self.serial.get()==serial: self.open_native_files()
                        continue
                    level=desktop_quality.from_request(package)
                    if level:
                        self.set_desktop_level(level,serial);continue
                    if package==desktop_quality.FREEFORM_REQUEST:
                        self.enable_freeform(serial);continue
                    # Ứng dụng mở ngay bên trong Desktop Android; không tạo cửa sổ riêng trên máy tính.
                    continue
                    key=(serial,package)
                    if key in self.processes:
                        self.status.set("Cửa sổ đã mở: "+package)
                        if self.serial.get()==serial and not self.busy:self.window_action(key,"focus")
                        continue
                    if any(p[:2]==key for p in self.pending_children): continue
                    if video_count(self.processes,serial)+sum(p[0]==serial for p in self.pending_children)>=PERFORMANCE[self.performance.get()]["limit"]:
                        self.status.set("Đã đạt giới hạn hiệu năng. Đóng một cửa sổ trước."); continue
                    self.pending_children.append((serial,package,flags))
            self.submit(work,done,quiet=True)
        self.after(1100,self.poll_bridge)

    def monitor_resources(self):
        if self.exiting:return
        serial=self.serial.get()
        if self.adaptive.get() and not self.busy and self.states.get(serial)=="device" and video_count(self.processes,serial)>0:
            self.sample_resources(quiet=True)
        self.after(25000,self.monitor_resources)

    def sample_resources(self,quiet=False):
        serial=self.serial.get()
        if self.busy or not self.adb or self.states.get(serial)!="device":return
        def done(data):
            if self.states.get(serial)!="device":return
            self.sensor_samples[serial]=data
            if self.serial.get()==serial:self.sensor_label.set(describe(data))
            try:
                _,note=admission(self.performance.get(),False,video_count(self.processes,serial),data,True)
                if note and not quiet:self.status.set(note+" Áp dụng khi mở phiên mới.")
            except ValueError as e:self.status.set(str(e)+" Hãy đóng bớt phiên; không tự dừng app.")
        self.submit(lambda:snapshot(run,self.adb,serial),done,quiet=quiet)

    def choose_lab(self):
        folder=filedialog.askdirectory(parent=self,title="Chọn thư mục Lab riêng đã giải nén")
        if folder:
            self.lab_folder=folder
            self.status.set("Đã chọn thư mục Lab; sẽ kiểm tra phiên bản trước khi chạy.")

    def launch_lab(self):
        serial=self.serial.get()
        if self.busy or self.exiting or self.states.get(serial)!="device" or not self.lab_folder:
            self.status.set("Kết nối thiết bị, chọn thư mục Lab và chờ tác vụ hiện tại.");return
        if any(k[0]==serial for k in self.processes):
            self.status.set("Đóng mọi phiên trên thiết bị trước khi thử Lab.");return
        pkg=simpledialog.askstring("Ứng dụng thử nghiệm","Nhập package ID ứng dụng đã đồng bộ (không chứa dữ liệu chưa lưu):",parent=self)
        if not pkg:return
        if pkg not in self.packages or not PACKAGE.fullmatch(pkg) or pkg==DESKTOP_PACKAGE:
            self.status.set("Package không có trong danh sách app phù hợp.");return
        if not messagebox.askyesno("Experimental Engine","Chỉ dùng bộ Lab từ GitHub Actions của DroidDesk. Có thể mất trạng thái app hoặc treo. Không tự khởi chạy lại. Tiếp tục?",parent=self):return
        folder=self.lab_folder;suspend=self.lab_suspend.get();adaptive=self.lab_adaptive.get()
        def work():
            sample=snapshot(run,self.adb,serial)
            admission("Cân bằng",True,0,sample,True)
            exe,server=validate_lab(folder,run)
            env=clean_engine_env(self.adb)
            env["SCRCPY_SERVER_PATH"]=server
            env["DROIDDESK_LAB_SUSPEND"]="1" if suspend else "0"
            env["DROIDDESK_LAB_ADAPTIVE"]="1" if adaptive else "0"
            return lab_args(exe,serial,pkg),env
        def done(result):
            if self.serial.get()!=serial or self.states.get(serial)!="device" or any(k[0]==serial for k in self.processes):return
            cmd,env=result;key=(serial,pkg)
            self.start_window(key,cmd,config=("Lab experimental","720x1280/240",30),engine_env=env)
            if key in self.processes:
                self.lab_sessions.add(key);self.ultra_sessions.add(key)
                self.lifecycle.allowed.discard(key)
                self.status.set("Lab đang thử nghiệm; đóng cửa sổ để trở về engine chính thức.")
        self.submit(work,done)

    def export_ultra_report(self):
        serial=self.serial.get();rows=[]
        for key,(proc,log) in self.processes.items():
            if key[0]!=serial:continue
            try:tail=read_log_tail(log)
            except OSError:tail=None
            rows.append(session_report(key,self.session_configs.get(key,("—","—","—")),tail,"lab" if key in self.lab_sessions else "official"))
        dest=filedialog.asksaveasfilename(parent=self,defaultextension=".json",filetypes=[("JSON","*.json")])
        if not dest:return
        try:
            Path(dest).write_text(json.dumps({"version":APP_VERSION,"sessions":rows,"sensors":self.sensor_samples.get(serial,{})},ensure_ascii=False,indent=2),encoding="utf-8")
            self.status.set("Đã xuất báo cáo cục bộ (không chứa serial hoặc raw log).")
        except OSError as exc:self.status.set(str(exc))

    def show_quality(self):
        if self.quality_window is not None and self.quality_window.win.winfo_exists():
            self.quality_window.win.lift();self.quality_window.refresh()
        else:self.quality_window=QualityWindow(self)
        self.sensor_label.set(describe(self.sensor_samples.get(self.serial.get(),{})))

    def toggle_audio_only(self):
        serial=self.serial.get();key=(serial,"audio-only")
        if self.exiting or self.states.get(serial)!="device":return
        if any(k[0]==serial for k in self.lab_sessions):
            self.audio_status.set("Đóng Lab trước khi kết nối âm thanh.");return
        if key in self.processes:
            self.terminate_owned(key,"user")
        if audio_requested(self.audio_mode.get()):
            if video_count(self.processes,serial)>0:
                self.audio_pending.add(serial)
                self.audio_status.set("Đang yêu cầu kết nối lại âm thanh…")
            else:self.audio_status.set("Mở Desktop Android trước.")
        else:
            self.audio_pending.discard(serial)
            self.audio_status.set("Âm thanh phát trên điện thoại.")

    def audio_may_start(self,serial):
        """Phiên tiếng chép đè tệp máy chủ scrcpy mà phiên hình đang nạp. Chờ Desktop hiện hình rồi mới mở tiếng."""
        return (serial,DESKTOP_PACKAGE) not in self.processes or getattr(self.dashboard,"hidden",True)

    def log_engine(self,serial,code,details):
        """Ghi lý do DroidDesk Engine thoát sớm vào logs/engine.log để tra sau."""
        log=window_helper.open_log(window_helper.log_path().with_name("engine.log"),serial)
        if log is None:return
        try:log.write((f"exit {code}\n"+"\n".join(details[-25:])+"\n").encode("utf-8"))
        finally:log.close()

    def start_desktop_audio(self,serial):
        key=(serial,"audio-only")
        if self.busy or self.exiting or self.states.get(serial)!="device" or key in self.processes:return
        duplicate=self.audio_mode.get()==AUDIO_MODES[2]
        codec=self.codec.get();buffer=int(self.audio_buffer.get())
        def work():
            flags=self.flags_cache.get(self.scrcpy)
            if flags is None:
                flags=run([self.scrcpy,"--help"]);self.flags_cache[self.scrcpy]=flags
            api=int(run([self.adb,"-s",serial,"shell","getprop","ro.build.version.sdk"]).strip())
            audio_api_ok(api,duplicate)
            return audio_command(self.scrcpy,serial,flags,codec,buffer,duplicate)
        def done(cmd):
            if self.serial.get()==serial and self.states.get(serial)=="device" and audio_requested(self.audio_mode.get()) and video_count(self.processes,serial)>0 and not audio_state(self.audio_owners,serial):
                if (duplicate,codec,buffer)!=(self.audio_mode.get()==AUDIO_MODES[2],self.codec.get(),int(self.audio_buffer.get())):
                    self.audio_status.set("Cấu hình đã thay đổi · nhấn Kết nối lại âm thanh.")
                    return
                self.start_window(key,cmd,audio_owner=True,config=("Audio output","Không video","—"))
                self.audio_status.set("Đã yêu cầu âm thanh PC · kiểm tra bằng phát video" if key in self.processes else "Không khởi động được âm thanh")
        self.submit(work,done,quiet=True,on_error=lambda error:self.audio_status.set("Lỗi âm thanh: "+error))

    def probe_caps(self):
        serial=self.serial.get()
        if self.busy or self.states.get(serial)!="device":return
        if video_count(self.processes,serial)>0:
            self.status.set("Đóng các luồng Android trước khi đọc năng lực.");return
        self.encoder_caps.pop(serial,None)
        def done(rows):
            if self.states.get(serial)!="device":return
            self.encoder_caps[serial]=rows
            self.status.set(f"{len(rows)} encoder phần cứng báo cáo. Không phải benchmark.")
            if self.quality_window is not None:self.quality_window.refresh()
        self.submit(lambda:fetch_caps(run,self.adb,serial),done)

    def show_fps(self):
        # The reader maintains a bounded tail on every host platform.
        lines=[]
        for key,(proc,log) in self.processes.items():
            if key[0]!=self.serial.get():continue
            try:
                content=read_log_tail(log)
                result=fps_summary(content)
                lines.append(key[1]+": "+str(result) if result else key[1]+": chưa có mẫu FPS.")
            except OSError:lines.append(key[1]+": không đọc được log.")
        messagebox.showinfo("FPS báo cáo từ DroidDesk Engine","\n".join(lines) or "Chưa có phiên.",parent=self)

    def encoder_report(self):
        serial=self.serial.get()
        if self.busy or self.states.get(serial)!="device" or not self.scrcpy:return
        if any(k[0]==serial for k in self.processes):
            self.status.set("Đóng phiên đang chạy trước khi kiểm tra encoder.");return
        def work():return run([self.scrcpy,"--serial="+serial,"--list-encoders"],timeout=25)
        def done(out):
            win=tk.Toplevel(self);win.title("Encoder · danh sách báo cáo");win.geometry("680x460")
            ttk.Label(win,text="Danh sách encoder không chứng minh 4K/60 FPS.",wraplength=620).pack(pady=8)
            body=tk.Text(win,wrap="word");body.pack(fill="both",expand=True,padx=10,pady=8)
            body.insert("1.0",out);body.configure(state="disabled")
        self.submit(work,done)

    def diagnose_usb(self):
        if self.busy: return
        adb, scrcpy = self.adb, self.scrcpy
        def work():
            lines = ["DroidDesk USB diagnostics", f"Host: {platform.system()} {platform.machine()} {platform.release()}"]
            for name, path in (("ADB",adb),("DroidDesk Engine",scrcpy)):
                lines.append(f"{name}: {path or 'not found'}")
                if path:
                    lines.append("Executable: "+str(os.access(path,os.X_OK)))
            def collect(title, cmd, timeout=12):
                lines.append("\n--- "+title+" ---")
                try: lines.append(run(cmd,timeout=timeout).strip() or "(empty)")
                except Exception as exc: lines.append("ERROR: "+str(exc))
            if adb:
                collect("ADB version",[adb,"version"])
                collect("ADB devices",[adb,"devices","-l"])
            if scrcpy: collect("scrcpy version",[scrcpy,"--version"])
            if sys.platform=="darwin":
                # USB inventory is local. No upload or automated device authorization.
                collect("macOS USB inventory",["/usr/sbin/system_profiler","SPUSBDataType"],20)
            elif os.name=="nt":
                collect("Windows USB / Android devices",["powershell.exe","-NoProfile","-Command","Get-PnpDevice -PresentOnly | Where-Object { $_.Class -in 'USB','AndroidUsbDeviceClass','WPD' -or $_.FriendlyName -match 'ADB|Android|Xiaomi|Redmi' } | Format-Table Status,Class,FriendlyName -AutoSize"],20)
            lines.append("\nIf USB hardware is visible but ADB is empty, unlock phone, enable USB debugging, reconnect and approve the fingerprint. If USB hardware is absent, try a direct data cable or another port. On macOS, no OEM ADB driver is usually required.")
            return "\n".join(lines)
        def done(report):
            win=tk.Toplevel(self); win.title("Chẩn đoán USB / ADB"); win.geometry("760x500")
            ttk.Label(win,text="Báo cáo cục bộ — có thể chứa tên thiết bị, serial hoặc đường dẫn cá nhân.",wraplength=720).pack(padx=12,pady=8)
            body=tk.Text(win,wrap="word"); body.pack(fill="both",expand=True,padx=12,pady=4)
            body.insert("1.0",report); body.configure(state="disabled")
            def copy_report():
                win.clipboard_clear(); win.clipboard_append(report)
            ttk.Button(win,text="Sao chép báo cáo",command=copy_report).pack(pady=8)
            self.status.set("Đã tạo báo cáo USB / ADB cục bộ.")
        self.submit(work,done)

    def restart_adb(self):
        if self.busy or not self.adb: return
        if self.processes:
            self.status.set("Đóng tất cả cửa sổ Android do Connect mở trước khi khởi động lại ADB."); return
        if not messagebox.askyesno("Khởi động lại ADB","Thao tác này có thể ngắt Android Studio hoặc các phiên ADB khác trên máy. Tiếp tục?",parent=self):
            return
        def work():
            run([self.adb,"kill-server"])
            run([self.adb,"start-server"])
            return run([self.adb,"devices","-l"])
        def done(output):
            self.status.set("ADB đã khởi động lại. "+connection_summary(device_states(output)))
            self.refresh()
        self.submit(work,done)

    def auto_refresh(self):
        if self.exiting:return
        if not self.busy and refresh_due(time.monotonic(),self.refreshed_at,bool(self.processes)):
            self.refresh(quiet=True)
        self.after(500, self.auto_refresh)

    def refresh(self, quiet=False):
        self.refreshed_at=time.monotonic()
        if not self.adb or not self.scrcpy:
            self.adb, self.scrcpy = find_tools()
        if not self.adb or not self.scrcpy:
            self.connection.set("Thiếu ADB hoặc DroidDesk Engine. Cài lại DroidDesk.")
            return
        waiting=set(self.unlock_wait);known=self.serial.get();in_desktop={k[0] for k in self.processes if k[1]==DESKTOP_PACKAGE}
        def work():
            listing=run([self.adb,"devices","-l"]);states=device_states(listing)
            ready=[s for s,v in states.items() if v=="device"]
            serial=known if known in ready else ready[0] if len(ready)==1 else ""
            prefs={}
            if serial and serial not in in_desktop:
                # Chưa cài ứng dụng hoặc bản cũ: không có câu trả lời, dùng mặc định.
                try:reply=hello_reply(run(hello_command(self.adb,serial,platform.node()),timeout=6))
                except (RuntimeError,TimeoutError,OSError):reply=None
                if reply:prefs[serial]=reply
            unlocked=bool(serial and serial in waiting and not keyguard_showing(run(keyguard_command(self.adb,serial))))
            return states,device_models(listing),prefs,serial if unlocked else ""
        def done(result):
            states,self.device_models,prefs,unlocked = result
            for serial,reply in prefs.items():
                if (self.phone_prefs.get(serial) or {}).get("open"):reply["open"]=True   # yêu cầu mở chưa kịp xử lý thì giữ lại
            self.phone_prefs = prefs
            changed = states != self.states
            lost={s for s,v in self.states.items() if v=="device" and states.get(s)!="device"}
            self.states = states
            for key,record in self.lifecycle.records.items():
                if record["state"]=="disconnected" and states.get(key[0])=="device" and key not in self.processes:
                    self.inspect_queue.setdefault(key,False)
            left=getattr(self.dashboard,"devices_left",None)
            if lost and left:left(lost)   # báo ngay, không để giao diện tự dò: cắm lại quá nhanh sẽ bị lỡ
            for serial in lost:
                self.unlock_wait.discard(serial)
                self.audio_pending.discard(serial)
                self.sensor_samples.pop(serial,None)
                self.encoder_caps.pop(serial,None)
                self.lifecycle.disconnect(serial)
                self.bridges.pop(serial,None)
                self.pending_children=[p for p in self.pending_children if p[0]!=serial]
                self.inspect_queue={k:v for k,v in self.inspect_queue.items() if k[0]!=serial}
                for key in list(self.processes):
                    if key[0]==serial:self.terminate_owned(key,"disconnect")
            items = [s for s, state in states.items() if state == "device"]
            old = self.serial.get()
            self.devices["values"] = items
            if old not in items:
                self.serial.set(items[0] if len(items)==1 else "")
            self.connection.set(connection_summary(states))
            self.sensor_label.set(describe(self.sensor_samples.get(self.serial.get(),{})))
            if old != self.serial.get():
                self.device_changed()
            elif self.loaded_serial != self.serial.get():
                self.packages = []
                self.catalog={}
                self.filter_apps()
                self.loaded_serial = None
                if self.serial.get():
                    self.refresh_apps()
            if changed or not quiet:
                if "unauthorized" in states.values():
                    self.status.set("Mở khóa điện thoại và xác nhận quyền USB debugging.")
                elif not items:
                    self.status.set("Chưa có thiết bị được cấp quyền. Kiểm tra cáp dữ liệu và USB debugging.")
                else:
                    self.status.set("Thiết bị sẵn sàng. Chọn Mở Desktop Android.")
            if unlocked and unlocked in self.unlock_wait:
                self.unlock_wait.discard(unlocked)
                if unlocked==self.serial.get():self.dashboard.manual_open()
        self.submit(work, done, quiet=quiet)

    def pair_wifi(self):
        if self.busy or not self.adb: return
        address = simpledialog.askstring("Wi-Fi pairing", "Phone → Wireless debugging → Pair with code: IP:pairing port", parent=self)
        if not address: return
        code = simpledialog.askstring("Pairing code", "Six-digit code displayed on phone", parent=self, show="*")
        if not code: return
        try:
            cmd = pair_command(self.adb, address, code)
        except ValueError as exc:
            self.status.set(str(exc)); return
        def work():
            output = run(cmd, input_text=code+"\n")
            if "Successfully paired" not in output:
                raise RuntimeError("Pairing not confirmed. Check the phone and pairing port.")
            return "Pairing confirmed. Use Connect Wi-Fi with the separate debugging port."
        self.submit(work, self.status.set)

    def connect_wifi(self):
        if self.busy or not self.adb: return
        address = simpledialog.askstring("Wi-Fi connection", "Phone → Wireless debugging: IP address & debugging port (not pairing port)", parent=self)
        if not address: return
        try:
            address = endpoint(address)
        except ValueError as exc:
            self.status.set(str(exc)); return
        self.submit(lambda: run([self.adb,"connect",address]), lambda out: (self.status.set(out.strip()), self.refresh(quiet=True)))

    def test_connection(self):
        serial = self.serial.get()
        if not serial or not self.adb or not self.scrcpy:
            self.status.set("Authorize and select an Android phone first."); return
        def work():
            state = run([self.adb,"-s",serial,"get-state"]).strip()
            model = run([self.adb,"-s",serial,"shell","getprop","ro.product.model"]).strip()
            sdk = run([self.adb,"-s",serial,"shell","getprop","ro.build.version.sdk"]).strip()
            flags = run([self.scrcpy,"--help"])
            if state != "device": raise RuntimeError("Device is no longer authorized.")
            supported = all(f in flags for f in ("--new-display","--start-app"))
            return f"ADB authorized · {model} · Android API {sdk} · virtual display CLI: {'available' if supported else 'missing'}. Physical window not verified; use Test app window."
        self.submit(work, self.status.set)

    def test_window(self):
        serial = self.serial.get()
        if self.busy or not serial or not self.scrcpy: return
        self.launch_session("com.android.settings", PROFILES[self.profile.get()], test=True)

    def device_changed(self):
        if self.finder_window is not None and self.finder_window.alive():self.finder_window.close()
        self.user_launches.clear();self.error_text.set("");self.audio_status.set("Âm thanh PC: "+("đang có phiên" if audio_state(self.audio_owners,self.serial.get()) else "chưa kết nối"))
        self.sensor_label.set(describe(self.sensor_samples.get(self.serial.get(),{})))
        self.packages = []
        self.catalog={}
        self.loaded_serial = None
        self.filter_apps()
        self.update_window_stats()
        self.refresh_apps()

    def refresh_apps(self):
        if not hasattr(self.dashboard,"catalog_view"):
            # Giao diện một cửa sổ không hiện danh sách ứng dụng trên máy tính: đọc ~80 biểu tượng mất 4 giây, bỏ để vào Desktop ngay.
            self.loaded_serial=self.serial.get() or None;return
        serial=self.serial.get()
        if not serial or not self.adb:return
        def work():
            try:
                catalog=fetch_catalog(run,self.adb,serial)
                if catalog:return sorted(catalog),catalog,None
            except Exception as exc:
                catalog_error=str(exc)[:200]
            else: catalog_error="Catalog trống"
            try:
                items=launcher_packages(run([self.adb,"-s",serial,"shell","cmd","package","query-activities","--brief","-a","android.intent.action.MAIN","-c","android.intent.category.LAUNCHER"]))
                if items:return items,{},catalog_error
            except Exception:pass
            return packages_from_output(run([self.adb,"-s",serial,"shell","pm","list","packages"])),{},catalog_error
        def done(result):
            if serial!=self.serial.get():return
            items,catalog,error=result
            self.loaded_serial=serial
            self.packages=items
            self.catalog=catalog
            self.filter_apps()
            count=sum(bool(a["icon"]) for a in catalog.values())
            self.status.set(f"{len(items)} ứng dụng · {count} icon Android thật" + (" · Chưa đọc được catalog icon; kiểm tra APK và đồng bộ lại" if error else ""))
        self.submit(work,done)

    def filter_apps(self):
        # The Control Center catalog updates on its UI tick; no separate PC workspace.
        pass

    def start_window(self, key, cmd, audio_owner=False, power_owner=False, config=None, engine_env=None):
        cmd=compatible_window_args(cmd)
        if key in self.processes:
            self.status.set("Phiên đã mở. Chọn Về Desktop hoặc Đưa lên trước.")
            return
        if len(self.processes)>=16:
            self.status.set("Đã đạt giới hạn 16 phiên trên máy tính.");return
        try:
            log = LogTail()
            process = subprocess.Popen(cmd, shell=False, env=engine_env if engine_env is not None else clean_engine_env(self.adb), cwd=str(Path(cmd[0]).resolve().parent), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}))
            try:log.attach(process.stdout)
            except (OSError,RuntimeError):
                process.kill();process.wait(timeout=5);process.stdout.close();log.close()
                raise OSError("Không khởi tạo được bộ đọc log.")
            self.processes[key] = (process, log)
            self.started_at[key]=time.monotonic()
            self.launch_errors.pop(key,None)
            self.error_text.set("")
            self.lifecycle.started(key)
            self.inspect_queue.pop(key,None)
            self.last_start[key[0]]=time.monotonic()
            self.session_configs[key]=config or ("—","—","—")
            self.update_window_stats()
            if audio_owner: self.audio_owners.add(key)
            if power_owner: self.power_owners.add(key)
            self.status.set("Đã yêu cầu mở "+key[1]+". Kiểm tra hình ảnh và âm thanh thực tế; Alt+O / Alt+Shift+O.")
        except OSError as exc:
            self.launch_errors[key]=str(exc)
            self.error_text.set(key[1]+" · "+str(exc))
            self.status.set(str(exc))

    def launch_session(self, package=None, resolution=None, test=False):
        serial = self.serial.get()
        if self.exiting or not serial or self.states.get(serial)!="device" or not self.scrcpy:
            self.status.set("Chọn điện thoại đã cấp quyền; nếu đang quét hãy thử lại."); return
        if self.busy:
            if self.user_launches.put(serial,package,resolution,test):self.status.set("Đã xếp yêu cầu mở; đợi tác vụ ADB hiện tại.")
            else:self.status.set("Hàng đợi mở app đã đầy.")
            return
        key=(serial,package or "phone")
        if key in self.processes:
            self.window_action(key,"focus");return
        perf_mode=self.performance.get()
        if any(k[0]==serial for k in self.ultra_sessions):
            self.status.set("Đóng phiên Ultra trước khi mở app khác.");return
        ultra=self.ultra_mode.get() if package and package!=DESKTOP_PACKAGE and not test else "Tắt"
        vcodec=self.video_codec.get() if ultra!="Tắt" else "h264"
        buffer=int(self.video_buffer.get()) if ultra!="Tắt" else 0
        measure=self.measure_fps.get()
        if ultra!="Tắt" and video_count(self.processes,serial)>0:
            self.status.set("Ultra chỉ hỗ trợ một phiên. Đóng các cửa sổ Android trước.");return
        active=video_count(self.processes,serial)
        if active>=PERFORMANCE[perf_mode]["limit"]:
            self.status.set("Đã đạt giới hạn phiên. Đóng một cửa sổ trước."); return
        role="desktop" if package==DESKTOP_PACKAGE else "manual"
        requested_resolution=resolution
        size,fps,bitrate=session_budget(perf_mode,role,resolution)
        if role=="desktop":
            # Desktop luôn ở chất lượng đã chọn (mặc định 4K, 60 FPS), không theo chế độ tiết kiệm.
            window=None
            if hasattr(self.dashboard,"content_rect"):
                k=screen_scale();window=tuple(round(v*k) for v in self.dashboard.content_rect()[2:])
            size,fps,bitrate=desktop_quality.budget(self.desktop_active.get(serial,self.desktop_level),window)
        encoder=None
        if ultra!="Tắt":
            try:size,fps,bitrate,encoder=plan(self.encoder_caps.get(serial,[]),ultra,vcodec,self.ultra_orientation.get()=="Dọc")
            except ValueError as e:self.status.set(str(e)+" Đọc năng lực encoder trong Performance Lab.");return
            if not messagebox.askyesno("Chế độ thử nghiệm",f"{size} · {fps} FPS · {vcodec}. Android mới chỉ khai báo hỗ trợ, có thể nóng hoặc giật. Mở một app để kiểm tra?",parent=self):return
        if package: resolution=size
        mode = self.audio_mode.get()
        audio = False
        duplicate = False
        # Existing whole-device audio owner serves later windows without another capture.
        first = active==0
        screen_off = not test and self.screen_off.get() and first
        keep_awake = not test and self.keep_awake.get() and first
        codec = self.codec.get()
        decoder=self.decoder.get()
        adaptive=self.adaptive.get()
        abuffer=int(self.audio_buffer.get())
        bridge_token = secrets.token_hex(16) if package==DESKTOP_PACKAGE else None
        extra={}
        desktop_place={}
        if package==DESKTOP_PACKAGE and hasattr(self.dashboard,"content_rect"):
            # Desktop mở đúng vị trí và cỡ của khung chờ: người dùng chỉ thấy một cửa sổ.
            desktop_place=desktop_geometry(*self.dashboard.content_rect(),scale=screen_scale())
        placement=launch_geometry(self.winfo_screenwidth(),self.winfo_screenheight(),len(self.processes),self.launch_layout.get())
        def make():
            sample=snapshot(run,self.adb,serial) if adaptive else {}
            effective,note=admission(perf_mode,ultra!="Tắt",active,sample,adaptive)
            if active>=PERFORMANCE[effective]["limit"]:raise ValueError("Đã đạt giới hạn phiên theo cấu hình thích ứng.")
            actual_size,actual_fps,actual_bitrate=(size,fps,bitrate) if ultra!="Tắt" or role=="desktop" else session_budget(effective,role,requested_resolution)
            flags=self.flags_cache.get(self.scrcpy)
            if flags is None:
                flags=run([self.scrcpy,"--help"])
                self.flags_cache[self.scrcpy]=flags
            sdk=run([self.adb,"-s",serial,"shell","getprop","ro.build.version.sdk"]).strip()
            api=int(sdk) if sdk.isdecimal() else 0
            if audio and api<30:
                raise ValueError("Chuyển âm thanh cần Android 11+. Chọn Điện thoại để mở.")
            if duplicate and api<33:
                raise ValueError("Phát cả hai cần Android 13+. Chọn Máy tính.")
            if package==DESKTOP_PACKAGE:
                self.open_stage=2;self.open_updating=False
                # Điện thoại chưa có hoặc có bản cũ hơn APK đi kèm: cài / cập nhật trước khi mở Desktop.
                bundle=phone_update.bundled()
                if bundle:
                    have=phone_update.installed_version(run([self.adb,"-s",serial,"shell","dumpsys","package",DESKTOP_PACKAGE]))
                    if phone_update.needs_update(have,bundle):
                        self.open_stage=3;self.open_updating=True
                        if not phone_update.verified(bundle):raise ValueError("Tệp DroidDesk.apk đi kèm bị hỏng. Cài lại DroidDesk trên máy tính.")
                        try:out=run(phone_update.install_command(self.adb,serial,bundle),timeout=180)
                        except (RuntimeError,TimeoutError) as exc:out=str(exc)
                        ok,message=phone_update.install_result(out)
                        extra["update"]=message
                        if not ok and have is None:raise ValueError(message)
                pm_path=run([self.adb,"-s",serial,"shell","pm","path",DESKTOP_PACKAGE])
                if not pm_path.strip().startswith("package:"):
                    raise ValueError("Cài DroidDesk Android v0.9+ trước khi mở Desktop.")
                info=run([self.adb,"-s",serial,"shell","dumpsys","package",DESKTOP_PACKAGE])
                match=re.search(r"\bversionCode=(\d+)",info)
                if not match or int(match[1])<9: raise ValueError("Cần DroidDesk Android v0.9+ để mở cửa sổ riêng.")
                self.open_stage=4
                run(bridge_command(self.adb,serial,bridge_token,True))
                # Bộ điều khiển cửa sổ (APK 0.22+): thanh tiêu đề kéo / thu nhỏ / đóng cho cửa sổ ứng dụng.
                if int(match[1])>=22:
                    apk=window_helper.apk_path(pm_path)
                    uid=window_helper.app_uid(run([self.adb,"-s",serial,"shell","pm","list","packages","-U",DESKTOP_PACKAGE]))
                    if apk and uid:
                        extra["wm"]=window_helper.helper_command(self.adb,serial,apk,uid)
                        # Người dùng đã đồng ý bật đa nhiệm thì cấp luôn quyền vẽ thanh tiêu đề (bản 0.21 chưa cấp).
                        if run([self.adb,"-s",serial,"shell","settings","get","global","enable_freeform_support"]).strip()=="1":
                            run(window_helper.overlay_command(self.adb,serial),timeout=8)
            opts=dict(audio=audio,duplicate=duplicate,screen_off=screen_off,keep_awake=keep_awake,codec=codec,power_on=first or "--no-power-on" not in flags)
            cmd=app_command(self.scrcpy,serial,package,actual_size,flags,**opts) if package else mirror_command(self.scrcpy,serial,flags,**opts)
            cmd.extend(performance_options(flags,actual_fps,actual_bitrate))
            cmd.extend(decoder_args(flags,decoder,platform.system()))
            if audio:cmd=[a if not a.startswith("--audio-buffer=") else "--audio-buffer="+str(abuffer) for a in cmd]
            if ultra!="Tắt":
                if not all(f in flags for f in ("--max-fps","--video-bit-rate","--video-codec","--video-encoder")):raise ValueError("DroidDesk Engine thiếu tùy chọn Ultra.")
                cmd=[a for a in cmd if not a.startswith(("--video-codec=","--video-buffer=")) and a!="--flex-display"]
                cmd.extend(extra_flags(flags,vcodec,buffer,encoder,measure))
                if "--no-downsize-on-error" in flags:cmd.append("--no-downsize-on-error")
            elif measure and "--print-fps" in flags:cmd.append("--print-fps")
            if package and package!=DESKTOP_PACKAGE:
                cmd=[arg for arg in cmd if arg!="--no-vd-destroy-content"]
                cmd.extend(f"{flag}={value}" for flag,value in placement.items() if flag in flags)
            if package==DESKTOP_PACKAGE:
                miui=bool(run([self.adb,"-s",serial,"shell","getprop","ro.miui.ui.version.name"]).strip())
                if miui and keyguard_showing(run(keyguard_command(self.adb,serial))):raise RuntimeError(PHONE_LOCKED)
                cmd=close_apps_with_display(cmd,miui)
                cmd.extend(f"{flag}={value}" for flag,value in desktop_place.items() if flag in flags)
                self.open_stage=5
            if not package and "--max-size" in flags:
                cmd.append("--max-size="+str(max(map(int,actual_size.split("/")[0].split("x")))))
            return compatible_window_args(cmd),flags,actual_size,actual_fps,effective,sample,note
        def done(result):
            cmd,flags,actual_size,actual_fps,effective,sample,note=result
            if self.serial.get()!=serial or self.states.get(serial)!="device":
                self.status.set("Thiết bị đã thay đổi; yêu cầu mở bị hủy."); return
            self.sensor_samples[serial]=sample
            self.sensor_label.set(describe(sample))
            self.start_window(key,cmd,audio,keep_awake,config=(ultra if ultra!="Tắt" else effective,actual_size,actual_fps))
            if note and key in self.processes:self.status.set(note+f" {actual_size} · {actual_fps} FPS giới hạn.")
            if ultra!="Tắt" and key in self.processes:self.ultra_sessions.add(key)
            if bridge_token and key in self.processes:
                self.bridges[serial]=(bridge_token,flags,set())
            if extra.get("wm") and key in self.processes:self.start_wm_helper(serial,extra["wm"])
            if extra.get("update"):
                self.status.set(extra["update"])
                if not extra["update"].startswith("Đã "):self.error_text.set(extra["update"])
            if not test and key in self.processes and audio_requested(mode) and not audio_state(self.audio_owners,serial):
                self.audio_pending.add(serial)
        def failed(error):
            if error==PHONE_LOCKED:
                self.unlock_wait.add(serial);self.open_stage=0;return   # refresh() dò mỗi 2 giây, mở khóa xong tự mở
            if self.serial.get()==serial:
                self.launch_errors[key]=error
                self.error_text.set(key[1]+" · "+error)
        self.submit(make,done,on_error=failed)

    def desktop_visible(self,process,age):
        """Cửa sổ Desktop đã hiện hình chưa (để ẩn khung chờ đúng lúc)."""
        return window_ready(process,age)

    def start_wm_helper(self,serial,cmd):
        self.stop_wm_helper(serial)
        # Nhật ký bộ điều khiển: %LOCALAPPDATA%\DroidDesk\logs\wm-helper.log (để biết vì sao không kéo được cửa sổ).
        log=window_helper.open_log(window_helper.log_path(),serial)
        sink=log if log is not None else subprocess.DEVNULL
        try:
            # stdin giữ mở: khi DroidDesk đóng ống này, bộ điều khiển trên điện thoại tự thoát.
            proc=subprocess.Popen(cmd,shell=False,stdin=subprocess.PIPE,stdout=sink,stderr=sink,env=clean_engine_env(self.adb),**({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}))
            proc.droiddesk_log=log
            self.wm_helpers[serial]=proc
        except OSError as exc:
            if log is not None:log.close()
            self.status.set("Không khởi động được bộ điều khiển cửa sổ: "+str(exc))

    def check_wm_helpers(self):
        """Bộ điều khiển cửa sổ thoát sớm (lỗi trên điện thoại): báo một lần, chỉ chỗ nhật ký."""
        for serial,proc in list(self.wm_helpers.items()):
            code=proc.poll()
            if code is None or getattr(proc,"droiddesk_reported",False):continue
            proc.droiddesk_reported=True
            if code==ADB_LOST:continue   # rút cáp: khung chờ đã báo mất kết nối, không báo thêm lỗi bộ điều khiển
            msg=f"Bộ điều khiển cửa sổ đã dừng (mã {code}). Nhật ký: {window_helper.log_path()}"
            self.status.set(msg);self.error_text.set(msg)

    def stop_wm_helper(self,serial):
        proc=self.wm_helpers.pop(serial,None)
        if proc is None:return
        try:
            if proc.stdin:proc.stdin.close()
        except OSError:pass
        if proc.poll() is None:
            try:proc.terminate();proc.wait(timeout=2)
            except (OSError,subprocess.TimeoutExpired):
                try:proc.kill()
                except OSError:pass
        log=getattr(proc,"droiddesk_log",None)
        if log is not None:
            try:log.close()
            except OSError:pass

    def open_native_files(self):
        if self.finder_window is None or not self.finder_window.alive():
            self.finder_window=FinderWindow(self)
        else:self.finder_window.show()

    def open_legacy_desktop(self):
        if self.performance.get()=="Mượt 60 FPS (thử)":
            if not messagebox.askyesno("Desktop Android","Chế độ 60 FPS thử nghiệm chỉ cho một luồng. Chuyển sang Cân bằng để Desktop và app có thể mở đồng thời?",parent=self):return
            self.performance.set("Cân bằng")
        self.launch_session(DESKTOP_PACKAGE,DESKTOP_SIZE)

    def open_catalog_package(self,package):
        # Only a launcher activity verified by the selected device's real catalog.
        serial=self.serial.get()
        if not can_open(package,serial,self.loaded_serial,self.states,self.catalog,self.packages,self.busy,DESKTOP_PACKAGE):
            self.status.set("Đồng bộ ứng dụng từ điện thoại và chọn một ứng dụng hợp lệ.");return
        key=(serial,package)
        if key in self.terminate_deadlines:
            self.status.set("Phiên đang đóng; thử lại sau khi kết thúc.");return
        self.launch_session(package,PROFILES[self.profile.get()])

    def relaunch_desktop(self,serial):
        self.desktop_restarting=False
        if self.exiting or self.serial.get()!=serial or self.states.get(serial)!="device":return
        if (serial,DESKTOP_PACKAGE) not in self.processes:self.open_legacy_desktop()

    def restart_desktop(self,serial):
        """Đóng Desktop đang chạy rồi mở lại (đổi độ phân giải, bật đa nhiệm). Không thoát DroidDesk."""
        key=(serial,DESKTOP_PACKAGE)
        self.desktop_restarting=True
        if key in self.processes and key not in self.terminate_deadlines:
            self.relaunch_serial=serial;self.terminate_owned(key,"restart")
        elif key not in self.processes:self.after(300,lambda:self.relaunch_desktop(serial))

    def set_desktop_level(self,label,serial=None):
        save_desktop_level(label);self.desktop_level=label
        serial=serial or self.serial.get();self.desktop_active.pop(serial,None)
        if (serial,DESKTOP_PACKAGE) in self.processes:self.restart_desktop(serial)

    def enable_freeform(self,serial):
        """Người dùng bấm "Bật đa nhiệm" trong Desktop: bật cửa sổ tự do qua ADB rồi mở lại Desktop."""
        def work():
            for cmd in desktop_quality.freeform_commands(self.adb,serial):run(cmd,timeout=8)
            return True
        def done(_):
            self.status.set("Đã bật đa nhiệm cửa sổ. Đang mở lại Desktop…");self.restart_desktop(serial)
        self.submit(work,done)

    def recover_desktop(self):
        key=(self.serial.get(),DESKTOP_PACKAGE)
        if key in self.terminate_deadlines:
            self.status.set("Desktop đang đóng. Mở lại sau khi phiên kết thúc.");return
        if key in self.processes:
            if self.processes[key][0].poll() is None:self.window_action(key,"focus")
            else:self.status.set("Phiên đã kết thúc; đang dọn dẹp. Chọn mở lại.")
        else:self.open_legacy_desktop()

    def mirror(self):
        self.launch_session()
 
    def close(self):
        if self.exiting:return
        if self.busy:
            self.status.set("Đang có tác vụ ADB. Thử thoát lại khi hoàn tất.");return
        if self.processes and not messagebox.askyesno("Thoát DroidDesk","Đóng tất cả phiên truyền do Connect mở? Lưu dữ liệu trước. Không tự Force Stop ứng dụng.",parent=self):return
        self.quit_now()

    def quit_now(self):
        """Thoát không hỏi lại: dùng khi người dùng đã tự đóng cửa sổ Desktop."""
        if self.exiting:return
        if self.busy:
            self.after(400,self.quit_now);return
        self.exiting=True
        self.pending_children.clear();self.audio_pending.clear();self.user_launches.clear();self.inspect_queue.clear();self.bridges.clear()
        for key in list(self.processes):self.terminate_owned(key,"exit")
        for serial in list(self.wm_helpers):self.stop_wm_helper(serial)
        self.finish_close()

    def finish_close(self):
        if self.processes:
            self.after(200,self.finish_close);return
        self.pool.shutdown(wait=False,cancel_futures=True)
        self.destroy()

def self_test():
    adb,scrcpy=find_tools()
    if not adb or not scrcpy:raise RuntimeError("Missing bundled tools")
    for exe,args in ((adb,["version"]),(scrcpy,["--version"])):
        subprocess.run([exe,*args],env=clean_engine_env(adb),cwd=str(Path(exe).parent),check=True,timeout=20)
    if not Path(scrcpy).with_name("scrcpy-server").is_file():raise RuntimeError("Missing official server")
    print("DroidDesk Connect "+APP_VERSION+" self-test OK")
def main():
    """Một bản chạy duy nhất. Mở lần hai chỉ đưa cửa sổ đang chạy lên trước."""
    from single_instance import SingleInstance
    from mxui_prefs import prefs_path
    single=SingleInstance(prefs_path().parent)
    if not single.acquire():
        single.request_show();return None
    app=Connect();app.single=single
    return app

if __name__ == "__main__":
    if "--self-test" in sys.argv:self_test()
    else:
        app=main()
        if app is not None:app.mainloop()
