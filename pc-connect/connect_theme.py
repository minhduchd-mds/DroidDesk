"""A consistent high-contrast dark desktop design system; no platform-native white inputs."""
import platform
import tkinter as tk
from tkinter import ttk
from glass_art import rounded_image,line_icon
BG="#0b1726"; PANEL="#132438"; SURFACE="#1c3047"; BORDER="#30465f"
FG="#f0f5fc"; MUTED="#b3c4d8"; ACCENT="#2477e8"; BLUE="#82bfff"; GREEN="#8be1b7"; RED="#ffb2a7"
FONT="Helvetica Neue" if platform.system()=="Darwin" else "Segoe UI" if platform.system()=="Windows" else "Arial"
def configure_theme(root):
    root.configure(bg=BG)
    style=ttk.Style(root)
    style.theme_use("clam")
    style.configure(".",font=(FONT,-14),background=BG,foreground=FG)
    style.configure("TFrame",background=BG)
    style.configure("TLabel",background=BG,foreground=FG)
    style.configure("Panel.TFrame",background=PANEL)
    style.configure("Panel.TLabel",background=PANEL,foreground=FG)
    style.configure("PanelTitle.TLabel",background=PANEL,foreground=FG,font=(FONT,-16,"bold"))
    style.configure("PanelMuted.TLabel",background=PANEL,foreground=MUTED,font=(FONT,-13))
    style.configure("Muted.TLabel",background=BG,foreground=MUTED,font=(FONT,-13))
    style.configure("Error.TLabel",background=BG,foreground=RED,font=(FONT,-14))
    style.configure("TButton",padding=(10,5),background=SURFACE,foreground=FG,bordercolor=BORDER,
        lightcolor=SURFACE,darkcolor=SURFACE,relief="flat",borderwidth=1,anchor="center")
    style.map("TButton",background=[("disabled",PANEL),("pressed","#244260"),("active","#294763")],
        foreground=[("disabled","#8094aa")],bordercolor=[("focus",BLUE)])
    style.configure("Primary.TButton",font=(FONT,-16,"bold"),background=ACCENT,foreground="#ffffff",
        bordercolor="#4b9aff",lightcolor=ACCENT,darkcolor=ACCENT,padding=(14,10))
    style.map("Primary.TButton",background=[("disabled","#25374b"),("pressed","#1252b5"),("active","#3388fa")],
        foreground=[("disabled","#94a7bb")],bordercolor=[("focus","#a5d1ff")])
    style.configure("TCombobox",fieldbackground=SURFACE,background=SURFACE,foreground=FG,
        arrowcolor=FG,bordercolor=BORDER,lightcolor=SURFACE,darkcolor=SURFACE,padding=5)
    style.map("TCombobox",fieldbackground=[("readonly",SURFACE),("disabled",PANEL)],
        foreground=[("readonly",FG),("disabled",MUTED)],selectbackground=[("readonly",SURFACE)],
        selectforeground=[("readonly",FG)],arrowcolor=[("disabled",MUTED)])
    root.option_add("*TCombobox*Listbox.background",SURFACE)
    root.option_add("*TCombobox*Listbox.foreground",FG)
    root.option_add("*TCombobox*Listbox.selectBackground",ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground","#ffffff")
    root.option_add("*TCombobox*Listbox.font",(FONT,11))
    style.configure("TEntry",fieldbackground=SURFACE,foreground=FG,insertcolor=FG,bordercolor=BORDER,padding=5)
    for name,bg in (("TCheckbutton",BG),("Panel.TCheckbutton",PANEL)):
        style.configure(name,background=bg,foreground=FG,indicatorcolor=SURFACE,indicatorrelief="flat",
            indicatorbackground=SURFACE,bordercolor=BORDER,padding=(2,3))
        style.map(name,background=[("active",bg)],foreground=[("disabled",MUTED)],indicatorcolor=[("selected",ACCENT)])
    style.configure("Treeview",background=PANEL,fieldbackground=PANEL,foreground=FG,rowheight=27,
        bordercolor=BORDER,lightcolor=PANEL,darkcolor=PANEL,borderwidth=0,font=(FONT,-14))
    style.configure("Treeview.Heading",background=SURFACE,foreground=FG,relief="flat",
        bordercolor=BORDER,padding=(8,4),font=(FONT,-13,"bold"))
    style.map("Treeview",background=[("selected","#24518c")],foreground=[("selected","#ffffff")])
    style.map("Treeview.Heading",background=[("active","#294763")])
    style.configure("Vertical.TScrollbar",background=SURFACE,troughcolor=PANEL,bordercolor=PANEL,
        arrowcolor=MUTED,lightcolor=SURFACE,darkcolor=SURFACE)
    style.configure("TNotebook",background=PANEL,borderwidth=0,bordercolor=PANEL,lightcolor=PANEL,darkcolor=PANEL,tabmargins=0)
    style.configure("TNotebook.Tab",background=PANEL,foreground=MUTED,padding=(12,5),borderwidth=0,bordercolor=BORDER,lightcolor=PANEL,darkcolor=PANEL,focuscolor=BLUE)
    style.map("TNotebook.Tab",background=[("selected",SURFACE),("active",BORDER)],foreground=[("selected",FG)])
    style.configure("TLabelframe",background=BG,bordercolor=BORDER)
    style.configure("TLabelframe.Label",background=BG,foreground=FG)
    install_glass(root,style)
    return style
def install_glass(root,style):
    # Tk keeps the native button focus/keyboard semantics; only the border image changes.
    cache={}
    root._glass_assets=cache
    def image(key,colors,radius=10):
        cache[key]=rounded_image(root,*colors,radius=min(radius,7),w=24,h=24)
        return cache[key]
    states={
        "Glass":(("#243a51","#1a2d43","#40566e"),("#304b65","#233a52","#6589ac"),("#17293d","#162638","#456581"),("#18293a","#18293a","#2b4055")),
        "Primary":(("#248bfa","#1256db","#63b2ff"),("#3999fc","#2267eb","#91c9ff"),("#0878de","#0739be","#5d9ef2"),("#263e56","#18283c","#426079")),
    }
    for prefix,(normal,hover,pressed,disabled) in states.items():
        name=prefix+".border"
        style.element_create(name,"image",image(prefix,normal),
            ("disabled",image(prefix+"disabled",disabled)),("pressed",image(prefix+"pressed",pressed)),
            ("focus",image(prefix+"focus",hover)),("active",image(prefix+"hover",hover)),
            border=8,padding=0,width=1,height=1,sticky="nsew")
        style.layout(prefix+".TButton",[(name,{"sticky":"nswe","children":[("Button.padding",{"sticky":"nswe","children":[("Button.label",{"sticky":"nswe"})]})]})])
        style.configure(prefix+".TButton",padding=(9,5),font=(FONT,-14),foreground=FG,anchor="center")
        style.map(prefix+".TButton",foreground=[("disabled",MUTED),("!disabled",FG)])
    style.configure("Primary.TButton",font=(FONT,-16,"bold"),padding=(12,7))
    bg=image("card",(PANEL,PANEL,BORDER),8)
    style.element_create("Glass.card","image",bg,border=8,padding=0,width=1,height=1,sticky="nsew")
    style.layout("Glass.TFrame",[("Glass.card",{"sticky":"nswe"})])
    for tag,color in (("Ready","#8ee6a9"),("Wait","#8dcbff"),("Offline","#b6c4d5")):
        badge=image(tag,("#172b40","#172b40",BORDER),7)
        style.element_create(tag+".badge","image",badge,border=8,padding=0,width=1,height=1,sticky="nsew")
        style.layout(tag+".TLabel",[(tag+".badge",{"sticky":"nswe","children":[("Label.padding",{"sticky":"nswe","children":[("Label.label",{"sticky":"nswe"})]})]})])
        style.configure(tag+".TLabel",foreground=color,font=(FONT,-13),padding=(8,4))
    return cache

def icon(master,name,color=FG,size=19):
    root=master._root();cache=root._glass_assets;key=(name,color,size)
    if key not in cache:cache[key]=line_icon(root,name,color,size)
    return cache[key]

def panel(parent,title,symbol="info"):
    outer=ttk.Frame(parent,style="Glass.TFrame")
    inner=ttk.Frame(outer,style="Panel.TFrame",padding=(9,7))
    inner.pack(fill="both",expand=True,padx=4,pady=4)
    ttk.Label(inner,text=title,image=icon(parent,symbol,BLUE),compound="left",style="PanelTitle.TLabel").pack(anchor="w",pady=(0,5))
    return outer,inner

def gradient_header(canvas,width,height):
    canvas.delete("hero")
    if width<2 or height<2:return
    for i in range(80):
        t=i/79
        c=tuple(round(a+(b-a)*t) for a,b in zip((11,23,38),(17,41,70)))
        canvas.create_rectangle(i*width/80,0,(i+1)*width/80+1,height,fill="#%02x%02x%02x"%c,outline="",tags="hero")
    root=canvas._root();cache=root._glass_assets
    if "logo" not in cache:cache["logo"]=rounded_image(root,"#36b9ff","#1255dd","#6dcfff",radius=10,w=44,h=44)
    canvas.create_image(28,height/2,image=cache["logo"],tags="hero")
    canvas.create_image(28,height/2,image=icon(canvas,"android","#ffffff",30),tags="hero")
    canvas.create_text(58,height/2-10,text="DroidDesk Connect · All-in-One" if width>=440 else "DroidDesk Connect",font=(FONT,-23,"bold"),fill=FG,anchor="w",tags="hero")
    canvas.create_text(59,height/2+15,text="Android Desktop  ·  Windows / macOS  ·  USB / Wi-Fi" if width>=440 else "Android Desktop  ·  USB / Wi-Fi",font=(FONT,-13),fill="#c0d4ea",anchor="w",tags="hero")
