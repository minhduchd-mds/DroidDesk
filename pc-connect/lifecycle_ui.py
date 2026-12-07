"""Lifecycle task manager for Connect-owned sessions."""
import tkinter as tk
from tkinter import ttk,messagebox
from app_catalog import app_title
from lifecycle_policy import eligible_package
LABELS={"streaming":"Đang truyền","stream closed":"Đã đóng luồng","disconnected":"Mất kết nối","no matching process":"Không thấy tiến trình","process remains":"Còn tiến trình"}
class LifecycleWindow:
    def __init__(self,host):
        self.host=host;self.keys={}
        self.win=tk.Toplevel(host);self.win.title("DroidDesk · Task Manager");self.win.geometry("910x510");self.win.minsize(700,380)
        ttk.Label(self.win,text="App Lifecycle & tài nguyên",font=("Arial",18,"bold")).pack(anchor="w",padx=14,pady=(12,5))
        ttk.Label(self.win,text="Chỉ quản lý app do DroidDesk mở. RAM là PSS đo theo yêu cầu; thu nhỏ vẫn mã hóa.",wraplength=860).pack(anchor="w",padx=14)
        self.tree=ttk.Treeview(self.win,columns=("app","state","ram","pid","permission"),show="headings",selectmode="browse")
        for col,title,width in (("app","Ứng dụng",235),("state","Trạng thái",180),("ram","RAM PSS",100),("pid","PID",100),("permission","Quyền dừng",135)):
            self.tree.heading(col,text=title);self.tree.column(col,width=width)
        self.tree.tag_configure("warning",foreground="#bb6800")
        self.tree.pack(fill="both",expand=True,padx=14,pady=10)
        row=ttk.Frame(self.win);row.pack(fill="x",padx=14)
        for title,fn in (("Đo RAM / tiến trình",self.inspect),("Cho phép / thu hồi",self.permission),("Đóng luồng",self.close_stream),("Dừng hoàn toàn",self.force_stop)):
            ttk.Button(row,text=title,command=fn).pack(side="left",padx=3,pady=4)
        extra=ttk.Frame(self.win);extra.pack(fill="x",padx=14,pady=3)
        ttk.Button(extra,text="Giải phóng video (không Force Stop)",command=self.release).pack(side="left",padx=3)
        ttk.Button(extra,text="Mở lại cửa sổ",command=self.reopen).pack(side="left",padx=3)
        ttk.Label(self.win,text="Cảnh báo RAM: từ 400 MiB PSS (ngưỡng tham khảo, không phải CPU hay áp lực bộ nhớ). Chỉ media bên thứ ba đủ điều kiện được Force Stop; xác nhận từng lần.",wraplength=850).pack(anchor="w",padx=14,pady=5)
        ttk.Label(self.win,textvariable=host.status,wraplength=850).pack(anchor="w",padx=14,pady=6)
        self.refresh()
    def selected(self):
        s=self.tree.selection();return self.keys.get(s[0]) if s else None
    def refresh(self):
        if not self.win.winfo_exists():return
        chosen=self.selected();self.tree.delete(*self.tree.get_children());self.keys={}
        serial=self.host.serial.get()
        for key,rec in self.host.lifecycle.records.items():
            if key[0]!=serial:continue
            pkg=key[1];name=app_title(self.host.catalog,pkg)
            ram=rec["pss_kib"];pids=rec["pids"]
            perm="Đã cho phép" if key in self.host.lifecycle.allowed else ("Chưa cho phép" if eligible_package(pkg) else "Được bảo vệ")
            i=self.tree.insert("","end",values=(name,LABELS.get(rec["state"],rec["state"]),f"{ram/1024:.0f} MiB" if ram is not None else "—",",".join(map(str,pids)) if pids else ("—" if pids is None else "0 khớp"),perm),tags=("warning",) if rec["warning"] else ())
            self.keys[i]=key
            if key==chosen:self.tree.selection_set(i)
        self.win.after(1200,self.refresh)
    def inspect(self):
        key=self.selected()
        if key:self.host.inspect_lifecycle(key)
    def permission(self):
        key=self.selected()
        if not key:return
        value=key not in self.host.lifecycle.allowed
        if value and not messagebox.askyesno("Cho phép dừng",f"Cho phép DroidDesk đề nghị dừng {key[1]} sau khi đóng cửa sổ? Vẫn cần xác nhận mỗi lần. Chỉ áp dụng trong phiên Connect này.",parent=self.win):return
        try:self.host.lifecycle.allow(key,value);self.host.status.set("Đã cập nhật quyền dừng.")
        except ValueError as e:self.host.status.set(str(e))
    def close_stream(self):
        key=self.selected()
        if key:self.host.request_close_stream(key,parent=self.win)
    def force_stop(self):
        key=self.selected()
        if key:self.host.confirm_stop(key,parent=self.win)

    def release(self):
        key=self.selected()
        if key:self.host.release_video(key,parent=self.win)
    def reopen(self):
        key=self.selected()
        if key:self.host.reopen_video(key)
