"""OMUI Cloud Blue tokens and Tk/ttk presentation primitives for Connect."""
import platform
import tkinter as tk
from tkinter import ttk
BG="#f5faff"; PANEL="#ffffff"; SURFACE="#edf5ff"; BORDER="#cfdeee"
FG="#14243c"; MUTED="#435875"; ACCENT="#155bd7"; BLUE="#155bd7"; GREEN="#126a52"; RED="#ac3049"
FOCUS="#2166db"; SHADOW="#e4eef9"; DISABLED="#667891"
HERO_RADIUS=30; CARD_RADIUS=20; BUTTON_RADIUS=15
FONT="Helvetica Neue" if platform.system()=="Darwin" else "Segoe UI" if platform.system()=="Windows" else "DejaVu Sans"
def configure_theme(root):
    root.configure(bg=BG)
    style=ttk.Style(root)
    style.theme_use("clam")
    rounded_buttons(root,style)
    style.configure(".",font=(FONT,11),background=BG,foreground=FG)
    style.configure("TFrame",background=BG)
    style.configure("TLabel",background=BG,foreground=FG)
    style.configure("Panel.TFrame",background=PANEL)
    style.configure("Panel.TLabel",background=PANEL,foreground=FG)
    style.configure("PanelTitle.TLabel",background=PANEL,foreground=FG,font=(FONT,14,"bold"))
    style.configure("PanelMuted.TLabel",background=PANEL,foreground=MUTED,font=(FONT,10))
    style.configure("Muted.TLabel",background=BG,foreground=MUTED,font=(FONT,10))
    style.configure("Error.TLabel",background=BG,foreground=RED,font=(FONT,11))
    style.configure("TButton",padding=(12,8),background=BG,foreground=FG,bordercolor=BORDER,
        lightcolor=SURFACE,darkcolor=SURFACE,relief="flat",borderwidth=1,anchor="center")
    style.map("TButton",foreground=[("disabled","#667891")],bordercolor=[("focus",BLUE)])
    style.configure("Primary.TButton",font=(FONT,13,"bold"),background=BG,foreground="#ffffff",
        bordercolor="#155bd7",lightcolor=ACCENT,darkcolor=ACCENT,padding=(15,11))
    style.map("Primary.TButton",foreground=[("disabled","#435875")],bordercolor=[("focus","#2166db")])
    style.configure("Panel.TButton",background=PANEL)
    style.configure("TCombobox",fieldbackground=SURFACE,background=SURFACE,foreground=FG,
        arrowcolor=FG,bordercolor=BORDER,lightcolor=SURFACE,darkcolor=SURFACE,padding=7)
    style.map("TCombobox",fieldbackground=[("readonly",SURFACE),("disabled",PANEL)],
        foreground=[("readonly",FG),("disabled",MUTED)],selectbackground=[("readonly",SURFACE)],
        selectforeground=[("readonly",FG)],bordercolor=[("focus",FOCUS)],arrowcolor=[("disabled",MUTED)])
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
    style.configure("Treeview",background=PANEL,fieldbackground=PANEL,foreground=FG,rowheight=31,
        bordercolor=BORDER,lightcolor=PANEL,darkcolor=PANEL,borderwidth=0,font=(FONT,11))
    style.configure("Treeview.Heading",background=SURFACE,foreground=FG,relief="flat",
        bordercolor=BORDER,padding=(8,7),font=(FONT,10,"bold"))
    style.map("Treeview",background=[("selected","#155bd7")],foreground=[("selected","#ffffff")])
    style.map("Treeview.Heading",background=[("active","#e0eeff")])
    style.configure("Vertical.TScrollbar",background=SURFACE,troughcolor=PANEL,bordercolor=PANEL,
        arrowcolor=MUTED,lightcolor=SURFACE,darkcolor=SURFACE)
    style.configure("TLabelframe",background=BG,bordercolor=BORDER)
    style.configure("TLabelframe.Label",background=BG,foreground=FG)
    return style
def rounded_image(root,fill,line,radius=BUTTON_RADIUS,focus=False):
    """Transparent rounded edges, unconstrained middle for ttk 9-slice stretching."""
    width=height=radius*2+5
    image=tk.PhotoImage(master=root,width=width,height=height)
    for y in range(height):
        dy=max(radius-y,0,y-(height-1-radius))
        dx=0
        while dx*dx+dy*dy<radius*radius and (dx+1)**2+dy*dy<=radius*radius:
            dx+=1
        inset=radius-dx
        image.put(line,to=(inset,y,width-inset,y+1))
        stroke=2 if focus else 1
        iy=y-stroke
        if 0<=iy<height-2*stroke and width>2*(inset+stroke):
            r=radius-stroke
            yd=max(r-iy,0,iy-(height-2*stroke-1-r))
            inner=max(0,r-int((max(0,r*r-yd*yd))**.5))+stroke
            image.put(fill,to=(inner,y,width-inner,y+1))
    return image

def rounded_buttons(root,style):
    if getattr(root,"_omui_buttons",None):
        return
    root._omui_buttons=[]
    for name,element,colors in (
        ("TButton","OMUI.Secondary", (SURFACE,"#e0eeff","#dbeaff","#f1f5fb",BORDER)),
        ("Primary.TButton","OMUI.Primary",(ACCENT,"#194fb9","#0e45a9","#e1ebf8",ACCENT))):
        normal,hover,pressed,disabled,line=colors
        # Keyboard focus has a distinct ring independent of mouse hover.
        images=[rounded_image(root,c,b,focus=f) for c,b,f in
                ((normal,line,False),(hover,line,False),(pressed,line,False),(disabled,BORDER,False),
                 (normal,"#081f46" if name.startswith("Primary") else FOCUS,True))]
        root._omui_buttons.extend(images)
        default,active,down,off,focused=images
        style.element_create(element,"image",default,("disabled",off),("focus",focused),
                             ("pressed",down),("active",active),border=BUTTON_RADIUS+1,padding=0,sticky="nsew")
        style.layout(name,[(element,{"sticky":"nsew","children":[
            ("Button.padding",{"sticky":"nsew","children":[
                ("Button.label",{"sticky":"nsew"})]})]})])

def rounded_rect(canvas,x0,y0,x1,y1,r,**options):
    r=max(0,min(r,(x1-x0)/2,(y1-y0)/2))
    points=(x0+r,y0,x1-r,y0,x1,y0,x1,y0+r,x1,y1-r,x1,y1,
            x1-r,y1,x0+r,y1,x0,y1,x0,y1-r,x0,y0+r,x0,y0)
    return canvas.create_polygon(points,smooth=True,splinesteps=20,**options)

def panel(parent,title):
    outer=tk.Canvas(parent,bg=BG,bd=0,highlightthickness=0,height=64)
    inner=ttk.Frame(outer,style="Panel.TFrame",padding=(0,0))
    window=outer.create_window((17,13),anchor="nw",window=inner)
    ttk.Label(inner,text=title,style="PanelTitle.TLabel").pack(anchor="w",pady=(0,9))
    def draw(event=None):
        width=outer.winfo_width()
        if width<36:return
        inner_width=width-34
        if int(outer.itemcget(window,"width"))!=inner_width:
            outer.itemconfigure(window,width=inner_width)
        height=inner.winfo_reqheight()+31
        if int(outer.cget("height"))!=height:outer.configure(height=height)
        outer.delete("card")
        rounded_rect(outer,1,3,width-1,height-1,CARD_RADIUS,fill=SHADOW,outline="",tags="card")
        rounded_rect(outer,1,0,width-1,height-5,CARD_RADIUS,fill=PANEL,outline=BORDER,tags="card")
        outer.tag_lower("card")
    outer.bind("<Configure>",draw)
    inner.bind("<Configure>",draw)
    return outer,inner

def gradient_header(canvas,width,height):
    canvas.delete("hero")
    if width<2 or height<2:return
    r=min(HERO_RADIUS,(height-5)/2)
    rounded_rect(canvas,1,3,width-1,height-1,r,fill=SHADOW,outline="",tags="hero")
    rounded_rect(canvas,1,0,width-1,height-5,r,fill="#edf5ff",outline=BORDER,tags="hero")
    for x in range(2,width-1):
        dx=max(r+1-x,0,x-(width-r-1))
        inset=max(1,r-(max(0,r*r-dx*dx))**.5)
        t=x/max(width-1,1)
        c=tuple(round(a+(b-a)*t) for a,b in zip((237,245,255),(231,250,253)))
        canvas.create_line(x,inset+1,x,height-6-inset,fill="#%02x%02x%02x"%c,tags="hero")
    rounded_rect(canvas,19,17,66,62,13,fill=ACCENT,outline="",tags="hero")
    rounded_rect(canvas,29,28,56,46,3,fill="",outline="#ffffff",width=2,tags="hero")
    canvas.create_line(42,46,42,53,35,53,50,53,fill="#ffffff",width=2,tags="hero")
    canvas.create_text(81,27,text="DroidDesk Connect",font=(FONT,22,"bold"),fill=FG,anchor="w",tags="hero")
    canvas.create_text(83,51,text="OMUI Cloud Blue  ·  Android Desktop",font=(FONT,11),fill=MUTED,anchor="w",tags="hero")

# OMUI glyphs rasterized for Tk; no runtime renderer dependency.
ICON_PNG = {
    'desktop': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAABlUlEQVR42rWUPWtUURCGn/fuBkKiIBFBwVolpVjY+oEigr2lvbV/RFAQrAV/gViJqGyjrVgoQSTRRtCYbJbs7mPhrNzcDaKoA8P5mjnzzntmDvwjSXuhNt29Xzonk7lNNX+NSE0S1dPACuBvIBsmef4ThNqrxU116p/JHTVqM+MF9bX6QD2qHlcPqMulB9Vj6iF1pfSWOlb7AE0L6gjYTPIRWAdWgTOlq0k2gEvAC+Ak8A4Yz5z7Hb4WCuER4BkwqWAj9TDwHngEfAZOtAnrdx8vyVSd1MUPgSXgMtAkGQCDouJ8BaKbmkAq5x7wFrgGXADWfvh6Q91QLwJfym4OUQ/YSjIGPgGn9qm1p8Bt4CVwbk8dqb0kE3VQl92rALtlMwamwCKwDexUuleBK1V3E9SmauGs+kbdVL+p26Uz2VKH6k6dr6vXW601B79fuqQuqPfVVzVfbJ03+76a2iSZFkezlFBHwDjJbivdPT77Nq7aq/GuulbVa80fF6qm2+T9zregOq3xCfAVGBbZy8CHQmoS+R/yHWsXfg77DG5AAAAAAElFTkSuQmCC',
    'reconnect': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAAChUlEQVR42q2TT0hUURTGv3vve+pMOobOexblrqaaCFzUwiAMpIgIguCF49MxWhgULWpju2FaGYEbsUXgIv8EOouMClwItooWhiA1z1HJrOkPzmQ2ieOMc99pMePopFRG3/Ic7rkf5/sd4L8rEOAIEC8sEkOAOAwSuR7b/mCDxLbqa41K3+srbl/4LgCgdUxda2stszX65S/1+qX3R9bd/+oc4PBm7XImToLjAgLEcf/oqmaGr+r+2Y+MME7pxAhsOaH5Z99pvrAfQWbDGBSFg9a1xIgWEWS23jzdzlRXF5EckOkfxyQlqyETtSB7mDu1B1rTVBtCF+VGZ8r6WsnBmJLSzHALK3K1yWS8If7w8MCGj6IAXrrNyBPhrHrqbnwTjwdZNwwSCDGZHwRbhLmzwiSZrKXUd/AiV4+7MeKK7/d04zMEvoVs7KpR4p2eZ27T6mJc5HYWAgribB1Tq5ZLT5DNuIQtuVKsqrTy6lOv9ytADGD0u5C3xYXeMFGVESUqk9ImIfhCvydauOxsAkwzIy2aGekAgH3Xp4rzMIKY1mQdJ3VHlFPG4pw+KKpjTjOtjjWEeCHGMiHK9t6obJ48P9PpSSHIbISYBBjF+g69YKups1xxOAB6jMzKEIAzAAAvcvHlopzv9z6SS3O3FHXnkOafvl1hjO8BgN3nxpy6OVkPR1k7MR4uX1B9JFNRIkpv5ijIbBgkYn3eO3Zq8RogboqS0qjbtOZXy8vmoTpHINMxLL89PTPsSYErOuMo2cRR1hmTMAZFrP/gPc0Y7WGO6lMQTg9gJzIy+Xyh94CVp46sSQDqHw52cOvDDBDPopBLfIub20LEYJBAHSmoG1X+8tE/K8/hT/ziC9bxOSp8AAAAAElFTkSuQmCC',
    'focus': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAACcklEQVR42o1Uz0tUURT+zr3vvRlLS+eHRRCUmJHVJnKf7oNcTGYTCLWI2vQnTLMNjFZGUJJIQk79Ay0a2gQuxZwpzYQIMmZGk5xxfrx3vxZPmFEbpwN3cQ/nfud837nnCJoaBQeaEC0tQdU6JrErpnnW2KwTOj4UlGKOrOhdcRLoYmEy+qfRp/Y81gAkfOPzUPehgW96o1BQFW5ouvUDr6C8Yr47np1AghbgV2btKvVnjwLgKe09ArEKmAc02oaQgAeIptAj3e0TYrc/ia4sPcshOY/YrK4DJZMGSBoAIMWmW5rLz5x/+y/W3XdWjrFSfmxIp04tRg0A4dFPd8M3s+M7DRFAHfYFpURuLb2Mji7c8+lTu1U3BBEFRdaB+n3BlegrAg77nVcioNc7F7cj8eU3Ohgek2DXRDSeuY8UjLiVfa2vi00WIbK5c1EEiutR9ohSl0zp13fWSsuA3O6PLdpiWUaaAVGgAJ8mBK6QwfXps9ncdO9pQmrGuLO5V+cuZ1IXqh4CZZKmEchq8qltaDsSGV08AysocKuTotTXyEimDw4gpnJK7A4Fb2s/kAAkRPmj8WVctPNURIYBwgjLQjriBBThQew2sLb13pJKFkgopGLGqksEGzQlQJifwYvQyMJHy2nvhNmm0FjQ2sB4RkmNHgNu/sfaPD4Mun5iodUwLGui265iLB3E1GB5/fXFLP7L/OEVH/GhHB27dsRh5zsRhFgrpwk4ABraTKMCHYrVUjrX2zeNTEqQuu41aCQEiM0p+R2NpYcYOPlctD1AUyNQ3wICeKRoobeKpJgDNkSr/dOC4D6wGBT6cfDSSorZ6/oLTRIeL8NDJ4QAAAAASUVORK5CYII=',
    'minimize': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAAB/klEQVR42rWUv05UQRSHvzNz74UlKBAUEhNjYiTIYmiIPYmPYBYTtyCxtLSzMNe18AH0EQALboKFL0BtbRYapNFEsmjimgW8d2aOxbLC/oFY4OnmzJwvv/PLOQOXFNKXSVND/aVABlR6Lk9yZZSahPOxqZp/ltDz9owiFRCdePTxZjxyY5b8p6I9igUlGRXnjr/+WJ3d7tScgioblmzZX6vuLIsdXkOLGA0DOlcEgWiEUDTTg/XyK1I11CRImwq3VraGDovpfUy0we/8hU+SyOD8WUwgsoamFxl7KDZ5K/7o9v7a3T3S1EQnmrV5uDsUJflV9cfvD7KFbxfZM/lke9MUvHHIFLBHfV7+GiaJV1CP2Cuk6QWmq2jhxkDE2OA62ajPAoBaLUxW609tNLaoRTMgKtgRwR19acxQM5+tB9BwamJ0wYjdAV0EPIgIaoIwTj0TonmVnsruo4iibX+/r889O7e5lR2rAcTE2gfS3AqxE1UO2yPxKaE873oYhpo4X/gjY2wIGmwfaHhiuHCtXEWiBeAD2b18gJgAEBs7J3HJ4Fq/AChXtGsgrz+uP5eh8dehaO6jwQzcRYw3yei05s13jfVyFdSAhL4VmaruPNCodB/fUgKmT1FcEoLbbazOZJ1h7qwJ3bDL+kYqG5ZyRdjaGlyxtAR1lEw8/yP+ALaFz+D5HmB7AAAAAElFTkSuQmCC',
    'close': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAACbElEQVR42rVUz0tUURT+zr13njM6mYFNtJCgTaSkIyi0swhiSkgo3iD1B/QP1KJFPWbTro39A62K5oUGkgljVNBWUkcnWogEBWmbfjim7917TotxRMeUiDpwN/ee77vf+Qn8I6PGiwBQXb5P+4EWwk4poMB7OgQI1J8qaPTd+lkAIkAedZ3vaEslT6y6SEhkhzIhkpT2KHL20+W3E+/qGABQAFD0fU2AhD0X82nPW1x3tqRFTWnSJbV5NOmShpqKnC0lla48yebuECAS1JSRbKp6cGyg6UBb87JSVLQbuK3TbLDuIkdeAgC0RLEjL7FhLLewuuKRub9mcTw/N74UBIEym/FJsT3RBIfWSHhsuDL5GQBeDgyYs69LFgB8QIeAA4CnvZdGrbgRSkgGwFJXpUKmHv+GNpJy4hSjNQBU/6nBg1+/4/1odvCmdZhvNvTiKvOZmdmJOUjUBtJkhGwd31glIgVXAHiw3PeNhW8AfD9p8MqCRzrM8kIBYOYagRWmvYi2lbPAzFIGyEsonY4Z833T0/Fe/o29IMSkAGCsZ6jNaPWGBfeqcTycNuZx2JvrBgClxACAISV17FaO1pylFAwBsgYAK+Zj9VCUOZ0vPy8DQDGbK69z+wcAsKSqBsKxI72L6CiScQQrIHQDGL9eC6Ncf8/PTFa2KT/pKaMY9gcA+J2dtc4t+r7Oh6ErZi/catWJu1UXL4tAgaBFhGtVIAURBpFr0ebIqo0f+rOT1wRQBPCuERnrzZ1LKNP/01oRkp05FOImY0icLA7NPAu3jZjsyLz8Zhv89Rop+r4+vLKyL+GXTEbyYejwP+wXd3gNmwwktVAAAAAASUVORK5CYII=',
    'tune': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAACaUlEQVR42rWUT2iUVxTFf+e9byaNJtUxiViMlW60NUsVKi2I0LXQxRTMaKGLLgtduXQcEAQ3XbkpWKig0kzXusxSV13UZiJCWwqFgAmY+Cd/vsz3jotvJn/U4Mq7vJx373nnnntha5yezmg6bMs1Hag7bsthcXo64z1GM4A1dn72u/0XOqc22AEjk7NnRhudcwB9ZnsnZw6PNjo/Up+KgAB637hskJ18tSj8DVgfDQ9XS4C+x1wpcTMRoGp/GSpDP+3ZdXIYMFgBrA0GIYuS9oBcHXmeenq8FFrcyj/JS2nt2drS8svlfi5QJ4A8Nn7geojVXKp8PdKYPfvfr2dWS4iC6YldW3Xv2Rdx94GBsYF4ovxyO2xR3oeA55I+VEpjb5Xy5xPr+xqdz0W8mPIXD7DbNH2YFkWgTQIrS+Fbp+7HTvn0wu2JG8fqf1XBck/M0hZWjNk8eE6xctDwEEg0UQAZYO7OpwsU+f9J/AnwdGU1A1mkXKRES4n6TGX+5pG/TXEJp0NZnl2gpURrY2qlyQwVwQcAc4PH1/Y1Ho9b8Svi4NGRxqOTtCfWwZLTovOloiBf6T/eUkgGjCkFbasIdH9QrOxF4Z/gdK3EyE4hg6Aug3Fzajt61AH4zam7Dv4E6XrfKgplM1ULv7PQeOf+wMKtY3+QuvfcXfl3/tZnv1OfqeyEf71QAaRNVs0gVEhhbdsyy+5hdyqkGng3QLGyIFqthDRkXKOljQYpMaDqUMV5VD/XM+RlAUa+EdADgNrgancOwNwFHgHwZCIBRKeHzpd/eVo7ulwurfyerknd8e2HberNw/basXsFAPoEhCaW4UsAAAAASUVORK5CYII=',
    'usb': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAACAUlEQVR42rWUPWiTURSGn3Pv9+WvJdGYRAodtWLdrD907CIuusgHTdqSQdTN2S04FlyKm4Obis2g4FIRLC7iH6VQTKx2MQiKxKFatPHLd4+DbanG9GfwTJfznnt4ec97Dvz/UMkWF0/0B0+TANnx1yf7g0ayW7XpyFQqBqAwulCwvv+8lcgO9V18lfJM6llovw4DEKjdvtFaRPgWjVCM/dnu2XjvnNE6EI8cqk4iXf5y8/A30EhwUbd6ryNTOyIAYShx3xqj0r6XK9WWJZa2UbuZ2CUjFU/MFOJ9EHUPBX2p4fc5sf61/qCRpIoDlS0nBZAde5vOjy9qrjg/uo7kinMHC+X3um+ifuy34NN2W0YSj3SN1waueBZAnDoq2vGvk14wbakGLj/25jY2eY72j7sKkXiJ07jW50zTHF+aGWhtr1E1cABeT/o8Gk5ivbNivTLKfVrtU0szA61CsTa8lTn/1ssA5Er16/lS/cWGVmO1vvzEku4vLYxsNqfXtc8Qlt5Zg5BRjQRV4RJeuNJYjblV54wf35Eh6UV5MtIGPopNHeg78yDJDQk9WTkqfsrg5BMAg+i/xf7TCpIpz6djuueRKHvVtR6LjV1wUTjZvHXoChU1XBW3owsAkA9me/MT7+4Uyo35XKl+efNy7+qcdLsQW/uoW7MAwyBKDaEqHcv7C6xGvrOs28cHAAAAAElFTkSuQmCC',
    'audio': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAACU0lEQVR42r1Uu08UcRD+ZnaXxT1B8fbO0xiN0YOEEEy0MBaEaAPGxmaNeBJMfDQ2/gEm55U2JpYWNkYE7xq1oDBRRC000eQK5QSNNBKELA9Pedzt/n5jc4IQxQfGqSbz+GYyM98A/0+E1o6RFl4juBCkEtzab1aMqyYvVZRKspc1ABIQSezkUMbdlniK9mEbEABphpc1tpx74azszFwEIpKKptB+1Y5F23vZ3nBUzU/P1daUI0VQCSIAkQ5ThdtuqjDld1MX0sLIkF5EjB5/uRWOA2OOXKmy74gORknpW0L6igrsxHRu16eazsGoFZR3E9uO6cQfqln/iN/T0AdPDAYANzXUwnZ0mMs8CsvKC8LH/s36Fg35QIRq7TABQJVSzZYTfyZUfqtnx++C9cVlMyKWBHQQAfgwVHmPfyN5ChAi0g4E2ggDDQCTyaYBXfry3IB1iYiyBNmL1n4TOVIMAKIVQYcahpmfSPa+BgB4YGjIstVkSIsEMwBqhVGCEK/YmjlGVoRJZCz2vvOz2/nmAnKkyGQFgJRpMQDEOwYPGE6iTYQuQ+k2EN5h4KBCWtgEAL+74cmmjlf7TXNdLekwAbP6upsq1EPhAYhCntMCAFRFY2p+4rTBNCXWxrO6NHMGgOARjB8e2WYvv1PbTh/Y2inhQlgO1PZirmnqm989UbgPNtb7pXwLGj1BhvTSHXlZAwDQ6NF4hkaw71pzvPFQjxCSkbq6hSKE4OUYEzGC6PNSnPyIe8fU6nT5jmM7ukaqf4civ2D9T6ql0/wXX+FfvJE/kK/GsfXcrN+YBwAAAABJRU5ErkJggg==',
}

def icons_for(root):
    return {name: tk.PhotoImage(master=root,data=data) for name,data in ICON_PNG.items()}
