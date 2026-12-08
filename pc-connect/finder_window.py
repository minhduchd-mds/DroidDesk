"""Standalone bounded Finder, no PC launcher or desktop."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from desktop_design import BG,PANEL,FG,MUTED
from workspace_core import FOLDERS
from finder_core import list_shared,download_shared,bounded_metadata
from file_transfer import upload_shared

class FinderWindow:
    def __init__(self,host):
        self.host=host;self.request=0;self.panel=None;self.parts=[];self.entries={}
        self.win=tk.Toplevel(host);self.win.title("DroidDesk · Finder")
        self.win.geometry(f"{min(880,self.win.winfo_screenwidth()-80)}x{min(580,self.win.winfo_screenheight()-100)}")
        self.win.minsize(480,350);self.win.configure(bg=BG);self.win.protocol("WM_DELETE_WINDOW",self.close)
        self.win.bind("<Escape>",lambda e:self.close())
        self.canvas=tk.Frame(self.win,bg=BG);self.canvas.pack(fill="both",expand=True)
        self.open_files()
    def alive(self):return bool(self.win.winfo_exists())
    def show(self):self.win.deiconify();self.win.lift()
    def close(self):
        self.request+=1;self.panel=None;self.win.destroy();self.host.finder_window=None
    def hide_panel(self):
        self.request+=1
        if self.panel is not None:self.panel.destroy();self.panel=None
    def open_files(self):
        self.hide_panel();self.parts=[];self.serial=self.host.serial.get()
        self.panel=tk.Frame(self.canvas,bg=PANEL,highlightbackground="#627894",highlightthickness=1)
        self.panel.pack(fill="both",expand=True,padx=12,pady=12)
        top=tk.Frame(self.panel,bg=PANEL);top.pack(fill="x")
        tk.Label(top,text="Finder · Tệp trên điện thoại",bg=PANEL,fg=FG,font=("Arial",15,"bold")).pack(side="left",padx=12,pady=8)
        ttk.Button(top,text="× Đóng",command=self.close).pack(side="right",padx=8,pady=5)
        row=tk.Frame(self.panel,bg=PANEL);row.pack(fill="x")
        ttk.Button(row,text="← Quay lại",command=self.back).pack(side="left",padx=8)
        ttk.Button(row,text="Đóng Finder",command=self.close).pack(side="right",padx=8)
        self.path=tk.StringVar(value="Bộ nhớ chia sẻ")
        tk.Label(row,textvariable=self.path,bg=PANEL,fg=MUTED,anchor="w").pack(side="left",fill="x",expand=True)
        content=tk.Frame(self.panel,bg=PANEL);content.pack(fill="both",expand=True,padx=10,pady=8)
        sidebar=tk.Frame(content,bg=PANEL);sidebar.pack(side="left",fill="y",padx=(0,10))
        for folder in FOLDERS:ttk.Button(sidebar,text=folder,command=lambda f=folder:self.go_folder(f)).pack(fill="x",pady=2)
        self.files=ttk.Treeview(content,columns=("name","kind"),show="headings",selectmode="browse")
        self.files.heading("name",text="Tên");self.files.heading("kind",text="Loại")
        self.files.column("name",width=320);self.files.column("kind",width=100)
        scroll=ttk.Scrollbar(content,orient="vertical",command=self.files.yview);scroll.pack(side="right",fill="y");self.files.configure(yscrollcommand=scroll.set)
        self.files.pack(fill="both",expand=True)
        self.files.bind("<Double-Button-1>",lambda e:self.enter())
        self.files.bind("<Return>",lambda e:self.enter())
        actions=tk.Frame(self.panel,bg=PANEL);actions.pack(fill="x",padx=10,pady=3)
        ttk.Button(actions,text="Mở thư mục",command=self.enter).pack(side="left")
        ttk.Button(actions,text="Tải tệp về máy…",command=self.download).pack(side="right")
        ttk.Button(actions,text="Gửi tệp vào Download…",command=self.upload).pack(side="right",padx=6)
        ttk.Button(actions,text="Làm mới",command=self.load).pack(side="right",padx=6)
        self.note=tk.StringVar(value="Chỉ đọc thư mục chia sẻ; không truy cập dữ liệu riêng.")
        tk.Label(self.panel,textvariable=self.note,bg=PANEL,fg=MUTED,wraplength=560).pack(padx=8,pady=(0,7))
        self.load()
    def go_folder(self,folder):
        if folder in FOLDERS:self.parts=[folder];self.load()
    def back(self):
        if self.parts:self.parts.pop();self.load()
        else:self.close()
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
                d,f=list_shared(bounded_metadata,self.host.adb,serial,parts)
                return d,f,None
            except Exception as exc:return [],[],str(exc)
        def done(result):
            if self.panel is None or req!=self.request or not self.alive() or self.host.serial.get()!=serial:return
            d,f,error=result;self.render(d,f);self.note.set(error or f"{len(d)} thư mục · {len(f)} tệp")
        if not self.host.submit(work,done,quiet=True):
            self.note.set("Đang đồng bộ dữ liệu. Thử lại…")
            self.panel.after(350,lambda:self.load() if self.panel is not None and req==self.request else None)
    def enter(self):
        s=self.files.selection();choice=self.entries.get(s[0]) if s else None
        if choice and choice[0]=="Thư mục":self.parts.append(choice[1]);self.load()
        elif choice:self.note.set("Chọn Tải tệp về máy để lưu bản sao. Không mở tự động.")

    def download(self):
        selection=self.files.selection();choice=self.entries.get(selection[0]) if selection else None
        if not choice or choice[0]!="Tệp":self.note.set("Chọn một tệp để tải.");return
        if self.host.busy or self.host.states.get(self.serial)!="device" or self.host.serial.get()!=self.serial:
            self.note.set("Thiết bị không sẵn sàng hoặc đang có tác vụ khác.");return
        serial=self.serial;parts=[*self.parts,choice[1]]
        dest=filedialog.asksaveasfilename(parent=self.win,initialfile=choice[1],title="Lưu bản sao về máy tính")
        if not dest:return
        overwrite=Path(dest).exists()
        if overwrite and not messagebox.askyesno("Ghi đè","Thay thế tệp đích đã chọn?",parent=self.win):return
        if self.host.serial.get()!=serial or self.host.states.get(serial)!="device":return
        def work():return download_shared(bounded_metadata,self.host.adb,serial,parts,dest,overwrite)
        def done(name):self.host.status.set("Đã lưu bản sao: "+name)
        self.host.submit(work,done)

    def upload(self):
        serial=self.serial
        if self.host.busy or self.host.serial.get()!=serial or self.host.states.get(serial)!="device":return
        source=filedialog.askopenfilename(parent=self.win,title="Chọn tệp gửi vào Download trên Android")
        if not source:return
        if not messagebox.askyesno("Gửi bản sao",f"Gửi {Path(source).name} vào Download của điện thoại đang chọn? Tên đích sẽ có hậu tố ngẫu nhiên; không ghi đè tệp cũ.",parent=self.win):return
        if self.host.serial.get()!=serial or self.host.states.get(serial)!="device":return
        def work():return upload_shared(self.host.run_tool,self.host.adb,serial,source)
        def done(name):
            self.host.status.set("Đã gửi vào Download: "+name)
            if self.panel is not None and self.serial==serial and self.parts==["Download"]:self.load()
        self.host.submit(work,done)
