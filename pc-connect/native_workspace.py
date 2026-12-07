"""PC-native workspace and bounded, read-only shared file browser."""
import tkinter as tk
from tkinter import ttk
from app_catalog import app_title,app_order
from workspace_core import FOLDERS,listing_command,file_entries
BG="#111c2c"; PANEL="#24354b"; FG="#e8eef7"; MUTED="#a8b9cf"
class NativeWorkspace:
    def __init__(self,host):
        self.host=host;self.parts=[];self.entries={};self.request=0;self.panel=None
        self.page=0;self.images={};self.catalog_ref=None;self.items=[];self.recent=[]
        self.win=tk.Toplevel(host);self.win.title("DroidDesk · Native Desktop")
        self.win.geometry(f"{min(1180,self.win.winfo_screenwidth()-50)}x{min(810,self.win.winfo_screenheight()-85)}+25+35");self.win.minsize(740,530);self.win.configure(bg=BG)
        self.win.protocol("WM_DELETE_WINDOW",self.close)
        self.win.bind("<Escape>",lambda e:self.hide_panel())
        top=tk.Frame(self.win,bg=PANEL);top.pack(fill="x")
        tk.Label(top,text="◈ DroidDesk",bg=PANEL,fg=FG,font=("Arial",16,"bold")).pack(side="left",padx=18,pady=10)
        for title,fn in (("Desktop",self.hide_panel),("Tệp",self.open_files),("Task Manager",host.show_lifecycle),("Hiệu năng",host.show_quality),("Kết nối",host.lift)):
            ttk.Button(top,text=title,command=fn).pack(side="left",padx=3)
        tk.Label(top,textvariable=host.connection,bg=PANEL,fg=MUTED).pack(side="right",padx=12)
        self.canvas=tk.Frame(self.win,bg=BG);self.canvas.pack(fill="both",expand=True,padx=22,pady=16)
        tk.Label(self.canvas,text="Launchpad",bg=BG,fg=FG,font=("Arial",28,"bold")).pack(anchor="w")
        tk.Label(self.canvas,text="Ứng dụng Android thật · Chạm icon để mở cửa sổ riêng",bg=BG,fg=MUTED).pack(anchor="w",pady=(4,12))
        search=tk.Frame(self.canvas,bg=BG);search.pack(fill="x",pady=(0,12))
        self.query=tk.StringVar();ttk.Entry(search,textvariable=self.query).pack(side="left",fill="x",expand=True)
        ttk.Button(search,text="Đồng bộ icon",command=host.refresh_apps).pack(side="right",padx=(10,0))
        self.grid=tk.Frame(self.canvas,bg=BG);self.grid.pack(fill="both",expand=True)
        self.grid.bind("<Configure>",self.relayout)
        self.columns=5;self.rows=2
        pager=tk.Frame(self.canvas,bg=BG);pager.pack(fill="x",pady=5)
        self.page_label=tk.StringVar()
        ttk.Button(pager,text="← Trước",command=lambda:self.change_page(-1)).pack(side="left")
        tk.Label(pager,textvariable=self.page_label,bg=BG,fg=MUTED).pack(side="left",padx=12)
        ttk.Button(pager,text="Sau →",command=lambda:self.change_page(1)).pack(side="left")
        self.query.trace_add("write",lambda *_:self.reset_search())
        dock=tk.Frame(self.win,bg=PANEL);dock.pack(fill="x",side="bottom")
        for title,fn in (("Ứng dụng",self.hide_panel),("Tệp",self.open_files),("Task Manager",host.show_lifecycle)):
            ttk.Button(dock,text=title,command=fn).pack(side="left",padx=7,pady=10)
        self.dock_apps=tk.Frame(dock,bg=PANEL);self.dock_apps.pack(side="left",padx=8)
        ttk.Button(dock,text="Làm mới",command=host.refresh_apps).pack(side="right",padx=7,pady=10)
        tk.Label(self.win,textvariable=host.status,bg=BG,fg=MUTED,wraplength=900).pack(fill="x",padx=15,pady=4)
        self.populate()
    def alive(self):return bool(self.win.winfo_exists())
    def show(self):self.win.deiconify();self.win.lift();self.populate()
    def close(self):
        self.request+=1;self.win.destroy();self.host.native_shell=None
    def reset_search(self):
        self.page=0;self.populate()
    def relayout(self,event):
        cols=max(3,min(7,event.width//145))
        rows=max(1,min(4,event.height//133))
        if (cols,rows)!=(self.columns,self.rows):
            self.columns,self.rows=cols,rows;self.populate()
    def change_page(self,delta):
        self.page=max(0,self.page+delta);self.populate()
    def photo(self,pkg,small=False):
        key=(pkg,small)
        if key in self.images:return self.images[key]
        icon=self.host.catalog.get(pkg,{}).get("icon")
        if not icon:return None
        try:
            img=tk.PhotoImage(master=self.win,data=icon,format="png")
            if small:img=img.subsample(2,2)
            self.images[key]=img;return img
        except tk.TclError:return None
    def populate(self):
        if not self.alive():return
        if self.catalog_ref is not self.host.catalog:
            self.images.clear();self.catalog_ref=self.host.catalog
        self.items=app_order([p for p in self.host.packages if p!=self.host.desktop_package],self.host.catalog,self.query.get())
        page_size=self.columns*self.rows
        pages=max(1,(len(self.items)+page_size-1)//page_size)
        self.page=min(self.page,pages-1)
        for child in self.grid.winfo_children():child.destroy()
        for k in range(7):self.grid.columnconfigure(k,weight=1 if k<self.columns else 0)
        for k in range(4):self.grid.rowconfigure(k,weight=1 if k<self.rows else 0)
        visible=self.items[self.page*page_size:(self.page+1)*page_size]
        for idx,pkg in enumerate(visible):
            label=app_title(self.host.catalog,pkg)
            img=self.photo(pkg)
            text=label if img else "◇\n"+label
            btn=tk.Button(self.grid,text=text,image=img or "",compound="top",wraplength=130,font=("Arial",11,"bold"),
                bg=PANEL,fg=FG,activebackground="#476d97",activeforeground=FG,relief="flat",bd=0,
                highlightthickness=0,padx=5,pady=7,command=lambda p=pkg:self.launch(p))
            btn.grid(row=idx//self.columns,column=idx%self.columns,sticky="nsew",padx=5,pady=5)
        icons=sum(bool(self.host.catalog.get(p,{}).get("icon")) for p in self.items)
        self.page_label.set(f"{self.page+1}/{pages} · {len(self.items)} ứng dụng · {icons} icon Android")
        self.render_dock()
    def launch(self,pkg):
        self.host.launch_session(pkg,self.host.native_app_resolution())
        self.recent=[pkg]+[p for p in self.recent if p!=pkg]
        self.recent=self.recent[:5]
        self.render_dock()
    def render_dock(self):
        for child in self.dock_apps.winfo_children():child.destroy()
        for pkg in self.recent:
            if pkg not in self.host.packages:continue
            img=self.photo(pkg,True)
            label=app_title(self.host.catalog,pkg)
            tk.Button(self.dock_apps,image=img or "",text=label if not img else "",bg=PANEL,fg=FG,
                activebackground="#476d97",activeforeground=FG,relief="flat",bd=0,
                command=lambda p=pkg:self.launch(p)).pack(side="left",padx=5,pady=3)
    def hide_panel(self):
        self.request+=1
        if self.panel is not None:self.panel.destroy();self.panel=None
    def open_files(self):
        self.hide_panel();self.parts=[];self.serial=self.host.serial.get()
        self.panel=tk.Frame(self.canvas,bg=PANEL,highlightbackground="#627894",highlightthickness=1)
        self.panel.place(relx=.5,rely=.53,relwidth=.82,relheight=.80,anchor="center");self.panel.lift()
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
            self.note.set("Đang đồng bộ dữ liệu. Thử lại…")
            self.panel.after(350,lambda:self.load() if self.panel is not None and req==self.request else None)
    def enter(self):
        s=self.files.selection();choice=self.entries.get(s[0]) if s else None
        if choice and choice[0]=="Thư mục":self.parts.append(choice[1]);self.load()
        elif choice:self.note.set("Chế độ xem danh sách; mở nội dung tệp chưa hỗ trợ.")
