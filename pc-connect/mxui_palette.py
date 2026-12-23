"""Bảng lệnh Ctrl/⌘+K bằng Tk. Mọi lệnh đã có sẵn trong ứng dụng; bảng chỉ giúp tìm nhanh."""
import tkinter as tk
from tkinter import ttk
from connect_theme import BG,PANEL,SURFACE,BORDER,FG,MUTED,ACCENT,BLUE,FONT
from mxui_commands import filter_commands
class Palette:
    def __init__(self,host,commands):
        self.host=host;self.commands=commands;self.items=[];self.index=0
        win=self.win=tk.Toplevel(host);win.title("Bảng lệnh");win.configure(bg=BORDER);win.transient(host)
        win.resizable(False,False)
        frame=tk.Frame(win,bg=PANEL,padx=12,pady=12);frame.pack(padx=1,pady=1)
        self.query=tk.StringVar(master=host)
        self.entry=ttk.Entry(frame,textvariable=self.query,width=48,font=(FONT,-18));self.entry.pack(fill="x")
        self.list=tk.Listbox(frame,height=9,activestyle="none",bg=PANEL,fg=FG,selectbackground=ACCENT,selectforeground="#ffffff",
            highlightthickness=0,bd=0,font=(FONT,-16),exportselection=False)
        self.list.pack(fill="x",pady=(8,0))
        self.hint=ttk.Label(frame,text="↑ ↓ chọn · Enter chạy · Esc đóng",style="PanelMuted.TLabel");self.hint.pack(anchor="w",pady=(8,0))
        self.query.trace_add("write",lambda *_:self.render(reset=True))
        for key,fn in (("<Escape>",lambda e:self.close()),("<Down>",lambda e:self.move(1)),("<Up>",lambda e:self.move(-1)),("<Return>",lambda e:self.run())):
            win.bind(key,fn);self.entry.bind(key,fn)
        self.list.bind("<Double-1>",lambda e:self.run(self.list.nearest(e.y)))
        self.list.bind("<<ListboxSelect>>",lambda e:self.select_from_list())
        host.update_idletasks()
        w=win.winfo_reqwidth();x=host.winfo_rootx()+max(10,(host.winfo_width()-w)//2);y=host.winfo_rooty()+max(40,host.winfo_height()//6)
        win.geometry(f"+{x}+{y}");self.render(reset=True);self.entry.focus_force()
    def render(self,reset=False):
        self.items=filter_commands(self.query.get(),self.commands)
        if reset:self.index=0
        self.index=min(self.index,max(len(self.items)-1,0))
        self.list.delete(0,"end")
        for c in self.items:self.list.insert("end","  "+c["label"])
        if not self.items:self.list.insert("end","  Không có lệnh phù hợp.")
        for i,c in enumerate(self.items):
            if not c["enabled"]():self.list.itemconfig(i,fg=MUTED)
        self.mark()
    def mark(self):
        self.list.selection_clear(0,"end")
        if self.items:self.list.selection_set(self.index);self.list.see(self.index)
    def select_from_list(self):
        sel=self.list.curselection()
        if sel and self.items:self.index=sel[0]
    def move(self,step):
        if self.items:self.index=(self.index+step)%len(self.items);self.mark()
        return "break"
    def run(self,index=None):
        i=self.index if index is None else index
        if not 0<=i<len(self.items):return "break"
        c=self.items[i]
        if not c["enabled"]():
            self.host.status.set("Lệnh chưa dùng được lúc này: "+c["label"]);return "break"
        self.close();self.host.after(10,c["run"]);return "break"
    def close(self):
        if self.win.winfo_exists():self.win.destroy()
        return "break"
