"""Main Connect dashboard. Android Desktop is the only workspace; this is its control surface."""
import tkinter as tk
from tkinter import ttk
from connect_theme import BG,PANEL,SURFACE,MUTED,BLUE,GREEN,RED,FONT,configure_theme,panel,gradient_header,icons_for
from dashboard_model import connection_counts,session_rows,catalog_summary

class Dashboard:
    def __init__(self,host,profiles,audio_modes,performance):
        self.host=host
        self.row_keys={};self.signature=None
        self.device_controls=[]
        configure_theme(host)
        self.icons=icons_for(host)
        body=ttk.Frame(host,padding=(18,14));body.pack(fill="both",expand=True)
        self.hero=tk.Canvas(body,height=84,bg=BG,highlightthickness=0)
        self.hero.pack(fill="x",pady=(0,12))
        self.hero.bind("<Configure>",lambda e:gradient_header(self.hero,e.width,e.height))
        device=ttk.Frame(body);device.pack(fill="x",pady=(0,8))
        ttk.Label(device,text="Thiết bị Android",image=self.icons["usb"],compound="left",font=(FONT,12,"bold")).pack(anchor="w",pady=(0,6))
        row=ttk.Frame(device);row.pack(fill="x")
        host.devices=ttk.Combobox(row,textvariable=host.serial,state="readonly",width=24)
        host.devices.pack(side="left",fill="x",expand=True)
        host.devices.bind("<<ComboboxSelected>>",lambda e:host.device_changed())
        ttk.Button(row,text="Làm mới thiết bị",command=host.refresh).pack(side="left",padx=8)
        self.primary=self.device_button(row,"Mở Desktop Android",host.recover_desktop,
                                        style="Primary.TButton",image=self.icons["desktop"],compound="left")
        self.primary.pack(side="left")
        state=ttk.Frame(device);state.pack(fill="x",pady=(7,0))
        self.connection_text=tk.StringVar(value="Đang kiểm tra thiết bị…")
        self.connection_label=ttk.Label(state,textvariable=self.connection_text,foreground=GREEN,font=(FONT,10));self.connection_label.pack(side="left")
        self.catalog_text=tk.StringVar(value="Chưa đồng bộ")
        ttk.Label(state,textvariable=self.catalog_text,style="Muted.TLabel").pack(side="right")
        # Keep device, primary action and audio recovery in view while content scrolls.
        audio_outer,audio=panel(body,"Âm thanh trên máy tính")
        audio_outer.pack(fill="x",pady=(0,8))
        audio_row=ttk.Frame(audio,style="Panel.TFrame");audio_row.pack(fill="x")
        self.audio_retry=self.device_button(audio_row,"Kết nối lại âm thanh",host.toggle_audio_only,
                                           image=self.icons["reconnect"],compound="left",style="Panel.TButton")
        self.audio_retry.pack(side="right",padx=(8,0))
        self.audio_label=ttk.Label(audio_row,textvariable=host.audio_status,image=self.icons["audio"],
                                   compound="left",style="Panel.TLabel",foreground=BLUE,wraplength=570)
        self.audio_label.pack(side="left",fill="x",expand=True)
        audio_row.bind("<Configure>",lambda e:self.audio_label.configure(
            wraplength=max(150,e.width-self.audio_retry.winfo_reqwidth()-22)))
        # Scroll only the content panels. The status footer stays visible.
        viewport=ttk.Frame(body);viewport.pack(fill="both",expand=True)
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
        top=ttk.Frame(content)
        top.columnconfigure(0,weight=3,uniform="main");top.columnconfigure(1,weight=2,uniform="main")
        left=ttk.Frame(top);left.grid(row=0,column=0,sticky="nsew",padx=(0,6))
        right=ttk.Frame(top);right.grid(row=0,column=1,sticky="nsew",padx=(6,0))
        outer,card=panel(left,"Kết nối & Công cụ ADB")
        outer.pack(fill="x",pady=(0,10))
        tools=ttk.Frame(card,style="Panel.TFrame");tools.pack(fill="x")
        for i in range(2):tools.columnconfigure(i,weight=1,uniform="tool")
        for i,(label,fn,need) in enumerate((
            ("Ghép cặp Wi-Fi",host.pair_wifi,False),("Kết nối Wi-Fi",host.connect_wifi,False),
            ("Kiểm tra kết nối",host.test_connection,True),("Kiểm tra cửa sổ",host.test_window,True),
            ("Chẩn đoán USB / ADB",host.diagnose_usb,False),("Khởi động lại ADB",host.restart_adb,False),
            ("Kiểm tra encoder",host.encoder_report,True),("Performance Lab",host.show_quality,False))):
            btn=self.device_button(tools,label,fn) if need else ttk.Button(tools,text=label,command=fn)
            btn.grid(row=i//2,column=i%2,sticky="ew",padx=3,pady=3)
        outer,card=panel(left,"Hiển thị & Âm thanh")
        outer.pack(fill="x",pady=(0,10))
        fields=ttk.Frame(card,style="Panel.TFrame");fields.pack(fill="x")
        fields.columnconfigure(0,weight=1);fields.columnconfigure(1,weight=1);fields.columnconfigure(2,weight=0)
        for col,(title,var,values,width) in enumerate((
            ("Màn hình kiểm thử",host.profile,list(profiles),20),("Âm thanh",host.audio_mode,audio_modes,16),("Codec",host.codec,("aac","opus"),6))):
            ttk.Label(fields,text=title,style="PanelMuted.TLabel").grid(row=0,column=col,sticky="w",padx=3)
            cb=ttk.Combobox(fields,textvariable=var,values=values,width=width,state="readonly")
            cb.grid(row=1,column=col,sticky="ew",padx=3,pady=(4,6))
            if col in (1,2):cb.bind("<<ComboboxSelected>>",lambda e:host.audio_status.set("Đã đổi cấu hình âm thanh · nhấn Kết nối lại để áp dụng."))
        ttk.Checkbutton(card,text="Tắt màn hình điện thoại khi mở",variable=host.screen_off,style="Panel.TCheckbutton").pack(anchor="w")
        ttk.Checkbutton(card,text="Giữ thức khi cắm sạc",variable=host.keep_awake,style="Panel.TCheckbutton").pack(anchor="w")
        ttk.Label(card,text="Độ phân giải Desktop do cấu hình hiệu năng quyết định.",style="PanelMuted.TLabel",wraplength=470).pack(anchor="w",pady=(5,0))
        outer,card=panel(right,"Tiện ích Desktop")
        outer.pack(fill="x",pady=(0,10))
        quick=ttk.Frame(card,style="Panel.TFrame");quick.pack(fill="x")
        for col in range(2):quick.columnconfigure(col,weight=1,uniform="quick")
        for i,(label,fn,need) in enumerate((("Finder",host.open_native_files,True),("Phiên đang chạy",host.show_sessions,False),
            ("Task Manager",host.show_lifecycle,False),("Chiếu điện thoại",host.mirror,True),("Đồng bộ ứng dụng",host.refresh_apps,True))):
            btn=self.device_button(quick,label,fn) if need else ttk.Button(quick,text=label,command=fn)
            btn.grid(row=i//2,column=i%2,sticky="ew",padx=3,pady=3)
        outer,card=panel(right,"Hiệu năng")
        outer.pack(fill="x",pady=(0,10))
        row=ttk.Frame(card,style="Panel.TFrame");row.pack(fill="x",pady=(0,6))
        ttk.Combobox(row,textvariable=host.performance,values=list(performance),state="readonly",width=19).pack(side="left",fill="x",expand=True)
        ttk.Label(row,textvariable=host.window_stats,style="PanelMuted.TLabel").pack(side="right",padx=(8,0))
        ttk.Label(card,textvariable=host.sensor_label,style="PanelMuted.TLabel",wraplength=350).pack(anchor="w",pady=(3,7))
        self.device_button(card,"Đo tài nguyên",host.measure_resources).pack(fill="x",pady=(0,5))
        self.device_button(card,"Đọc nhiệt / RAM",host.sample_resources).pack(fill="x")
        # Use real live sessions, not a PC app launcher or fabricated application list.
        outer,card=panel(content,"Phiên hoạt động")
        outer.pack(fill="x",pady=(0,8))
        table=ttk.Frame(card,style="Panel.TFrame");table.pack(fill="x")
        self.tree=ttk.Treeview(table,columns=("app","quality","size","fps","state"),show="headings",height=4,selectmode="browse")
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
        self.focus=ttk.Button(actions,text="Đưa lên trước",image=self.icons["focus"],compound="left",style="Panel.TButton",
                              command=lambda:self.selected_action("focus"))
        self.focus.pack(side="left")
        self.minimize=ttk.Button(actions,text="Thu nhỏ",image=self.icons["minimize"],compound="left",style="Panel.TButton",
                                 command=lambda:self.selected_action("minimize"))
        self.minimize.pack(side="left",padx=6)
        self.end=ttk.Button(actions,text="Đóng phiên",image=self.icons["close"],compound="left",style="Panel.TButton",
                            command=lambda:self.selected_action("close"))
        self.end.pack(side="left",padx=(0,6))
        ttk.Button(actions,text="Xuất báo cáo",command=host.export_ultra_report).pack(side="right")
        self.advanced_body=top
        self.advanced=ttk.Button(content,text="Hiện cài đặt nâng cao",image=self.icons["tune"],compound="left",style="Panel.TButton",
                                 command=self.toggle_advanced)
        self.advanced.pack(anchor="w",pady=(0,8))
        self.advanced_open=False
        footer=ttk.Frame(body);footer.pack(fill="x",pady=(8,0))
        error=ttk.Label(footer,textvariable=host.error_text,style="Error.TLabel",wraplength=840)
        error.pack(fill="x",pady=(4,0))
        status=ttk.Label(footer,textvariable=host.status,style="Muted.TLabel",wraplength=840)
        status.pack(fill="x",pady=(3,0))
        footer.bind("<Configure>",lambda e:(error.configure(wraplength=max(150,e.width-10)),
                                             status.configure(wraplength=max(150,e.width-10))))
        self.update_selection()
        self.tick()
    def toggle_advanced(self):
        self.advanced_open=not self.advanced_open
        if self.advanced_open:
            self.advanced_body.pack(fill="x")
            self.advanced.configure(text="Ẩn cài đặt nâng cao")
        else:
            focused=self.host.focus_get()
            if focused and str(focused).startswith(str(self.advanced_body)+"."):
                self.advanced.focus_set()
            self.advanced_body.pack_forget()
            self.advanced.configure(text="Hiện cài đặt nâng cao")
    def device_button(self,parent,text,command,**kw):
        b=ttk.Button(parent,text=text,command=command,**kw);self.device_controls.append(b);return b
    def wheel(self,event):
        delta=event.delta
        if delta:self.canvas.yview_scroll(-1 if delta>0 else 1,"units")
        return "break"
    def selected(self):
        ids=self.tree.selection()
        return self.row_keys.get(ids[0]) if ids else None
    def selected_action(self,action):
        key=self.selected()
        if key is None or key[0]!=self.host.serial.get() or key not in self.host.processes:return
        if action in ("focus","minimize") and key[1]!="audio-only":self.host.window_action(key,action)
        elif action=="close":self.host.request_close_stream(key,parent=self.host)
    def update_selection(self):
        key=self.selected()
        for button in (self.focus,self.minimize):
            button.state(["!disabled"] if key and key[1]!="audio-only" else ["disabled"])
        self.end.state(["!disabled"] if key else ["disabled"])
    def tick(self):
        h=self.host
        if h.exiting:return
        serial=h.serial.get();ready=h.states.get(serial)=="device" and bool(h.adb and h.scrcpy)
        for b in self.device_controls:b.state(["!disabled"] if ready else ["disabled"])
        a,b,c=connection_counts(h.states)
        state=f"{a} sẵn sàng  ·  {b} chờ cấp quyền  ·  {c} ngoại tuyến" if h.adb and h.scrcpy else "Thiếu công cụ ADB / scrcpy · giải nén đầy đủ ZIP"
        if h.busy:state+="  ·  Đang xử lý"
        self.connection_text.set(state)
        self.connection_label.configure(foreground=GREEN if ready else MUTED)
        self.catalog_text.set(catalog_summary(h.packages,h.catalog) if h.loaded_serial==serial and serial else "Chưa đồng bộ ứng dụng")
        self.primary.configure(text="Về Desktop Android" if (serial,h.desktop_package) in h.processes else "Mở Desktop Android")
        # A running process does not establish that the host is audibly playing.
        audio_status=h.audio_status.get().casefold()
        self.audio_label.configure(foreground=RED if audio_status.startswith(("lỗi","không khởi động")) else BLUE)
        rows=session_rows(h.processes,h.session_configs,h.catalog,serial,h.desktop_package,h.terminate_deadlines)
        sig=(serial,tuple((key,values) for key,values in rows))
        if sig!=self.signature:
            self.signature=sig;selected=self.selected();self.tree.delete(*self.tree.get_children());self.row_keys={}
            for i,(key,values) in enumerate(rows):
                item=self.tree.insert("","end",values=values,tags=("odd" if i%2 else "even",));self.row_keys[item]=key
                if key==selected:self.tree.selection_set(item)
            self.empty.set("Trạng thái tiến trình cục bộ; FPS là giới hạn cấu hình, không phải số đo." if rows else "Chưa có phiên · chọn Mở Desktop Android.")
            self.update_selection()
        h.after(700,self.tick)
