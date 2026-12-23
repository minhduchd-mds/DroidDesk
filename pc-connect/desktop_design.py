"""Host-only Desktop Experience tokens and responsive vector wallpapers."""
import math
import mxui_tokens as mx
BG=mx.BG; PANEL=mx.SURFACE; FG=mx.TEXT; MUTED=mx.MUTED; ACCENT=mx.ACCENT
THEMES={
    "Aurora":("#14253d","#667b9c","#465f80","#253c59","#14283f"),
    "Midnight":("#101528","#413959","#49496d","#292c4e","#171e37"),
    "Forest":("#142b2c","#6a9387","#426f68","#284c4a","#183434"),
}
def mix(a,b,t):
    x=[int(a[i:i+2],16) for i in (1,3,5)];y=[int(b[i:i+2],16) for i in (1,3,5)]
    return "#"+"".join(f"{round(v+(w-v)*t):02x}" for v,w in zip(x,y))
def draw_wallpaper(canvas,width,height,theme="Aurora"):
    """Resolution-independent artwork, no network or Android capture."""
    if width<2 or height<2:return
    a,b,c,d,e=THEMES.get(theme,THEMES["Aurora"])
    canvas.delete("wall")
    for i in range(48):
        y=height*i/48
        canvas.create_rectangle(0,y,width,height*(i+1)/48+1,fill=mix(a,b,i/47),outline="",tags="wall")
    for base,amp,phase,color in ((.66,.19,0,c),(.78,.14,1.8,d),(.89,.10,3.2,e)):
        pts=[0,height]
        for j in range(49):
            x=j/48;y=base+amp*math.sin(x*math.pi*2+phase)+.035*math.sin(x*math.pi*5+phase)
            pts.extend((width*x,height*y))
        pts.extend((width,height))
        canvas.create_polygon(*pts,fill=color,outline="",tags="wall")
    canvas.tag_lower("wall")
