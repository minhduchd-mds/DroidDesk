"""PC-native workspace and bounded, read-only shared file browser."""
import tkinter as tk
from tkinter import ttk
from workspace_core import FOLDERS,listing_command,file_entries
BG="#111c2c"; PANEL="#24354b"; FG="#e8eef7"; MUTED="#a8b9cf"
class NativeWorkspace:
    def __init__(self,host):
        self.host=host;self.parts=[];self.entries={};self.request=0;self.panel=None
        self.win=tk.Toplevel(host);self.win.title("DroidDesk · Native Desktop")
        self.win.geometry("1020x680+30+45");self.win.minsize(700,480);self.win.configure(bg=BG)
        self.win.protocol("WM_DELETE_WINDOW",self.close)
        self.win.bind("<Escape>",lambda e:self.hide_panel())
        top=tk.Frame(self.win,bg=PANEL);top.pack(fill="x")
        tk.Label(top,text="◈ DroidDesk",bg=PANEL,fg=FG,font=("Arial",16,"bold")).pack(side="left",padx=18,pady=10)
        for title,fn in (("Desktop",self.hide_panel),("Tệp",self.open_files),("Phiên",host.show_sessions),("Kết nối",host.lift)):
            ttk.Button(top,text=title,command=fn).pack(side="left",padx=3)
        tk.Label(top,textvariable=host.connection,bg=PANEL,fg=MUTED).pack(side="right",padx=12)
        self.canvas=tk.Frame(self.win,bg=BG);self.canvas.pack(fill="both",expand=True,padx=22,pady=16)
        tk.Label(self.canvas,text="Workspace",bg=BG,fg=FG,font=("Arial",28,"bold")).pack(anchor="w")
        tk.Label(self.canvas,text="Android apps · Desktop render trên PC",bg=BG,fg=MUTED).pack(anchor="w",pady=(4,12))
        self.query=tk.StringVar();ttk.Entry(self.canvas,textvariable=self.query).pack(fill="x")
        self.list=tk.Listbox(self.canvas,bg=PANEL,fg=FG,selectbackground="#476d97",relief="flat",font=("Arial",13),activestyle="none")
        self.list.pack(fill="both",expand=True,pady=9)
        self.list.bind("<Double-Button-1>",lambda e:self.launch())
        self.list.bind("<Return>",lambda e:self.launch())
        self.items=[]
        self.query.trace_add("write",lambda *_:self.populate())
        dock=tk.Frame(self.win,bg=PANEL);dock.pack(fill="x",side="bottom")
        for title,fn in (("Ứng dụng",self.hide_panel),("Mở app",self.launch),("Tệp",self.open_files),("Cửa sổ",host.show_sessions),("Làm mới",host.refresh_apps)):
            ttk.Button(dock,text=title,command=fn).pack(side="left",padx=7,pady=10)
        tk.Label(self.win,textvariable=host.status,bg=BG,fg=MUTED,wraplength=900).pack(fill="x",padx=15,pady=4)
        self.populate()
    def alive(self):return bool(self.win.winfo_exists())
    def show(self):self.win.deiconify();self.win.lift();self.populate()
    def close(self):
        self.request+=1;self.win.destroy();self.host.native_shell=None
    def populate(self):
        if not self.alive():return
        self.items=[p for p in self.host.packages if p!=self.host.desktop_package and self.query.get().casefold() in p.casefold()]
        self.list.delete(0,"end")
        for p in self.items:self.list.insert("end",p)
    def launch(self):
        sel=self.list.curselection()
        if sel:self.host.launch_session(self.items[sel[0]],self.host.native_app_resolution())
    def hide_panel(self):
        self.request+=1
        if self.panel is not None:self.panel.destroy();self.panel=None
    def open_files(self):
        self.hide_panel();self.parts=[];self.serial=self.host.serial.get()
        self.panel=tk.Frame(self.canvas,bg=PANEL,highlightbackground="#627894",highlightthickness=1)
        self.panel.place(relx=.5,rely=.53,relwidth=.82,relheight=.80,anchor="center")
        top=tk.Frame(self.panel,bg=PANEL);top.pack(fill="x")
        tk.Label(top,text="Tệp trên điện thoại",bg=PANEL,fg=FG,font=("Arial",15,"bold")).pack(side="left",padx=12,pady=8)
        ttk.Button(top,text="× Đóng",command=self.hide_panel).pack(side="right",padx=8,pady=5)
        row=tk.Frame(self.panel,bg=PANEL);row.pack(fill="x")
        ttk.Button(row,text="← Quay lại",command=self.back).pack(side="left",padx=8)
        ttk.Button(row,text="Desktop",command=self.hide_panel).pack(side="right",padx=8)
        self.path=tk.StringVar(value="Bộ nhớ chia sẻ")
        tk.Label(row,textvariable=self.path,bg=PANEL,fg=MUTED,anchor="w").pack(side="left",fill="x",expand=True)
        self.files=ttk.Treeview(self.panel,columns=("name","kind"),show="headings",selectmode="browse")
        self.files.heading("name",text="Tên");self.files.heading("kind",text="Loại")
        self.files.column("name",width=320);self.files.column("kind",width=100)
        self.files.pack(fill="both",expand=True,padx=10,pady=8)
        self.files.bind("<Double-Button-1>",lambda e:self.enter())
        self.files.bind("<Return>",lambda e:self.enter())
        ttk.Button(self.panel,text="Mở thư mục",command=self.enter).pack(pady=3)
        self.note=tk.StringVar(value="Chỉ đọc thư mục chia sẻ; không truy cập dữ liệu riêng.")
        tk.Label(self.panel,textvariable=self.note,bg=PANEL,fg=MUTED,wraplength=560).pack(padx=8,pady=(0,7))
        self.load()
    def back(self):
        if self.parts:self.parts.pop();self.load()
        else:self.hide_panel()
    def render(self,dirs,files):
        self.files.delete(*self.files.get_children());self.entries={}
        for kind,names in (("Thư mục",dirs),("Tệp",files)):
            for name in names:
                k=self.files.insert("","end",values=(name,kind));self.entries[k]=(kind,name)
    def load(self):
        self.request+=1;req=self.request;parts=list(self.parts);serial=self.serial
        self.path.set("/".join(parts) or "Bộ nhớ chia sẻ")
        if not parts:self.render(FOLDERS,[]);return
        if self.host.serial.get()!=serial or self.host.states.get(serial)!="device":
            self.render([],[]);self.note.set("Điện thoại chưa kết nối hoặc đã đổi. Mở lại Tệp.");return
        self.render([],[]);self.note.set("Đang đọc thư mục…")
        def work():
            try:
                d=self.host.run_tool(listing_command(self.host.adb,serial,parts,"d"))
                f=self.host.run_tool(listing_command(self.host.adb,serial,parts,"f"))
                return file_entries(d,parts),file_entries(f,parts),None
            except Exception as exc:return [],[],str(exc)
        def done(result):
            if self.panel is None or req!=self.request or not self.alive():return
            d,f,error=result;self.render(d,f);self.note.set(error or f"{len(d)} thư mục · {len(f)} tệp")
        if not self.host.submit(work,done,quiet=True):
            self.note.set("Đang có tác vụ khác. Thử lại…")
            self.panel.after(350,lambda:self.load() if self.panel is not None and req==self.request else None)
    def enter(self):
        s=self.files.selection();choice=self.entries.get(s[0]) if s else None
        if choice and choice[0]=="Thư mục":self.parts.append(choice[1]);self.load()
        elif choice:self.note.set("Chế độ xem danh sách; mở nội dung tệp chưa hỗ trợ.")
