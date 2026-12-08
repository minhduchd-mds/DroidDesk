"""Main Connect dashboard. Android Desktop is the only workspace; this is its control surface."""
import tkinter as tk
from tkinter import ttk
from connect_theme import BG,PANEL,SURFACE,BORDER,FG,MUTED,BLUE,GREEN,RED,FONT,configure_theme,panel,gradient_header,icon
from catalog_table import CatalogTable
from dashboard_model import connection_counts,session_rows,catalog_summary
from control_policy import action_state,selected_state,session_alive,status_text,stacked_layout

class Dashboard:
    def __init__(self,host,profiles,audio_modes,performance):
        self.host=host
        self.row_keys={};self.signature=None
        self.device_controls=[];self.tool_controls=[]
        self.tick_id=None
        configure_theme(host)
        body=ttk.Frame(host,padding=(16,12));body.pack(fill="both",expand=True)
        self.hero=tk.Canvas(body,height=77,bg=PANEL,highlightthickness=0)
        self.hero.pack(fill="x",pady=(0,12))
        self.hero.bind("<Configure>",lambda e:gradient_header(self.hero,e.width,e.height))
        device=ttk.Frame(body);device.pack(fill="x",pady=(0,8))

        row=ttk.Frame(device);row.pack(fill="x")
        host.devices=ttk.Combobox(row,textvariable=host.serial,state="readonly",width=24)
        host.devices.pack(side="left",fill="x",expand=True)
        host.devices.bind("<<ComboboxSelected>>",lambda e:host.device_changed())
        self.tool_button(row,"Làm mới thiết bị",host.refresh,symbol="refresh").pack(side="left",padx=8)
        self.device_button(row,"Tải danh sách ứng dụng",host.refresh_apps,symbol="layers").pack(side="left")
        state=ttk.Frame(device);state.pack(fill="x",pady=(7,0))
        self.connection_text=tk.StringVar(value="Đang kiểm tra thiết bị…")
        self.badges=[]
        for sty,symbol in (("Ready","check"),("Wait","clock"),("Offline","close")):
            b=ttk.Label(state,style=sty+".TLabel",image=icon(state,symbol),compound="left",text="—")
            b.pack(side="left",padx=(0,6));self.badges.append(b)
        self.connection_label=ttk.Label(state,text="",style="Muted.TLabel");self.connection_label.pack(side="left",padx=3)
        self.catalog_text=tk.StringVar(value="Chưa đồng bộ")
        ttk.Label(state,textvariable=self.catalog_text,style="Muted.TLabel").pack(side="right")
        # Scroll only the content panels. The status footer stays visible.
        viewport=ttk.Frame(body)
        self.canvas=tk.Canvas(viewport,bg=BG,highlightthickness=0)
        scroll=ttk.Scrollbar(viewport,orient="vertical",command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y");self.canvas.pack(side="left",fill="both",expand=True)
        content=ttk.Frame(self.canvas)
        self.content_id=self.canvas.create_window(0,0,window=content,anchor="nw")
        content.bind("<Configure>",lambda e:self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",lambda e:self.canvas.itemconfigure(self.content_id,width=e.width))
        # Local, not global, scroll bindings. Treeview keeps its own scrollbar.
        for widget in (self.canvas,content):
            widget.bind("<MouseWheel>",self.wheel)
            widget.bind("<Button-4>",lambda e:self.canvas.yview_scroll(-2,"units"))
            widget.bind("<Button-5>",lambda e:self.canvas.yview_scroll(2,"units"))
        overview=content
        top=ttk.Frame(overview);top.pack(fill="x")
        top.columnconfigure(0,weight=2,uniform="main");top.columnconfigure(1,weight=1,uniform="main")
        left=ttk.Frame(top);left.grid(row=0,column=0,sticky="nsew",padx=(0,6))
        right=ttk.Frame(top);right.grid(row=0,column=1,sticky="nsew",padx=(6,0))
        self.layout_top=top;self.layout_left=left;self.layout_right=right;self.stacked=None
        top.bind("<Configure>",lambda e:self.reflow(e.width))
        outer,card=panel(left,"Kết nối & Công cụ ADB","link")
        outer.pack(fill="x",pady=(0,10))
        tools=ttk.Frame(card,style="Panel.TFrame");tools.pack(fill="x")
        self.tool_grid=tools;self.tool_buttons=[];self.tool_cols=None
        for i in range(4):tools.columnconfigure(i,weight=1,uniform="tool")
        for i,(label,fn,need,symbol) in enumerate((
            ("Ghép cặp\nWi-Fi",host.pair_wifi,False,"wifi"),("Kết nối\nWi-Fi",host.connect_wifi,False,"wifi"),
            ("Kiểm tra\nkết nối",host.test_connection,True,"link"),("Kiểm tra\ncửa sổ",host.test_window,True,"monitor"),
            ("Chẩn đoán\nUSB / ADB",host.diagnose_usb,False,"usb"),("Khởi động\nlại ADB",host.restart_adb,False,"refresh"),
            ("Kiểm tra\nencoder",host.encoder_report,True,"film"),("Performance\nLab",host.show_quality,False,"chart"))):
            btn=self.device_button(tools,label,fn,symbol=symbol) if need else self.tool_button(tools,label,fn,symbol=symbol)
            self.tool_buttons.append(btn)
            btn.grid(row=i//4,column=i%4,sticky="ew",padx=3,pady=3)
        tools.bind("<Configure>",lambda e:self.reflow_tools(e.width))
        outer,card=panel(left,"Hiển thị & Âm thanh","monitor")
        outer.pack(fill="x",pady=(0,10))
        fields=ttk.Frame(card,style="Panel.TFrame");fields.pack(fill="x")
        fields.columnconfigure(0,weight=1);fields.columnconfigure(1,weight=1);fields.columnconfigure(2,weight=0)
        for col,(title,var,values,width) in enumerate((
            ("Màn hình kiểm thử",host.profile,list(profiles),20),("Âm thanh",host.audio_mode,audio_modes,16),("Codec",host.codec,("aac","opus"),6))):
            ttk.Label(fields,text=title,style="PanelMuted.TLabel").grid(row=0,column=col,sticky="w",padx=3)
            cb=ttk.Combobox(fields,textvariable=var,values=values,width=width,state="readonly")
            cb.grid(row=1,column=col,sticky="ew",padx=3,pady=(4,6))
            if col in (1,2):cb.bind("<<ComboboxSelected>>",lambda e:host.audio_status.set("Đã đổi cấu hình âm thanh · nhấn Kết nối lại để áp dụng."))
        checks=ttk.Frame(card,style="Panel.TFrame");checks.pack(fill="x")
        ttk.Checkbutton(checks,text="Tắt màn hình điện thoại khi mở",variable=host.screen_off,style="Panel.TCheckbutton").pack(side="left")
        ttk.Checkbutton(checks,text="Giữ thức khi cắm sạc",variable=host.keep_awake,style="Panel.TCheckbutton").pack(side="left",padx=8)
        ttk.Label(card,text="Độ phân giải Desktop do cấu hình hiệu năng quyết định.",style="PanelMuted.TLabel",wraplength=470).pack(anchor="w",pady=(5,0))
        outer,card=panel(right,"Không gian làm việc","monitor")
        outer.pack(fill="x",pady=(0,10))
        self.primary=ttk.Button(card,text="Mở Desktop Android  ›",command=host.recover_desktop,style="Primary.TButton",image=icon(card,"monitor","#ffffff",28),compound="left")
        self.primary.pack(fill="x")
        self.workspace_text=tk.StringVar(value="Mở môi trường Android trên máy tính.")
        ttk.Label(card,textvariable=self.workspace_text,style="PanelMuted.TLabel",wraplength=290).pack(anchor="w",pady=(5,6))
        quick=ttk.Frame(card,style="Panel.TFrame");quick.pack(fill="x")
        for i in range(2):quick.columnconfigure(i,weight=1,uniform="quick")
        for i,(label,fn,symbol,need) in enumerate((("Tệp trên\nđiện thoại",host.open_native_files,"folder",True),("Phiên\nđang chạy",host.show_sessions,"layers",False),("Task Manager",host.show_lifecycle,"pulse",False),("Tác vụ nhanh",self.quick_actions,"grid",False))):
            btn=self.device_button(quick,label,fn,symbol=symbol) if need else self.tool_button(quick,label,fn,symbol=symbol)
            btn.grid(row=i//2,column=i%2,padx=2,pady=2,sticky="ew")
        outer,card=panel(right,"Đo lường & Hiệu năng","chart")
        outer.pack(fill="x",pady=(0,10))
        row=ttk.Frame(card,style="Panel.TFrame");row.pack(fill="x",pady=(0,6))
        ttk.Combobox(row,textvariable=host.performance,values=list(performance),state="readonly",width=19).pack(side="left",fill="x",expand=True)
        ttk.Label(row,textvariable=host.window_stats,style="PanelMuted.TLabel").pack(side="right",padx=(8,0))
        ttk.Label(card,textvariable=host.sensor_label,style="PanelMuted.TLabel",wraplength=350).pack(anchor="w",pady=(3,7))
        self.device_button(card,"Đo tài nguyên",host.measure_resources,symbol="chart").pack(fill="x",pady=(0,5))

        # Use real live sessions, not a PC app launcher or fabricated application list.
        lower,card=panel(overview,"Ứng dụng & phiên hoạt động","android")
        lower.pack(fill="both",expand=True,pady=(0,8))
        tabs=ttk.Notebook(card);tabs.pack(fill="both",expand=True)
        apps=ttk.Frame(tabs,style="Panel.TFrame",padding=5)
        sessions=ttk.Frame(tabs,style="Panel.TFrame",padding=5)
        tabs.add(apps,text="Ứng dụng (package)")
        tabs.add(sessions,text="Phiên đang chạy")
        self.tabs=tabs
        search=ttk.Frame(apps,style="Panel.TFrame");search.pack(fill="x",pady=(0,5))
        area=ttk.Frame(apps,style="Panel.TFrame");area.pack(fill="both",expand=True)
        self.catalog_view=CatalogTable(host,area)
        ttk.Label(search,text="Tìm ứng dụng",image=icon(search,"search"),compound="left",style="PanelMuted.TLabel").pack(side="left")
        ttk.Entry(search,textvariable=self.catalog_view.query,width=32).pack(side="right",fill="x",expand=True,padx=(12,0))
        self.catalog_view.tree.bind("<<TreeviewSelect>>",lambda e:self.update_selection())
        tabs.bind("<<NotebookTabChanged>>",lambda e:self.update_selection())
        outer,card=panel(sessions,"Phiên hoạt động","layers")
        outer.pack(fill="x",pady=(0,8))
        table=ttk.Frame(card,style="Panel.TFrame");table.pack(fill="x")
        self.tree=ttk.Treeview(table,columns=("app","quality","size","fps","state"),show="headings",height=7,selectmode="browse")
        for col,title,width in (("app","Phiên / ứng dụng",200),("quality","Hiệu năng",135),("size","Kích thước yêu cầu",140),("fps","FPS giới hạn",95),("state","Trạng thái",110)):
            self.tree.heading(col,text=title);self.tree.column(col,width=width,minwidth=65,stretch=True)
        self.tree.tag_configure("even",background=PANEL)
        self.tree.tag_configure("odd",background=SURFACE)
        v=ttk.Scrollbar(table,orient="vertical",command=self.tree.yview);v.pack(side="right",fill="y")
        self.tree.configure(yscrollcommand=v.set);self.tree.pack(fill="x",expand=True)
        self.tree.bind("<<TreeviewSelect>>",lambda e:self.update_selection())
        self.tree.bind("<Double-1>",lambda e:self.selected_action("focus"))
        self.empty=tk.StringVar(value="Chưa có phiên · chọn Mở Desktop Android.")
        ttk.Label(card,textvariable=self.empty,style="PanelMuted.TLabel").pack(anchor="w",pady=(6,0))
        actions=ttk.Frame(card,style="Panel.TFrame");actions.pack(fill="x",pady=(8,0))
        self.focus=ttk.Button(actions,text="Đưa lên trước",command=lambda:self.selected_action("focus"));self.focus.pack(side="left")
        self.end=ttk.Button(actions,text="Đóng phiên",command=lambda:self.selected_action("close"));self.end.pack(side="left",padx=6)
        ttk.Button(actions,text="Task Manager",command=host.show_lifecycle).pack(side="right")
        ttk.Button(actions,text="Phiên chi tiết",command=host.show_sessions).pack(side="right",padx=6)
        ttk.Button(actions,text="Xuất báo cáo",command=host.export_ultra_report).pack(side="right")
        footer=ttk.Frame(body);footer.pack(side="bottom",fill="x",pady=(8,0))
        audio=ttk.Frame(footer);audio.pack(fill="x")
        self.open_app_button=ttk.Button(audio,text="Mở ứng dụng đã chọn",command=self.open_catalog_app,style="Primary.TButton",image=icon(audio,"play"),compound="left");self.open_app_button.pack(side="right",padx=(8,0))
        self.device_button(audio,"Chiếu điện thoại",host.mirror,symbol="monitor").pack(side="right",padx=(8,0))
        self.device_button(audio,"Kết nối lại âm thanh",host.toggle_audio_only,symbol="refresh").pack(side="right",padx=(8,0))
        self.audio_preview=tk.StringVar(master=host)
        self.status_preview=tk.StringVar(master=host)
        self.error_preview=tk.StringVar(master=host)
        ttk.Label(audio,textvariable=self.audio_preview,foreground=BLUE,wraplength=560).pack(side="left",fill="x",expand=True)
        details=ttk.Frame(footer);details.pack(fill="x",pady=(4,0))
        ttk.Button(details,text="Chi tiết trạng thái",command=self.status_details).pack(side="right")
        messages=ttk.Frame(details);messages.pack(side="left",fill="x",expand=True)
        ttk.Label(messages,textvariable=self.error_preview,style="Error.TLabel",wraplength=650).pack(fill="x")
        ttk.Label(messages,textvariable=self.status_preview,style="Muted.TLabel",wraplength=650).pack(fill="x",pady=(3,0))
        viewport.pack(fill="both",expand=True)
        # Bind scrolling inside static panels, but not controls with their own wheel behavior.
        self.bind_panel_scroll(content)
        self.tick()
    def reflow_tools(self,width):
        if width<2:return
        cols=4 if width>=500 else 2
        if cols==self.tool_cols:return
        self.tool_cols=cols
        for i in range(4):self.tool_grid.columnconfigure(i,weight=1 if i<cols else 0,uniform="tool" if i<cols else "")
        for i,b in enumerate(self.tool_buttons):b.grid_configure(row=i//cols,column=i%cols)
    def reflow(self,width):
        if width<2:return
        stacked=stacked_layout(width)
        if stacked==self.stacked:return
        self.stacked=stacked
        top=self.layout_top
        if stacked:
            top.columnconfigure(0,weight=1,uniform="")
            top.columnconfigure(1,weight=0,uniform="")
            self.layout_left.grid_configure(row=0,column=0,padx=0)
            self.layout_right.grid_configure(row=1,column=0,padx=0)
        else:
            top.columnconfigure(0,weight=2,uniform="main")
            top.columnconfigure(1,weight=1,uniform="main")
            self.layout_left.grid_configure(row=0,column=0,padx=(0,6))
            self.layout_right.grid_configure(row=0,column=1,padx=(6,0))
    def bind_panel_scroll(self,widget):
        if isinstance(widget,(ttk.Frame,ttk.Label,tk.Frame)):
            widget.bind("<MouseWheel>",self.wheel)
            widget.bind("<Button-4>",lambda e:self.canvas.yview_scroll(-2,"units"))
            widget.bind("<Button-5>",lambda e:self.canvas.yview_scroll(2,"units"))
        for child in widget.winfo_children():self.bind_panel_scroll(child)
    def status_details(self):
        h=self.host
        win=tk.Toplevel(h);win.title("Trạng thái DroidDesk");win.geometry("720x420")
        body=tk.Text(win,wrap="word",bg=PANEL,fg=FG,insertbackground=FG,font=(FONT,11),padx=12,pady=12)
        body.pack(fill="both",expand=True,padx=12,pady=12)
        def refresh():
            value="KẾT NỐI\n"+self.connection_text.get()+"\n\nÂM THANH\n"+h.audio_status.get()+"\n\nLỖI GẦN NHẤT\n"+(h.error_text.get() or "Không có lỗi được ghi nhận")+"\n\nTRẠNG THÁI\n"+h.status.get()
            body.configure(state="normal");body.delete("1.0","end");body.insert("1.0",value);body.configure(state="disabled")
        row=ttk.Frame(win);row.pack(fill="x",padx=12,pady=(0,12))
        ttk.Button(row,text="Làm mới",command=refresh).pack(side="left")
        ttk.Button(row,text="Sao chép",command=lambda:(win.clipboard_clear(),win.clipboard_append(body.get("1.0","end-1c")))).pack(side="right")
        refresh()
    def open_catalog_app(self):
        if self.tabs.select() and self.tabs.index(self.tabs.select())==0 and self.catalog_view.can_open():self.host.open_catalog_package(self.catalog_view.selected())
    def quick_actions(self):
        h=self.host;menu=tk.Menu(h,tearoff=False)
        for title,fn in (("Kết nối lại âm thanh",h.toggle_audio_only),("Đọc nhiệt / RAM",h.sample_resources),("Chiếu điện thoại",h.mirror),("Xuất báo cáo",h.export_ultra_report),("Chi tiết trạng thái",self.status_details)):
            needs_device=title in ("Kết nối lại âm thanh","Đọc nhiệt / RAM","Chiếu điện thoại")
            ready=h.states.get(h.serial.get())=="device" and not h.busy
            menu.add_command(label=title,command=fn,state="normal" if not needs_device or ready else "disabled")
        try:menu.tk_popup(h.winfo_pointerx(),h.winfo_pointery())
        finally:menu.grab_release()
    def device_button(self,parent,text,command,symbol="info",**kw):
        b=ttk.Button(parent,text=text,command=command,style="Glass.TButton",image=icon(parent,symbol),compound="left",**kw);self.device_controls.append(b);return b
    def tool_button(self,parent,text,command,symbol="info"):
        b=ttk.Button(parent,text=text,command=command,style="Glass.TButton",image=icon(parent,symbol),compound="left");self.tool_controls.append(b);return b
    def wheel(self,event):
        delta=event.delta
        if delta:self.canvas.yview_scroll(-1 if delta>0 else 1,"units")
        return "break"
    def selected(self):
        ids=self.tree.selection()
        return self.row_keys.get(ids[0]) if ids else None
    def selected_action(self,action):
        key=self.selected()
        h=self.host
        allowed=selected_state(key,h.serial.get(),h.processes,h.terminate_deadlines,h.busy)
        if action=="focus" and allowed["focus"]:h.window_action(key,"focus")
        elif action=="close" and allowed["close"]:h.request_close_stream(key,parent=h)
    def update_selection(self):
        key=self.selected()
        h=self.host;allowed=selected_state(key,h.serial.get(),h.processes,h.terminate_deadlines,h.busy)
        self.focus.state(["!disabled"] if allowed["focus"] else ["disabled"])
        self.end.state(["!disabled"] if allowed["close"] else ["disabled"])
        if hasattr(self,"open_app_button"):
            active=self.tabs.select()
            self.open_app_button.state(["!disabled"] if active and self.tabs.index(active)==0 and self.catalog_view.can_open() and (h.serial.get(),self.catalog_view.selected()) not in h.terminate_deadlines else ["disabled"])
    def tick(self):
        h=self.host
        if h.exiting:return
        serial=h.serial.get();ready=h.states.get(serial)=="device" and bool(h.adb and h.scrcpy)
        key=(serial,h.desktop_package);alive=session_alive(h.processes,key,h.terminate_deadlines)
        policy=action_state(ready,h.busy,alive,key in h.terminate_deadlines)
        for b in self.device_controls:b.state(["!disabled"] if policy["device"] else ["disabled"])
        for b in self.tool_controls:b.state(["!disabled"] if policy["tools"] else ["disabled"])
        self.primary.state(["!disabled"] if policy["open"] else ["disabled"])
        a,b,c=connection_counts(h.states)
        state=f"{a} sẵn sàng  ·  {b} chờ cấp quyền  ·  {c} ngoại tuyến" if h.adb and h.scrcpy else "Thiếu công cụ ADB / scrcpy · giải nén đầy đủ ZIP"
        if h.busy:state+="  ·  Đang xử lý"
        self.connection_text.set(state)
        for badge,value in zip(self.badges,(f"{a} sẵn sàng",f"{b} chờ phê duyệt",f"{c} ngoại tuyến")):badge.configure(text=value)
        self.connection_label.configure(text="Đang xử lý…" if h.busy else "Thiếu công cụ" if not h.adb or not h.scrcpy else "")
        self.catalog_view.refresh()
        self.catalog_text.set(catalog_summary(h.packages,h.catalog) if h.loaded_serial==serial and serial else "Chưa đồng bộ ứng dụng")
        self.primary.configure(text="Đang đóng Desktop…" if key in h.terminate_deadlines else "Về Desktop Android  ›" if alive else "Mở Desktop Android  ›")
        self.workspace_text.set("Desktop có phiên truyền · mở ứng dụng từ Dock Android." if alive else "Mở Desktop để sử dụng ứng dụng Android trên máy tính." if ready else "Kết nối điện thoại và xác nhận quyền USB debugging.")
        rows=session_rows(h.processes,h.session_configs,h.catalog,serial,h.desktop_package,h.terminate_deadlines)
        sig=(serial,tuple((key,values) for key,values in rows))
        if sig!=self.signature:
            self.signature=sig;selected=self.selected();self.tree.delete(*self.tree.get_children());self.row_keys={}
            for i,(key,values) in enumerate(rows):
                item=self.tree.insert("","end",values=values,tags=("odd" if i%2 else "even",));self.row_keys[item]=key
                if key==selected:self.tree.selection_set(item)
            self.empty.set("Trạng thái tiến trình cục bộ; FPS là giới hạn cấu hình, không phải số đo." if rows else "Chưa có phiên · chọn Mở Desktop Android.")
        self.update_selection()
        self.audio_preview.set(status_text(h.audio_status.get(),100))
        self.error_preview.set(status_text(h.error_text.get(),100))
        self.status_preview.set(status_text(h.status.get(),120))
        if self.tick_id is not None:h.after_cancel(self.tick_id)
        self.tick_id=h.after(500,self.tick)
