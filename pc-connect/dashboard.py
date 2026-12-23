"""Main Connect dashboard. Android Desktop is the only workspace; this is its control surface."""
import tkinter as tk
from tkinter import ttk
from connect_theme import BG,PANEL,SURFACE,BORDER,FG,MUTED,BLUE,GREEN,RED,FONT,configure_theme,panel,gradient_header,icon
from catalog_table import CatalogTable
from dashboard_model import connection_counts,session_rows,catalog_summary
from control_policy import action_state,selected_state,session_alive,status_text,compact_controls,CATALOG_MIN

class Dashboard:
    def __init__(self,host,profiles,audio_modes,performance):
        self.host=host;self.row_keys={};self.signature=None
        self.device_controls=[];self.tool_controls=[];self.tick_id=None
        configure_theme(host)
        body=ttk.Frame(host,padding=(16,12));body.pack(fill="both",expand=True)
        body.columnconfigure(0,weight=1);body.rowconfigure(3,weight=1,minsize=CATALOG_MIN)
        self.body=body;self.compact=False;self.full_top_height=0;self.layout_job=None
        # Header, status and device line occupy only their natural compact height.
        header=ttk.Frame(body);self.header=header;header.grid(row=0,column=0,sticky="ew",pady=(0,8))
        self.hero=tk.Canvas(header,height=58,width=1,bg=BG,highlightthickness=0)
        self.hero.pack(side="left",fill="x",expand=True)
        self.hero.bind("<Configure>",lambda e:gradient_header(self.hero,e.width,e.height))
        badges=ttk.Frame(header);badges.pack(side="right",padx=(8,0))
        self.connection_text=tk.StringVar(value="Đang kiểm tra thiết bị…")
        self.badges=[]
        for sty,symbol in (("Ready","check"),("Wait","clock"),("Offline","close")):
            b=ttk.Label(badges,style=sty+".TLabel",image=icon(badges,symbol,size=16),compound="left",text="—")
            b.pack(side="left",padx=(4,0));self.badges.append(b)
        device=ttk.Frame(body);self.device_row=device;device.grid(row=1,column=0,sticky="ew",pady=(0,10))
        ttk.Label(device,text="Thiết bị",image=icon(device,"phone"),compound="left").pack(side="left",padx=(0,9))
        host.devices=ttk.Combobox(device,textvariable=host.serial,state="readonly",width=22)
        host.devices.pack(side="left",fill="x",expand=True)
        host.devices.bind("<<ComboboxSelected>>",lambda e:host.device_changed())
        self.tool_button(device,"Làm mới",host.refresh,symbol="refresh").pack(side="left",padx=7)
        self.device_button(device,"Đồng bộ ứng dụng",host.refresh_apps,symbol="layers").pack(side="left")
        ttk.Button(device,text="Công cụ",command=self.quick_actions,style="Glass.TButton",image=icon(device,"grid"),compound="left").pack(side="left",padx=(7,0))
        self.connection_label=ttk.Label(device,text="",style="Muted.TLabel");self.connection_label.pack(side="right",padx=5)
        # Keep the work surface and both columns visible; only tables scroll.
        top=ttk.Frame(body);top.grid(row=2,column=0,sticky="ew",pady=(0,10))
        top.columnconfigure(0,weight=3,uniform="main");top.columnconfigure(1,weight=2,uniform="main")
        left=ttk.Frame(top);left.grid(row=0,column=0,sticky="nsew",padx=(0,5))
        right=ttk.Frame(top);right.grid(row=0,column=1,sticky="nsew",padx=(5,0))
        self.top=top
        outer,card=panel(left,"Kết nối & Công cụ ADB","link")
        self.adb_card=outer
        outer.pack(fill="x",pady=(0,8))
        tools=ttk.Frame(card,style="Panel.TFrame");tools.pack(fill="x")
        for col in range(4):tools.columnconfigure(col,weight=1,uniform="tool")
        for i,(label,fn,need,symbol) in enumerate((
            ("Ghép Wi-Fi",host.pair_wifi,False,"wifi"),("Kết nối Wi-Fi",host.connect_wifi,False,"wifi"),
            ("Test kết nối",host.test_connection,True,"link"),("Test cửa sổ",host.test_window,True,"monitor"),
            ("USB / ADB",host.diagnose_usb,False,"usb"),("Reset ADB",host.restart_adb,False,"refresh"),
            ("Encoder",host.encoder_report,True,"film"),("Perf. Lab",host.show_quality,False,"chart"))):
            btn=self.device_button(tools,label,fn,symbol=symbol) if need else self.tool_button(tools,label,fn,symbol=symbol)
            btn.grid(row=i//4,column=i%4,sticky="ew",padx=2,pady=2)
        outer,card=panel(left,"Hiển thị & Âm thanh","monitor")
        self.display_card=outer
        outer.pack(fill="both",expand=True)
        fields=ttk.Frame(card,style="Panel.TFrame");fields.pack(fill="x")
        fields.columnconfigure(0,weight=3);fields.columnconfigure(1,weight=2);fields.columnconfigure(2,weight=1)
        for col,(title,var,values,width) in enumerate((
            ("Màn hình ảo",host.profile,list(profiles),14),("Âm thanh",host.audio_mode,audio_modes,10),("Codec",host.codec,("aac","opus"),5))):
            ttk.Label(fields,text=title,style="PanelMuted.TLabel").grid(row=0,column=col,sticky="w",padx=2)
            cb=ttk.Combobox(fields,textvariable=var,values=values,width=width,state="readonly")
            cb.grid(row=1,column=col,sticky="ew",padx=2,pady=(3,5))
            if col in (1,2):cb.bind("<<ComboboxSelected>>",lambda e:host.audio_status.set("Đã đổi cấu hình âm thanh · nhấn Kết nối lại để áp dụng."))
        checks=ttk.Frame(card,style="Panel.TFrame");checks.pack(fill="x")
        ttk.Checkbutton(checks,text="Tắt màn hình điện thoại",variable=host.screen_off,style="Panel.TCheckbutton").pack(side="left")
        ttk.Checkbutton(checks,text="Giữ thức khi sạc",variable=host.keep_awake,style="Panel.TCheckbutton").pack(side="left",padx=8)
        ttk.Label(card,text="Cấu hình Desktop theo mức hiệu năng đã chọn.",style="PanelMuted.TLabel").pack(anchor="w",pady=(4,0))
        outer,card=panel(right,"Không gian làm việc","monitor")
        outer.pack(fill="x",pady=(0,8))
        self.primary=ttk.Button(card,text="Mở Desktop Android  ›",command=host.recover_desktop,style="Primary.TButton",image=icon(card,"monitor","#ffffff",23),compound="left")
        self.primary.pack(fill="x")
        self.workspace_text=tk.StringVar(value="Mở môi trường Android trên máy tính.")
        self.workspace_hint=ttk.Label(card,textvariable=self.workspace_text,style="PanelMuted.TLabel",wraplength=350)
        self.workspace_hint.pack(anchor="w",pady=(3,4))
        quick=ttk.Frame(card,style="Panel.TFrame");self.quick=quick;quick.pack(fill="x")
        for col in range(2):quick.columnconfigure(col,weight=1,uniform="quick")
        for i,(label,fn,symbol,need) in enumerate((("Finder",host.open_native_files,"folder",True),("Phiên đang chạy",host.show_sessions,"layers",False),("Task Manager",host.show_lifecycle,"pulse",False),("Tác vụ nhanh",self.quick_actions,"grid",False))):
            btn=self.device_button(quick,label,fn,symbol=symbol) if need else self.tool_button(quick,label,fn,symbol=symbol)
            btn.grid(row=i//2,column=i%2,padx=2,pady=2,sticky="ew")
        outer,card=panel(right,"Đo lường & Hiệu năng","chart")
        outer.pack(fill="both",expand=True)
        row=ttk.Frame(card,style="Panel.TFrame");row.pack(fill="x")
        ttk.Combobox(row,textvariable=host.performance,values=list(performance),state="readonly",width=12).pack(side="left",fill="x",expand=True)
        ttk.Label(row,textvariable=host.window_stats,style="PanelMuted.TLabel").pack(side="left",padx=5)
        self.device_button(row,"Đo",host.measure_resources,symbol="chart").pack(side="right")
        ttk.Label(card,textvariable=host.sensor_label,style="PanelMuted.TLabel",wraplength=350).pack(anchor="w",pady=(4,0))
        # A weighted grid row reserves all remaining height for the catalog.
        lower,card=panel(body,"Ứng dụng & phiên hoạt động","android")
        lower.grid(row=3,column=0,sticky="nsew")
        self.lower=lower
        tabs=ttk.Notebook(card);tabs.pack(fill="both",expand=True)
        apps=ttk.Frame(tabs,style="Panel.TFrame",padding=3)
        sessions=ttk.Frame(tabs,style="Panel.TFrame",padding=3)
        tabs.add(apps,text="Ứng dụng (package)");tabs.add(sessions,text="Phiên đang chạy")
        self.tabs=tabs
        search=ttk.Frame(apps,style="Panel.TFrame");search.pack(fill="x",pady=(0,4))
        area=ttk.Frame(apps,style="Panel.TFrame");area.pack(fill="both",expand=True)
        self.catalog_view=CatalogTable(host,area)
        ttk.Label(search,text="Tìm ứng dụng",image=icon(search,"search"),compound="left",style="PanelMuted.TLabel").pack(side="left")
        ttk.Entry(search,textvariable=self.catalog_view.query,width=24).pack(side="left",fill="x",expand=True,padx=9)
        self.catalog_text=tk.StringVar(value="Chưa đồng bộ")
        ttk.Label(search,textvariable=self.catalog_text,style="PanelMuted.TLabel").pack(side="right")
        self.catalog_view.tree.bind("<<TreeviewSelect>>",lambda e:self.update_selection())
        self.catalog_view.tree.bind("<Double-1>",self.open_catalog_row)
        self.catalog_view.tree.bind("<Return>",lambda e:self.open_catalog_app())
        tabs.bind("<<NotebookTabChanged>>",lambda e:self.update_selection())
        actions=ttk.Frame(sessions,style="Panel.TFrame");actions.pack(side="bottom",fill="x",pady=(4,0))
        self.focus=ttk.Button(actions,text="Đưa lên trước",command=lambda:self.selected_action("focus"),style="Glass.TButton");self.focus.pack(side="left")
        self.end=ttk.Button(actions,text="Đóng phiên",command=lambda:self.selected_action("close"),style="Glass.TButton");self.end.pack(side="left",padx=5)
        ttk.Button(actions,text="Xuất báo cáo",command=host.export_ultra_report,style="Glass.TButton").pack(side="right")
        self.empty=tk.StringVar(value="Chưa có phiên · chọn Mở Desktop Android.")
        ttk.Label(sessions,textvariable=self.empty,style="PanelMuted.TLabel").pack(side="bottom",anchor="w",pady=(3,0))
        table=ttk.Frame(sessions,style="Panel.TFrame");table.pack(fill="both",expand=True)
        self.tree=ttk.Treeview(table,columns=("app","quality","size","fps","state"),show="headings",height=3,selectmode="browse")
        for col,title,width in (("app","Phiên / ứng dụng",190),("quality","Hiệu năng",125),("size","Kích thước yêu cầu",140),("fps","FPS giới hạn",100),("state","Trạng thái",110)):
            self.tree.heading(col,text=title);self.tree.column(col,width=width,minwidth=65,stretch=True)
        self.tree.tag_configure("even",background=PANEL);self.tree.tag_configure("odd",background=SURFACE)
        v=ttk.Scrollbar(table,orient="vertical",command=self.tree.yview);v.pack(side="right",fill="y")
        self.tree.configure(yscrollcommand=v.set);self.tree.pack(fill="both",expand=True)
        self.tree.bind("<<TreeviewSelect>>",lambda e:self.update_selection())
        self.tree.bind("<Double-1>",lambda e:self.selected_action("focus"))
        footer=ttk.Frame(body);self.footer=footer;footer.grid(row=4,column=0,sticky="ew",pady=(8,0))
        audio=ttk.Frame(footer);audio.pack(fill="x")
        self.open_app_button=ttk.Button(audio,text="Mở ứng dụng đã chọn",command=self.open_catalog_app,style="Primary.TButton",image=icon(audio,"play"),compound="left");self.open_app_button.pack(side="right",padx=(6,0))
        self.device_button(audio,"Chiếu điện thoại",host.mirror,symbol="monitor").pack(side="right",padx=(6,0))
        self.device_button(audio,"Kết nối lại âm thanh",host.toggle_audio_only,symbol="refresh").pack(side="right",padx=(6,0))
        self.audio_preview=tk.StringVar(master=host)
        self.status_preview=tk.StringVar(master=host)
        self.error_preview=tk.StringVar(master=host)
        ttk.Label(audio,textvariable=self.audio_preview,foreground=BLUE,wraplength=340).pack(side="left",fill="x",expand=True)
        details=ttk.Frame(footer);details.pack(fill="x",pady=(3,0))
        ttk.Button(details,text="Chi tiết trạng thái",command=self.status_details,style="Glass.TButton").pack(side="right")
        messages=ttk.Frame(details);messages.pack(side="left",fill="x",expand=True)
        self.error_label=ttk.Label(messages,textvariable=self.error_preview,style="Error.TLabel",wraplength=650)
        self.status_label=ttk.Label(messages,textvariable=self.status_preview,style="Muted.TLabel",wraplength=650);self.status_label.pack(fill="x")
        body.bind("<Configure>",lambda e:self.schedule_layout())
        self.footer.bind("<Configure>",lambda e:self.schedule_layout())
        self.tick()
        self.schedule_layout()
    def schedule_layout(self):
        if self.host.exiting or self.layout_job is not None:return
        self.layout_job=self.host.after_idle(self.reflow_height)
    def reflow_height(self):
        self.layout_job=None
        if self.host.exiting or not self.body.winfo_ismapped():return
        height=self.body.winfo_height()
        if height<2:return
        if not self.compact:self.full_top_height=self.top.winfo_reqheight()
        compact=compact_controls(height,self.header.winfo_reqheight(),self.device_row.winfo_reqheight(),
                                 self.footer.winfo_reqheight(),self.full_top_height)
        if compact==self.compact:return
        self.compact=compact
        if compact:
            self.adb_card.pack_forget();self.quick.pack_forget();self.workspace_hint.pack_forget()
        else:
            self.adb_card.pack(fill="x",pady=(0,8),before=self.display_card)
            self.workspace_hint.pack(anchor="w",pady=(3,4))
            self.quick.pack(fill="x")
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
    def open_catalog_row(self,event):
        pkg=self.catalog_view.tree.identify_row(event.y)
        if pkg:
            self.catalog_view.tree.selection_set(pkg)
            self.open_catalog_app()
    def open_catalog_app(self):
        if self.tabs.select() and self.tabs.index(self.tabs.select())==0 and self.catalog_view.can_open():self.host.open_catalog_package(self.catalog_view.selected())
    def build_tools_menu(self):
        h=self.host;menu=tk.Menu(h,tearoff=False)
        ready=h.states.get(h.serial.get())=="device" and bool(h.adb and h.scrcpy) and not h.busy
        for title,fn,needs_device in (
            ("Ghép cặp Wi-Fi",h.pair_wifi,False),("Kết nối Wi-Fi",h.connect_wifi,False),
            ("Kiểm tra kết nối",h.test_connection,True),("Kiểm tra cửa sổ",h.test_window,True),
            ("Chẩn đoán USB / ADB",h.diagnose_usb,False),("Khởi động lại ADB",h.restart_adb,False),
            ("Kiểm tra encoder",h.encoder_report,True),("Performance Lab",h.show_quality,False)):
            menu.add_command(label=title,command=fn,state="normal" if (ready if needs_device else not h.busy) else "disabled")
        menu.add_separator()
        for title,fn,needs_device in (("Finder",h.open_native_files,True),("Phiên đang chạy",h.show_sessions,False),
            ("Task Manager",h.show_lifecycle,False),("Kết nối lại âm thanh",h.toggle_audio_only,True),
            ("Đọc nhiệt / RAM",h.sample_resources,True),("Chiếu điện thoại",h.mirror,True),
            ("Xuất báo cáo",h.export_ultra_report,False),("Chi tiết trạng thái",self.status_details,False)):
            menu.add_command(label=title,command=fn,state="normal" if not needs_device or ready else "disabled")
        menu.add_separator()
        menu.add_command(label="Dùng giao diện MXUI (khởi động lại)",command=lambda:self.switch_ui("mxui"))
        return menu
    def switch_ui(self,mode):
        from mxui_prefs import save_mode,switch_message
        save_mode(mode);self.host.status.set(switch_message(mode))
    def quick_actions(self):
        h=self.host;menu=self.build_tools_menu()
        try:menu.tk_popup(h.winfo_pointerx(),h.winfo_pointery())
        finally:
            menu.grab_release()
            menu.destroy()
    def device_button(self,parent,text,command,symbol="info",**kw):
        b=ttk.Button(parent,text=text,command=command,style="Glass.TButton",image=icon(parent,symbol),compound="left",**kw);self.device_controls.append(b);return b
    def tool_button(self,parent,text,command,symbol="info"):
        b=ttk.Button(parent,text=text,command=command,style="Glass.TButton",image=icon(parent,symbol),compound="left");self.tool_controls.append(b);return b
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
        self.workspace_text.set("Desktop đang có phiên truyền." if alive else "Mở không gian Android trên máy tính." if ready else "Chưa kết nối điện thoại.")
        rows=session_rows(h.processes,h.session_configs,h.catalog,serial,h.desktop_package,h.terminate_deadlines)
        sig=(serial,tuple((key,values) for key,values in rows))
        if sig!=self.signature:
            self.signature=sig;selected=self.selected();self.tree.delete(*self.tree.get_children());self.row_keys={}
            for i,(key,values) in enumerate(rows):
                item=self.tree.insert("","end",values=values,tags=("odd" if i%2 else "even",));self.row_keys[item]=key
                if key==selected:self.tree.selection_set(item)
            self.empty.set("Trạng thái tiến trình cục bộ; FPS là giới hạn cấu hình, không phải số đo." if rows else "Chưa có phiên · chọn Mở Desktop Android.")
        self.update_selection()
        self.audio_preview.set(status_text(h.audio_status.get(),65))
        self.error_preview.set(status_text(h.error_text.get(),65 if self.compact else 85))
        if self.error_preview.get():
            if not self.error_label.winfo_manager():self.error_label.pack(fill="x",before=self.status_label)
        else:self.error_label.pack_forget()
        self.status_preview.set(status_text(h.status.get(),95 if self.compact else 120))
        self.schedule_layout()
        if self.tick_id is not None:h.after_cancel(self.tick_id)
        self.tick_id=h.after(500,self.tick)
