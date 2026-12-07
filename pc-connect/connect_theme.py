"""A consistent high-contrast dark desktop design system; no platform-native white inputs."""
import platform
import tkinter as tk
from tkinter import ttk
BG="#091525"; PANEL="#122438"; SURFACE="#192e46"; BORDER="#304861"
FG="#edf4fc"; MUTED="#a5b8cc"; ACCENT="#2477e8"; BLUE="#82bfff"; GREEN="#8be1b7"; RED="#ffb2a7"
FONT="Helvetica Neue" if platform.system()=="Darwin" else "Segoe UI" if platform.system()=="Windows" else "Arial"
def configure_theme(root):
    root.configure(bg=BG)
    style=ttk.Style(root)
    style.theme_use("clam")
    style.configure(".",font=(FONT,11),background=BG,foreground=FG)
    style.configure("TFrame",background=BG)
    style.configure("TLabel",background=BG,foreground=FG)
    style.configure("Panel.TFrame",background=PANEL)
    style.configure("Panel.TLabel",background=PANEL,foreground=FG)
    style.configure("PanelTitle.TLabel",background=PANEL,foreground=FG,font=(FONT,14,"bold"))
    style.configure("PanelMuted.TLabel",background=PANEL,foreground=MUTED,font=(FONT,10))
    style.configure("Muted.TLabel",background=BG,foreground=MUTED,font=(FONT,10))
    style.configure("Error.TLabel",background=BG,foreground=RED,font=(FONT,11))
    style.configure("TButton",padding=(11,7),background=SURFACE,foreground=FG,bordercolor=BORDER,
        lightcolor=SURFACE,darkcolor=SURFACE,relief="flat",borderwidth=1,anchor="center")
    style.map("TButton",background=[("disabled",PANEL),("pressed","#244260"),("active","#294763")],
        foreground=[("disabled","#8094aa")],bordercolor=[("focus",BLUE)])
    style.configure("Primary.TButton",font=(FONT,16,"bold"),background=ACCENT,foreground="#ffffff",
        bordercolor="#4b9aff",lightcolor=ACCENT,darkcolor=ACCENT,padding=(14,10))
    style.map("Primary.TButton",background=[("disabled","#25374b"),("pressed","#1252b5"),("active","#3388fa")],
        foreground=[("disabled","#94a7bb")],bordercolor=[("focus","#a5d1ff")])
    style.configure("TCombobox",fieldbackground=SURFACE,background=SURFACE,foreground=FG,
        arrowcolor=FG,bordercolor=BORDER,lightcolor=SURFACE,darkcolor=SURFACE,padding=7)
    style.map("TCombobox",fieldbackground=[("readonly",SURFACE),("disabled",PANEL)],
        foreground=[("readonly",FG),("disabled",MUTED)],selectbackground=[("readonly",SURFACE)],
        selectforeground=[("readonly",FG)],arrowcolor=[("disabled",MUTED)])
    root.option_add("*TCombobox*Listbox.background",SURFACE)
    root.option_add("*TCombobox*Listbox.foreground",FG)
    root.option_add("*TCombobox*Listbox.selectBackground",ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground","#ffffff")
    root.option_add("*TCombobox*Listbox.font",(FONT,11))
    style.configure("TEntry",fieldbackground=SURFACE,foreground=FG,insertcolor=FG,bordercolor=BORDER,padding=6)
    for name,bg in (("TCheckbutton",BG),("Panel.TCheckbutton",PANEL)):
        style.configure(name,background=bg,foreground=FG,indicatorcolor=SURFACE,indicatorrelief="flat",
            indicatorbackground=SURFACE,bordercolor=BORDER,padding=(2,4))
        style.map(name,background=[("active",bg)],foreground=[("disabled",MUTED)],indicatorcolor=[("selected",ACCENT)])
    style.configure("Treeview",background=PANEL,fieldbackground=PANEL,foreground=FG,rowheight=29,
        bordercolor=BORDER,lightcolor=PANEL,darkcolor=PANEL,borderwidth=0,font=(FONT,11))
    style.configure("Treeview.Heading",background=SURFACE,foreground=FG,relief="flat",
        bordercolor=BORDER,padding=(8,7),font=(FONT,10,"bold"))
    style.map("Treeview",background=[("selected","#24518c")],foreground=[("selected","#ffffff")])
    style.map("Treeview.Heading",background=[("active","#294763")])
    style.configure("Vertical.TScrollbar",background=SURFACE,troughcolor=PANEL,bordercolor=PANEL,
        arrowcolor=MUTED,lightcolor=SURFACE,darkcolor=SURFACE)
    style.configure("TNotebook",background=BG,borderwidth=0)
    style.configure("TNotebook.Tab",background=PANEL,foreground=MUTED,padding=(16,9),borderwidth=0)
    style.map("TNotebook.Tab",background=[("selected",SURFACE),("active",BORDER)],foreground=[("selected",FG)])
    style.configure("TLabelframe",background=BG,bordercolor=BORDER)
    style.configure("TLabelframe.Label",background=BG,foreground=FG)
    return style
def panel(parent,title):
    outer=tk.Frame(parent,bg=BORDER,bd=0,highlightthickness=0)
    inner=ttk.Frame(outer,style="Panel.TFrame",padding=(14,12))
    inner.pack(fill="both",expand=True,padx=1,pady=1)
    ttk.Label(inner,text=title,style="PanelTitle.TLabel").pack(anchor="w",pady=(0,8))
    return outer,inner
def gradient_header(canvas,width,height):
    canvas.delete("hero")
    if width<2 or height<2:return
    for i in range(64):
        t=i/63
        c=tuple(round(a+(b-a)*t) for a,b in zip((12,27,46),(21,54,93)))
        canvas.create_rectangle(i*width/64,0,(i+1)*width/64+1,height,fill="#%02x%02x%02x"%c,outline="",tags="hero")
    canvas.create_rectangle(20,19,66,65,fill=ACCENT,outline="#69a8ff",width=1,tags="hero")
    canvas.create_rectangle(30,30,56,47,outline="#ffffff",width=2,tags="hero")
    canvas.create_line(43,47,43,54,34,54,52,54,fill="#ffffff",width=2,tags="hero")
    canvas.create_text(82,29,text="DroidDesk Connect",font=(FONT,23,"bold"),fill=FG,anchor="w",tags="hero")
    canvas.create_text(83,56,text="Android Desktop  ·  USB / Wi-Fi  ·  All-in-One",font=(FONT,11),fill="#c0d4ea",anchor="w",tags="hero")
