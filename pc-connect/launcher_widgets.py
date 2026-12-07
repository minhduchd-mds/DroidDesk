"""Dark Tk labels for launcher icons; avoid macOS Aqua button painting."""
import tkinter as tk
from desktop_design import BG,PANEL,FG,MUTED,ACCENT
def icon_tile(parent,label,icon,command,small=False,running=False):
    tile=tk.Frame(parent,bg=BG,takefocus=True,highlightthickness=1,highlightbackground=BG,highlightcolor=ACCENT,bd=0)
    img=tk.Label(tile,image=icon or "",text="" if icon else "◇",bg=BG,fg=FG,font=("Arial",24))
    img.pack(pady=(4,2))
    name=tk.Label(tile,text=label,wraplength=90 if small else 120,bg=BG,fg=FG,font=("Arial",10 if small else 11))
    name.pack(pady=(0,3))
    if running:tk.Label(tile,text="●",bg=BG,fg=ACCENT,font=("Arial",8)).pack()
    def paint(color):
        tile.configure(bg=color,highlightbackground=color)
        for child in tile.winfo_children():child.configure(bg=color)
    def activate(event=None):
        command()
        return "break"
    def leave(event):
        x,y=tile.winfo_pointerxy()
        if not (tile.winfo_rootx()<=x<tile.winfo_rootx()+tile.winfo_width() and tile.winfo_rooty()<=y<tile.winfo_rooty()+tile.winfo_height()):paint(BG)
    for widget in [tile,*tile.winfo_children()]:
        widget.bind("<Enter>",lambda e:paint(PANEL))
        widget.bind("<Leave>",leave)
        widget.bind("<Button-1>",activate)
        widget.bind("<Return>",activate)
        widget.bind("<space>",activate)
    return tile
def bind_menu(tile,callback):
    for widget in [tile,*tile.winfo_children()]:
        widget.bind("<Button-3>",callback)
        widget.bind("<Control-Button-1>",callback)
