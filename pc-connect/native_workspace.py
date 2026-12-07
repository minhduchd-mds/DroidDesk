"""PC-native workspace and bounded, read-only shared file browser."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime
from desktop_design import BG,PANEL,FG,MUTED,ACCENT,THEMES,draw_wallpaper
from desktop_state import LAYOUTS,dock_items,live_packages,event_add
from finder_core import list_shared,download_shared
from file_transfer import upload_shared
from workspace_recipe import read_recipe,write_recipe
from app_catalog import app_title,app_order
from workspace_core import FOLDERS,listing_command,file_entries

class NativeWorkspace:
    def __init__(self,host):
        self.host=host;self.parts=[];self.entries={};self.request=0;self.panel=None
        self.page=0;self.images={};self.catalog_ref=None;self.items=[];self.recent=[]
        self.pinned=[];self.events=[];self.live=[];self.device_id=host.serial.get();self.dock_sig=None
        self.view="desktop";self.theme=tk.StringVar(master=host,value="Aurora");self.only_running=tk.BooleanVar(master=host,value=False)
        self.tick_id=None;self.status_trace=None
        self.restore_id=None;self.restore_generation=0
        self.win=tk.Toplevel(host);self.win.title("DroidDesk · Native Desktop")
        self.win.geometry(f"{min(1180,self.win.winfo_screenwidth()-50)}x{min(810,self.win.winfo_screenheight()-85)}+25+35");self.win.minsize(740,530);self.win.configure(bg=BG)
        self.win.protocol("WM_DELETE_WINDOW",self.close)
        self.win.bind("<Escape>",lambda e:self.escape())
        self.win.bind("<Control-f>",lambda e:self.show_launchpad())
        top=tk.Frame(self.win,bg=PANEL);top.pack(fill="x")
        tk.Label(top,text="◈ DroidDesk",bg=PANEL,fg=FG,font=("Arial",16,"bold")).pack(side="left",padx=18,pady=10)
        for title,fn in (("Desktop",self.show_home),("Ứng dụng",self.show_launchpad),("Finder",self.open_files),("Cửa sổ",host.show_sessions),("Workspace",self.workspace_menu),("Điều khiển",self.control_center),("Thông báo",self.notifications)):
            ttk.Button(top,text=title,command=fn).pack(side="left",padx=3)
        tk.Label(top,textvariable=host.connection,bg=PANEL,fg=MUTED).pack(side="right",padx=12)
        self.canvas=tk.Frame(self.win,bg=BG);self.canvas.pack(fill="both",expand=True,padx=22,pady=16)
        self.home=tk.Canvas(self.canvas,bg=BG,highlightthickness=0)
        self.home.bind("<Configure>",self.paint_home)
        self.launchpad=tk.Frame(self.canvas,bg=BG)
        tk.Label(self.launchpad,text="Launchpad",bg=BG,fg=FG,font=("Arial",28,"bold")).pack(anchor="w")
        tk.Label(self.launchpad,text="Ứng dụng Android thật · Chạm icon để mở cửa sổ riêng",bg=BG,fg=MUTED).pack(anchor="w",pady=(4,12))
        search=tk.Frame(self.launchpad,bg=BG);search.pack(fill="x",pady=(0,12))
        self.query=tk.StringVar();ttk.Entry(search,textvariable=self.query).pack(side="left",fill="x",expand=True)
        ttk.Button(search,text="Đồng bộ icon",command=host.refresh_apps).pack(side="right",padx=(10,0))
        ttk.Checkbutton(search,text="Đang chạy",variable=self.only_running,command=self.reset_search).pack(side="right",padx=8)
        self.grid=tk.Frame(self.launchpad,bg=BG);self.grid.pack(fill="both",expand=True)
        self.grid.bind("<Configure>",self.relayout)
        self.columns=5;self.rows=2
        pager=tk.Frame(self.launchpad,bg=BG);pager.pack(fill="x",pady=5)
        self.page_label=tk.StringVar()
        ttk.Button(pager,text="← Trước",command=lambda:self.change_page(-1)).pack(side="left")
        tk.Label(pager,textvariable=self.page_label,bg=BG,fg=MUTED).pack(side="left",padx=12)
        ttk.Button(pager,text="Sau →",command=lambda:self.change_page(1)).pack(side="left")
        self.query.trace_add("write",lambda *_:self.reset_search())
        dock=tk.Frame(self.win,bg=PANEL);dock.pack(fill="x",side="bottom")
        for title,fn in (("Desktop",self.show_home),("Ứng dụng",self.show_launchpad),("Finder",self.open_files),("Task Manager",host.show_lifecycle)):
            ttk.Button(dock,text=title,command=fn).pack(side="left",padx=7,pady=10)
        self.dock_apps=tk.Frame(dock,bg=PANEL);self.dock_apps.pack(side="left",padx=8)
        ttk.Button(dock,text="Làm mới",command=host.refresh_apps).pack(side="right",padx=7,pady=10)
        tk.Label(self.win,textvariable=host.status,bg=BG,fg=MUTED,wraplength=900).pack(fill="x",padx=15,pady=4)
        self.status_trace=host.status.trace_add("write",self.record_status)
        self.show_home();self.populate();self.tick()
    def alive(self):return bool(self.win.winfo_exists())
    def show(self):self.win.deiconify();self.win.lift();self.populate()
    def close(self):
        self.request+=1
        self.cancel_restore()
        if self.tick_id is not None:self.win.after_cancel(self.tick_id)
        if self.status_trace is not None:self.host.status.trace_remove("write",self.status_trace)
        self.win.destroy();self.host.native_shell=None
    def paint_home(self,event=None):
        w=self.home.winfo_width();h=self.home.winfo_height()
        draw_wallpaper(self.home,w,h,self.theme.get())
        self.home.delete("hero")
        if w<20 or h<20:return
        self.home.create_text(32,36,anchor="nw",text="DroidDesk",fill=FG,font=("Arial",34,"bold"),tags="hero")
        self.home.create_text(34,91,anchor="nw",text="ANDROID  /  NATIVE WORKSPACE",fill=MUTED,font=("Arial",11,"bold"),tags="hero")
        self.home.create_text(34,126,anchor="nw",text="Mở ứng dụng từ Launchpad hoặc Dock bên dưới.",fill=FG,font=("Arial",13),tags="hero")
    def show_home(self):
        self.hide_panel();self.view="desktop";self.launchpad.pack_forget();self.home.pack(fill="both",expand=True);self.home.after_idle(self.paint_home)
    def show_launchpad(self):
        self.hide_panel();self.view="launchpad";self.home.pack_forget();self.launchpad.pack(fill="both",expand=True);self.populate()
    def escape(self):
        if self.panel is not None:self.hide_panel()
        elif self.view!="desktop":self.show_home()
    def record_status(self,*_):
        event_add(self.events,self.host.status.get(),datetime.now().strftime("%H:%M:%S"))
    def tick(self):
        if not self.alive():return
        serial=self.host.serial.get()
        if self.device_id!=serial:
            self.cancel_restore()
            self.device_id=serial;self.recent=[];self.pinned=[];self.live=[];self.dock_sig=None
            self.hide_panel();self.events.clear();self.populate()
        running=live_packages(self.host.processes,serial)
        if running!=self.live:
            self.live=running
            if self.view=="launchpad":self.populate()
            else:self.render_dock()
        self.tick_id=self.win.after(1200,self.tick)
    def cancel_restore(self):
        self.restore_generation+=1
        if self.restore_id is not None:
            try:self.win.after_cancel(self.restore_id)
            except tk.TclError:pass
            self.restore_id=None
    def workspace_menu(self):
        win=tk.Toplevel(self.win);win.title("DroidDesk · Workspace");win.geometry("490x270")
        ttk.Label(win,text="Lưu / khôi phục Workspace",font=("Arial",18,"bold")).pack(anchor="w",padx=16,pady=12)
        ttk.Label(win,text="Chỉ lưu danh sách app có luồng đang mở và bố trí khởi tạo; không lưu nội dung, tài khoản, dữ liệu ứng dụng hoặc quyền Force Stop.",wraplength=450).pack(padx=16,pady=8)
        for title,fn in (("Lưu Workspace…",self.save_workspace),("Khôi phục Workspace…",self.restore_workspace),("Hủy các lượt mở còn lại",self.cancel_restore)):
            ttk.Button(win,text=title,command=fn).pack(fill="x",padx=16,pady=4)
    def save_workspace(self):
        packages=live_packages(self.host.processes,self.host.serial.get())
        if not packages:self.host.status.set("Chưa có app đang truyền.");return
        path=filedialog.asksaveasfilename(parent=self.win,defaultextension=".json",filetypes=[("Workspace JSON","*.json")])
        if not path:return
        try:write_recipe(path,packages,self.host.launch_layout.get());self.host.status.set("Đã lưu Workspace cục bộ.")
        except (OSError,ValueError) as exc:self.host.status.set(str(exc))
    def restore_workspace(self):
        serial=self.host.serial.get()
        if self.host.busy or self.host.states.get(serial)!="device":
            self.host.status.set("Kết nối điện thoại và đợi thao tác hiện tại hoàn tất.");return
        if self.host.ultra_mode.get()!="Tắt":
            self.host.status.set("Tắt Ultra trước khi khôi phục Workspace đa nhiệm.");return
        path=filedialog.askopenfilename(parent=self.win,filetypes=[("Workspace JSON","*.json")])
        if not path:return
        try:data=read_recipe(path)
        except (OSError,ValueError) as exc:self.host.status.set(str(exc));return
        apps=[p for p in data["apps"] if p in self.host.packages]
        missing=[p for p in data["apps"] if p not in self.host.packages]
        if not apps:self.host.status.set("Không có app phù hợp; đồng bộ danh sách trước.");return
        labels="\n".join(app_title(self.host.catalog,p) for p in apps)
        if not messagebox.askyesno("Khôi phục Workspace",f"Mở lần lượt trên thiết bị đang chọn:\n{labels}\n\nBỏ qua {len(missing)} app không có trong danh sách. Giới hạn tài nguyên vẫn áp dụng. Không khôi phục nội dung app. Tiếp tục?",parent=self.win):return
        self.cancel_restore();generation=self.restore_generation
        self.host.launch_layout.set(data["layout"])
        pending=[p for p in apps if (serial,p) not in self.host.processes]
        import time
        deadline=time.monotonic()+90
        waiting=None
        def step():
            nonlocal waiting
            self.restore_id=None
            if generation!=self.restore_generation or self.host.serial.get()!=serial or self.host.states.get(serial)!="device" or self.host.exiting:return
            if time.monotonic()>deadline:
                self.host.status.set("Khôi phục hết thời gian; không mở thêm app.");return
            if self.host.busy:self.restore_id=self.win.after(400,step);return
            if waiting:
                proc=self.host.processes.get((serial,waiting))
                if not proc or proc[0].poll() is not None:
                    self.host.status.set("Dừng khôi phục vì phiên trước chưa mở thành công.");return
                waiting=None
            if not pending:
                self.host.status.set("Đã yêu cầu mở các app Workspace; kiểm tra hình ảnh thực tế.");return
            waiting=pending.pop(0)
            self.host.launch_session(waiting,self.host.native_app_resolution())
            self.restore_id=self.win.after(2000,step)
        step()
    def control_center(self):
        win=tk.Toplevel(self.win);win.title("DroidDesk · Control Center");win.geometry("480x450")
        ttk.Label(win,text="Control Center",font=("Arial",22,"bold")).pack(anchor="w",padx=16,pady=12)
        for label,var,values in (("Hình nền",self.theme,tuple(THEMES)),("Vị trí cửa sổ mới",self.host.launch_layout,LAYOUTS),("Hiệu năng",self.host.performance,("Tiết kiệm","Cân bằng","Chất lượng cao","Mượt 60 FPS (thử)"))):
            row=ttk.Frame(win);row.pack(fill="x",padx=16,pady=6)
            ttk.Label(row,text=label).pack(side="left")
            cb=ttk.Combobox(row,textvariable=var,values=values,state="readonly",width=20);cb.pack(side="right")
            if var is self.theme:cb.bind("<<ComboboxSelected>>",self.paint_home)
        ttk.Label(win,text="Chỉ vị trí khởi tạo cửa sổ mới; cửa sổ đang chạy không bị di chuyển.",wraplength=440).pack(padx=16,pady=8)
        for title,fn in (("Performance Lab",self.host.show_quality),("Task Manager",self.host.show_lifecycle),("Clipboard",self.clipboard_manager),("Kết nối thiết bị",self.host.lift)):
            ttk.Button(win,text=title,command=fn).pack(fill="x",padx=16,pady=3)
    def clipboard_manager(self):
        win=tk.Toplevel(self.win);win.title("DroidDesk · Clipboard");win.geometry("650x390")
        ttk.Label(win,text="Clipboard văn bản",font=("Arial",18,"bold")).pack(anchor="w",padx=14,pady=10)
        ttk.Label(win,text="Chỉ đọc clipboard PC khi anh nhấn lấy văn bản. Không lưu lịch sử, không tự đọc dữ liệu điện thoại.",wraplength=610).pack(anchor="w",padx=14)
        editor=tk.Text(win,wrap="word",undo=True);editor.pack(fill="both",expand=True,padx=14,pady=8)
        def read():
            try:value=self.win.clipboard_get()
            except tk.TclError:self.host.status.set("Clipboard không chứa văn bản.");return
            if len(value)>100000:self.host.status.set("Văn bản vượt giới hạn 100.000 ký tự.");return
            editor.delete("1.0","end");editor.insert("1.0",value)
        def copy():
            value=editor.get("1.0","end-1c")
            if len(value)>100000:self.host.status.set("Văn bản vượt giới hạn.");return
            self.win.clipboard_clear();self.win.clipboard_append(value)
            self.host.status.set("Đã sao chép văn bản vào clipboard PC.")
        row=ttk.Frame(win);row.pack(fill="x",padx=14,pady=4)
        for title,fn in (("Lấy từ PC",read),("Sao chép vào PC",copy),("Xóa nội dung ô",lambda:editor.delete("1.0","end"))):
            ttk.Button(row,text=title,command=fn).pack(side="left",padx=3)
        ttk.Label(win,text="Để chuyển sang Android, dùng chức năng paste của scrcpy trong cửa sổ app. Clipboard có thể chứa dữ liệu nhạy cảm; kiểm tra trước khi dán.",wraplength=610).pack(padx=14,pady=8)
    def notifications(self):
        win=tk.Toplevel(self.win);win.title("DroidDesk · Hoạt động");win.geometry("680x420")
        ttk.Label(win,text="Hoạt động DroidDesk trên máy này",font=("Arial",17,"bold")).pack(anchor="w",padx=12,pady=10)
        body=tk.Text(win,wrap="word");body.pack(fill="both",expand=True,padx=12,pady=6)
        def refresh():
            body.configure(state="normal");body.delete("1.0","end")
            for stamp,value in reversed(self.events):body.insert("end",stamp+"  "+value+"\n\n")
            body.configure(state="disabled")
        row=ttk.Frame(win);row.pack(fill="x",padx=12,pady=8)
        ttk.Button(row,text="Làm mới",command=refresh).pack(side="left")
        ttk.Button(row,text="Xóa lịch sử",command=lambda:(self.events.clear(),refresh())).pack(side="right")
        refresh()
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
        self.items=app_order([p for p in self.host.packages if p!=self.host.desktop_package and (not self.only_running.get() or p in self.live)],self.host.catalog,self.query.get())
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
            text=("● " if pkg in self.live else "")+label
            if not img:text="◇\n"+text
            btn=tk.Button(self.grid,text=text,image=img or "",compound="top",wraplength=130,font=("Arial",11,"bold"),
                bg=PANEL,fg=FG,activebackground="#476d97",activeforeground=FG,relief="flat",bd=0,
                highlightthickness=0,padx=5,pady=7,command=lambda p=pkg:self.launch(p))
            btn.grid(row=idx//self.columns,column=idx%self.columns,sticky="nsew",padx=5,pady=5)
            btn.bind("<Button-3>",lambda e,p=pkg:self.app_menu(e,p))
            btn.bind("<Control-Button-1>",lambda e,p=pkg:self.app_menu(e,p))
        icons=sum(bool(self.host.catalog.get(p,{}).get("icon")) for p in self.items)
        self.page_label.set(f"{self.page+1}/{pages} · {len(self.items)} ứng dụng · {icons} icon Android")
        self.render_dock()
    def app_menu(self,event,pkg):
        menu=tk.Menu(self.win,tearoff=False)
        menu.add_command(label="Mở ứng dụng",command=lambda:self.launch(pkg))
        menu.add_command(label="Bỏ ghim" if pkg in self.pinned else "Ghim vào Dock",command=lambda:self.toggle_pin(pkg))
        if pkg in self.live:
            key=(self.host.serial.get(),pkg)
            for title,action,layout in (("Đưa lên trước","focus","Giữa"),("Thu nhỏ","minimize","Giữa"),("Nửa trái","snap","Nửa trái"),("Nửa phải","snap","Nửa phải")):
                menu.add_command(label=title,command=lambda a=action,l=layout:self.host.window_action(key,a,l))
            menu.add_command(label="Đóng luồng",command=lambda:self.host.request_close_stream(key,parent=self.win))
        try:menu.tk_popup(event.x_root,event.y_root)
        finally:menu.grab_release()
        return "break"
    def toggle_pin(self,pkg):
        if pkg in self.pinned:self.pinned.remove(pkg)
        elif len(self.pinned)<6:self.pinned.append(pkg)
        else:self.host.status.set("Dock hỗ trợ tối đa 6 app ghim trong phiên.")
        self.render_dock()
    def launch(self,pkg):
        if pkg in live_packages(self.host.processes,self.host.serial.get()):self.host.window_action((self.host.serial.get(),pkg),"focus");return
        self.host.launch_session(pkg,self.host.native_app_resolution())
        self.recent=[pkg]+[p for p in self.recent if p!=pkg]
        self.recent=self.recent[:5]
        self.render_dock()
    def render_dock(self):
        pkgs=dock_items(self.recent,self.pinned,self.live,self.host.packages,limit=6)
        sig=(tuple(pkgs),tuple(self.live),id(self.host.catalog))
        if sig==self.dock_sig:return
        self.dock_sig=sig
        for child in self.dock_apps.winfo_children():child.destroy()
        for pkg in pkgs:
            img=self.photo(pkg,True);label=app_title(self.host.catalog,pkg)
            slot=tk.Frame(self.dock_apps,bg=PANEL);slot.pack(side="left",padx=3,pady=2)
            button=tk.Button(slot,image=img or "",text="" if img else label[:10],bg=PANEL,fg=FG,activebackground="#476d97",activeforeground=FG,relief="flat",bd=0,command=lambda p=pkg:self.launch(p))
            button.pack()
            button.bind("<Enter>",lambda e,b=button:b.configure(bg="#39536e"))
            button.bind("<Leave>",lambda e,b=button:b.configure(bg=PANEL))
            button.bind("<Button-3>",lambda e,p=pkg:self.app_menu(e,p))
            button.bind("<Control-Button-1>",lambda e,p=pkg:self.app_menu(e,p))
            tk.Label(slot,text="●" if pkg in self.live else " ",bg=PANEL,fg=ACCENT,font=("Arial",9)).pack()
    def hide_panel(self):
        self.request+=1
        if self.panel is not None:self.panel.destroy();self.panel=None
    def open_files(self):
        self.hide_panel();self.parts=[];self.serial=self.host.serial.get()
        self.panel=tk.Frame(self.canvas,bg=PANEL,highlightbackground="#627894",highlightthickness=1)
        self.panel.place(relx=.5,rely=.53,relwidth=.82,relheight=.80,anchor="center");self.panel.lift()
        top=tk.Frame(self.panel,bg=PANEL);top.pack(fill="x")
        tk.Label(top,text="Finder · Tệp trên điện thoại",bg=PANEL,fg=FG,font=("Arial",15,"bold")).pack(side="left",padx=12,pady=8)
        ttk.Button(top,text="× Đóng",command=self.hide_panel).pack(side="right",padx=8,pady=5)
        row=tk.Frame(self.panel,bg=PANEL);row.pack(fill="x")
        ttk.Button(row,text="← Quay lại",command=self.back).pack(side="left",padx=8)
        ttk.Button(row,text="Desktop",command=self.hide_panel).pack(side="right",padx=8)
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
                d,f=list_shared(self.host.run_tool,self.host.adb,serial,parts)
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
        def work():return download_shared(self.host.run_tool,self.host.adb,serial,parts,dest,overwrite)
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
