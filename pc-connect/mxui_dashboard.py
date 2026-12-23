"""DroidDesk trên máy tính: một cửa sổ duy nhất, hiện thẳng Desktop C.

Khung chờ (shell_view) hiện ngay khi mở và tự đi qua các bước kết nối. Khi Desktop Android đã hiện hình
thì nó nằm đúng vị trí khung chờ và khung chờ ẩn đi; mất kết nối hay lỗi thì khung chờ quay lại tại chỗ.
"""
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from connect_theme import BG,configure_theme
from dashboard import Dashboard
from dashboard_model import connection_counts
from control_policy import session_alive
from mxui_palette import Palette
from mxui_prefs import save_mode,switch_message,load_auto_open,save_auto_open
from shell_model import Facts,build,fit
from shell_view import ShellView

BRANDING=Path(__file__).resolve().parent/"branding"
OPEN_GRACE=25.0      # giây chờ Desktop hiện hình trước khi coi là lỗi
LOST_SETTLE=5.0      # chờ adb xác nhận đã rút cáp; quá mức này mà máy vẫn còn thì cho mở lại
QUIT_AFTER=8.0       # Desktop đã chạy ít nhất chừng này rồi người dùng tự đóng: thoát luôn DroidDesk
# Thông báo trùng với nội dung đang hiện trong khung chờ: không nhắc lại.
QUIET=("Đang xử lý","Kết nối điện thoại Android","Mở khóa điện thoại","Chưa có thiết bị","Thiết bị sẵn sàng","Đã yêu cầu mở","Window closed")

class MxuiDashboard(Dashboard):
    def __init__(self,host,profiles,audio_modes,performance):
        self.host=host;self.profiles=profiles;self.audio_modes=audio_modes;self.performance_modes=performance
        self.device_controls=[];self.tool_controls=[];self.tick_id=None;self.anim_id=None
        self.compact=False;self.settings_win=None;self.palette=None
        self.auto_opened=set();self.auto_open=tk.BooleanVar(master=host,value=load_auto_open())
        self.clock=time.monotonic
        self.hidden=False;self.alive_since=None;self.open_requested_at=None
        self.lost=False;self.lost_at=0.0;self.lost_serial="";self.lost_gone=False;self.by_phone=False;self.last_status=host.status.get()
        self.connection_text=tk.StringVar(master=host,value="Đang kiểm tra thiết bị…")
        configure_theme(host);self.brand_icon(host);self.place_window()
        self.view=ShellView(host,self.act,(("DroidDesk",self.menu("set","sys",quit=True)),("Tệp",self.menu("file")),("Sửa",self.menu("edit")),
            ("Xem",self.menu("view")),("Đi",self.menu("conn")),("Cửa sổ",self.menu("main")),("Trợ giúp",self.menu("diag"))))
        for seq in ("<Control-k>","<Control-K>","<Command-k>","<Command-K>"):
            try:host.bind_all(seq,self.open_palette)
            except tk.TclError:pass
        host.bind("<F5>",lambda e:host.refresh())
        self.tick();self.animate()
    # --- cửa sổ ---
    def brand_icon(self,host):
        try:
            self.mark=tk.PhotoImage(master=host,file=str(BRANDING/"scrcpy.png"));host.iconphoto(True,self.mark)
        except tk.TclError:pass
    def place_window(self):
        h=self.host;sw,sh=h.winfo_screenwidth(),h.winfo_screenheight();w,ht=fit(sw,sh-48)
        try:
            h.minsize(min(1000,sw-60),min(640,sh-90));h.geometry(f"{w}x{ht}+{max(0,(sw-w)//2-8)}+{max(0,(sh-48-ht-32)//2)}")
        except tk.TclError:pass
    def content_rect(self):
        """Vùng nội dung của khung chờ trên màn hình; Desktop Android mở đúng vùng này."""
        h=self.host;h.update_idletasks()
        return h.winfo_rootx(),h.winfo_rooty(),h.winfo_width(),h.winfo_height()
    def hide_host(self):
        self.hidden=True
        try:self.host.withdraw()
        except tk.TclError:pass
    def reveal(self):
        self.hidden=False
        try:self.host.deiconify();self.host.lift();self.host.focus_force()
        except tk.TclError:pass
    def quit_app(self):
        h=self.host;(getattr(h,"quit_now",None) or h.close)()
    # --- hành động từ khung chờ ---
    def act(self,name):
        h=self.host
        if name in ("open","home","apps","files") and not self.connected():
            self.view.notify("Kết nối điện thoại trước đã.",time.monotonic());return
        {"refresh":h.refresh,"open":self.manual_open,"home":self.manual_open,"apps":self.manual_open,"settings":self.open_settings,
         "palette":self.open_palette,"files":h.open_native_files,"close":h.close,"minimize":h.iconify,"zoom":self.toggle_zoom}[name]()
    def connected(self):
        h=self.host;return h.states.get(h.serial.get())=="device"
    def toggle_zoom(self):
        try:self.host.state("normal" if self.host.state()=="zoomed" else "zoomed")
        except tk.TclError:pass
    def manual_open(self):
        self.request_open();self.host.recover_desktop()
    def request_open(self):
        self.open_requested_at=self.clock();self.lost=False;self.by_phone=False
        self.host.error_text.set("");self.host.open_stage=0
    # --- vòng đời Desktop ---
    def follow_desktop(self,serial,ready,alive,closing):
        now=self.clock();h=self.host;key=(serial,h.desktop_package)
        single=getattr(h,"single",None)
        if single is not None and single.consume_show():
            if alive and self.hidden:h.window_action(key,"focus")
            else:self.reveal()
        proc=h.processes.get(key)
        if not alive and proc is not None and not closing and proc[0].poll() is not None:return  # chờ Connect dọn xong phiên vừa thoát
        if alive:
            if self.alive_since is None:self.alive_since=now
            # Chỉ ẩn khung chờ khi Desktop đã hiện hình: không có lúc nào màn hình trống hay có hai cửa sổ.
            if not self.hidden and self.visible(proc[0],now-self.alive_since):
                self.open_requested_at=None;self.lost=False;self.hide_host()
            return
        if self.alive_since is not None:
            ran=now-self.alive_since;self.alive_since=None;seen=self.hidden
            if getattr(h,"desktop_restarting",False):
                self.open_requested_at=now;self.reveal();return
            self.open_requested_at=None
            code=getattr(h,"desktop_exit",0);phone=getattr(h,"closed_by_phone",set())
            if serial in phone:phone.discard(serial);self.by_phone=True
            elif seen and ready and not code and not closing and ran>=QUIT_AFTER:self.quit_app();return
            elif seen and (code or not ready) and not h.error_text.get():   # có lỗi cụ thể thì hiện lỗi, không nói là mất kết nối
                # Rút cáp: scrcpy thoát trước khi adb báo mất máy, nên dò lại ngay.
                self.lost=True;self.lost_at=now;self.lost_serial=serial;self.lost_gone=serial not in h.states;h.after(50,lambda:h.refresh(quiet=True))
            self.reveal();return
        if serial in getattr(h,"unlock_wait",()):self.open_requested_at=None   # chờ mở khóa không tính là lỗi
        if self.open_requested_at is not None and not h.busy and now-self.open_requested_at>=OPEN_GRACE:
            if not h.error_text.get():h.error_text.set("Điện thoại không trả lời kịp. Mở khóa màn hình rồi thử lại.")
        if self.open_requested_at is not None and h.error_text.get():self.open_requested_at=None
    def visible(self,process,age):
        check=getattr(self.host,"desktop_visible",None)
        return check(process,age) if check else True
    def maybe_auto_open(self,serial,ready,alive):
        """Mở Desktop đúng một lần cho mỗi lần cắm điện thoại. Bấm mở trên điện thoại thì mở ngay."""
        h=self.host;self.auto_opened&={s for s,v in h.states.items() if v=="device"}
        if not ready or alive or h.busy or h.terminate_deadlines:return
        phone=getattr(h,"phone_prefs",{}).get(serial) or {}
        asked=phone.pop("open",False)
        if asked or (self.auto_open.get() and phone.get("auto",True) and serial not in self.auto_opened):
            self.auto_opened.add(serial);self.request_open();h.recover_desktop()
    def facts(self,serial,closing):
        h=self.host;model=getattr(h,"device_models",{}).get(serial,"")
        level=getattr(h,"desktop_active",{}).get(serial) or getattr(h,"desktop_level","4K")
        return Facts(tools=bool(h.adb and h.scrcpy),states=dict(h.states),serial=serial,stage=getattr(h,"open_stage",0),
            opening=self.open_requested_at is not None or self.alive_since is not None,closing=closing,
            restarting=getattr(h,"desktop_restarting",False),lost=self.lost and (h.states.get(serial)!="device" or self.clock()-self.lost_at<LOST_SETTLE),by_phone=self.by_phone,error=h.error_text.get(),
            device_name=(model+"\nĐã kết nối · "+("Wi-Fi" if ":" in serial else "USB")) if model else "Điện thoại Android",
            level=level.split(" ·")[0],updating=getattr(h,"open_updating",False),locked=serial in getattr(h,"unlock_wait",()))
    def devices_left(self,serials):
        """Connect báo máy vừa rời đi: lần cắm sau được tự mở lại, kể cả khi máy quay lại giữa hai nhịp tick."""
        self.auto_opened-=set(serials)
        if self.lost_serial in serials:self.lost_gone=True
    def settle_lost(self):
        """Máy đã biến mất rồi có máy cắm lại (kể cả máy khác hoặc chưa cho phép USB): thôi báo mất kết nối."""
        if not self.lost:return
        states=self.host.states
        if self.lost_serial not in states:self.lost_gone=True
        if self.lost_gone and any(v in ("device","unauthorized") for v in states.values()):self.lost=False
    def tick(self):
        h=self.host
        if h.exiting:return
        self.settle_lost()
        serial=h.serial.get();ready=h.states.get(serial)=="device" and bool(h.adb and h.scrcpy)
        key=(serial,h.desktop_package);alive=session_alive(h.processes,key,h.terminate_deadlines)
        a,b,c=connection_counts(h.states)
        self.connection_text.set(f"{a} sẵn sàng  ·  {b} chờ cấp quyền  ·  {c} ngoại tuyến" if h.adb and h.scrcpy else "Thiếu ADB / DroidDesk Engine · cài lại DroidDesk")
        self.maybe_auto_open(serial,ready,alive)
        self.follow_desktop(serial,ready,alive,key in h.terminate_deadlines)
        if h.exiting:return
        self.view.show(build(self.facts(serial,key in h.terminate_deadlines)))
        status=h.status.get()
        if status!=self.last_status:
            self.last_status=status
            if not self.hidden and status and not status.startswith(QUIET) and status!=h.error_text.get():self.view.notify(status,time.monotonic())
        if self.tick_id is not None:h.after_cancel(self.tick_id)
        self.tick_id=h.after(250,self.tick)
    def animate(self):
        h=self.host
        if h.exiting:return
        if not self.hidden:self.view.animate(time.monotonic())
        self.anim_id=h.after(500 if self.hidden else 40,self.animate)
    # --- lệnh và menu ---
    def ready(self):
        h=self.host;return h.states.get(h.serial.get())=="device" and bool(h.adb and h.scrcpy) and not h.busy
    def command_table(self):
        """(nhóm, nhãn, hàm, cần thiết bị, từ khoá). Nguồn chung cho thanh menu và bảng lệnh."""
        h=self.host
        return [
         ("main","Mở Desktop Android",self.manual_open,True,"desktop"),
         ("file","Tệp tin trên điện thoại",h.open_native_files,True,"file tep tai ve finder"),
         ("edit","Tìm lệnh…  Ctrl+K",self.open_palette,False,"tim"),
         ("set","Cài đặt…",self.open_settings,False,"audio codec hieu nang man hinh ao cai dat tu mo am thanh"),
         ("view","Dò lại thiết bị  F5",h.refresh,False,"refresh lam moi"),
         ("conn","Ghép cặp Wi-Fi",h.pair_wifi,False,"wireless pairing"),
         ("conn","Kết nối Wi-Fi",h.connect_wifi,False,"wireless adb"),
         ("conn","Khởi động lại ADB",h.restart_adb,False,"reset adb"),
         ("diag","Kiểm tra kết nối",h.test_connection,True,"test"),
         ("diag","Chẩn đoán USB / ADB",h.diagnose_usb,False,"usb bao cao loi"),
         ("diag","Kết nối lại âm thanh",h.toggle_audio_only,True,"audio"),
         ("sys","Chi tiết trạng thái",self.status_details,False,"log loi"),
         ("sys","Dùng giao diện cũ (tạm thời)",lambda:self.switch_ui("legacy"),False,"legacy giao dien cu day du"),
        ]
    def commands(self):
        out=[]
        for group,label,fn,needs,kw in self.command_table():
            enabled=(lambda n=needs:self.ready() if n else not self.host.busy)
            out.append({"label":label,"keywords":kw,"run":fn,"enabled":enabled,"group":group})
        return out
    def menu(self,*groups,quit=False):
        def build_menu():
            menu=tk.Menu(self.host,tearoff=False);last=None
            for c in self.commands():
                if c["group"] not in groups:continue
                if last and c["group"]!=last:menu.add_separator()
                last=c["group"];menu.add_command(label=c["label"],command=c["run"],state="normal" if c["enabled"]() else "disabled")
            if quit:menu.add_separator();menu.add_command(label="Thoát DroidDesk",command=self.host.close)
            return menu
        return build_menu
    def open_palette(self,event=None):
        if self.host.exiting or self.hidden:return "break"
        if self.palette and self.palette.win.winfo_exists():self.palette.close();return "break"
        self.palette=Palette(self.host,[c for c in self.commands() if c["group"]!="edit"]);return "break"
    def switch_ui(self,mode):
        save_mode(mode);self.host.status.set(switch_message(mode))
    def set_auto_open(self):
        save_auto_open(self.auto_open.get())
    # --- hộp Cài đặt ---
    def open_settings(self):
        h=self.host
        if self.settings_win and self.settings_win.winfo_exists():self.settings_win.lift();self.settings_win.focus_force();return
        win=self.settings_win=tk.Toplevel(h);win.title("Cài đặt");win.configure(bg=BG);win.transient(h);win.resizable(False,False)
        frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
        ttk.Label(frame,text="Cài đặt",style="PanelTitle.TLabel",background=BG).pack(anchor="w",pady=(0,4))
        ttk.Label(frame,text="Mặc định đã chọn sẵn. Chỉ đổi khi cần.",style="Muted.TLabel").pack(anchor="w",pady=(0,8))
        ttk.Checkbutton(frame,text="Tự mở Desktop khi thấy điện thoại",variable=self.auto_open,command=self.set_auto_open).pack(anchor="w",pady=(4,8))
        grid=ttk.Frame(frame);grid.pack(fill="x");grid.columnconfigure(0,weight=1)
        import desktop_quality
        from mxui_prefs import load_desktop_level
        self.level_var=tk.StringVar(master=win,value=getattr(h,"desktop_level",None) or load_desktop_level())
        for row,(title,var,values) in enumerate((("Độ phân giải Desktop",self.level_var,desktop_quality.LABELS),("Âm thanh",h.audio_mode,self.audio_modes),
                                             ("Codec",h.codec,("aac","opus")),("Đo lường",h.performance,list(self.performance_modes)))):
            ttk.Label(grid,text=title,style="Muted.TLabel").grid(row=row*2,column=0,sticky="w",pady=(8,0))
            cb=ttk.Combobox(grid,textvariable=var,values=values,state="readonly",width=30);cb.grid(row=row*2+1,column=0,sticky="ew",pady=(2,0))
            if title=="Độ phân giải Desktop":cb.bind("<<ComboboxSelected>>",lambda e:self.set_level(self.level_var.get()))
            if title in ("Âm thanh","Codec"):cb.bind("<<ComboboxSelected>>",lambda e:h.audio_status.set("Đã đổi cấu hình âm thanh · nhấn Kết nối lại để áp dụng."))
        ttk.Checkbutton(frame,text="Tắt màn hình điện thoại",variable=h.screen_off).pack(anchor="w",pady=(12,0))
        ttk.Checkbutton(frame,text="Giữ thức khi sạc",variable=h.keep_awake).pack(anchor="w")
        row=ttk.Frame(frame);row.pack(fill="x",pady=(12,0))
        self.reconnect_button=ttk.Button(row,text="Kết nối lại âm thanh",style="Glass.TButton",command=lambda:(h.toggle_audio_only(),win.destroy()))
        self.reconnect_button.pack(side="left")
        if not self.ready():self.reconnect_button.state(["disabled"])
        ttk.Button(row,text="Xong",style="Primary.TButton",command=win.destroy).pack(side="right")
        win.bind("<Escape>",lambda e:win.destroy());win.after(30,lambda:win.winfo_exists() and win.focus_force())
    def set_level(self,label):
        h=self.host;h.error_text.set("")
        if hasattr(h,"set_desktop_level"):h.set_desktop_level(label)
        else:
            from mxui_prefs import save_desktop_level;save_desktop_level(label)
        h.status.set("Desktop: "+label+(" · đang mở lại" if session_alive(h.processes,(h.serial.get(),h.desktop_package),h.terminate_deadlines) else ""))
