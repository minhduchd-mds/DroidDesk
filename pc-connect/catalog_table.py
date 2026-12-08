"""Device-scoped installed-app table; no desktop shell and no guessed labels."""
import tkinter as tk
from tkinter import ttk
from app_catalog import PKG,app_title,app_order
from connect_theme import PANEL,SURFACE,MUTED,FONT,icon
def visible_apps(packages,catalog,query,desktop,sort_name=True,descending=False):
    items=[p for p in app_order(packages,catalog,query) if PKG.fullmatch(p) and p!=desktop]
    return sorted(items,key=lambda p:(app_title(catalog,p).casefold(),p) if sort_name else p.casefold(),reverse=descending)
def can_open(pkg,serial,loaded,states,catalog,packages,busy,desktop):
    return bool(pkg and PKG.fullmatch(pkg) and pkg!=desktop and serial and serial==loaded and states.get(serial)=="device" and pkg in catalog and pkg in packages and not busy)
class CatalogTable:
    def __init__(self,host,parent):
        self.host=host;self.images={};self.serial=None;self.catalog_ref=None;self.signature=None
        self.sort_name=False;self.descending=False
        self.query=tk.StringVar(master=host)
        self.tree=ttk.Treeview(parent,columns=("name",),show="tree headings",height=3,selectmode="browse")
        self.tree.heading("#0",text="Package",command=lambda:self.sort(False))
        self.tree.heading("name",text="Tên ứng dụng",command=lambda:self.sort(True))
        self.tree.column("#0",width=410,minwidth=140,stretch=True)
        self.tree.column("name",width=350,minwidth=110,stretch=True)
        self.tree.tag_configure("even",background=PANEL);self.tree.tag_configure("odd",background=SURFACE)
        scroll=ttk.Scrollbar(parent,orient="vertical",command=self.tree.yview);scroll.pack(side="right",fill="y")
        self.tree.configure(yscrollcommand=scroll.set);self.tree.pack(fill="both",expand=True)
        self.empty=tk.Label(self.tree,text="",font=(FONT,-14),fg=MUTED,bg=PANEL,bd=0)
        self.query.trace_add("write",lambda *_:self.refresh())
    def sort(self,name):
        self.descending=not self.descending if self.sort_name==name else False;self.sort_name=name;self.refresh()
    def selected(self):
        s=self.tree.selection()
        return s[0] if s else None
    def photo(self,pkg):
        if pkg not in self.images:
            raw=self.host.catalog.get(pkg,{}).get("icon")
            try:self.images[pkg]=tk.PhotoImage(master=self.host,data=raw,format="png").subsample(4,4) if raw else icon(self.host,"android")
            except tk.TclError:self.images[pkg]=icon(self.host,"android")
        return self.images[pkg]
    def refresh(self):
        h=self.host;serial=h.serial.get();valid=serial and h.loaded_serial==serial and h.states.get(serial)=="device"
        if self.serial!=serial or self.catalog_ref is not h.catalog:
            self.serial=serial;self.catalog_ref=h.catalog;self.images.clear();self.signature=None
        items=visible_apps(h.packages,h.catalog,self.query.get(),h.desktop_package,self.sort_name,self.descending) if valid else []
        if items:self.empty.place_forget()
        else:
            message="Kết nối điện thoại để tải ứng dụng." if h.states.get(serial)!="device" else "Đồng bộ ứng dụng để hiển thị danh sách." if not valid else "Không có ứng dụng phù hợp." if self.query.get().strip() else "Chưa có ứng dụng trong danh sách."
            self.empty.configure(text=message)
            self.empty.place(relx=.5,rely=.5,anchor="center")
        sig=(serial,tuple(items),id(h.catalog))
        if sig==self.signature:return
        old=self.selected();self.signature=sig
        self.tree.delete(*self.tree.get_children())
        for i,p in enumerate(items):
            self.tree.insert("","end",iid=p,text=p,image=self.photo(p),values=(app_title(h.catalog,p),),tags=("odd" if i%2 else "even",))
        if old in items:self.tree.selection_set(old)
    def can_open(self):
        h=self.host
        return can_open(self.selected(),h.serial.get(),h.loaded_serial,h.states,h.catalog,h.packages,h.busy,h.desktop_package)
