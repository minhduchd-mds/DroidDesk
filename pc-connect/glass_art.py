"""Small original raster assets for Tk's scalable image elements; no external dependencies."""
import base64,struct,zlib,math
import tkinter as tk
def png(w,h,pixel):
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    raw=b"".join(b"\0"+bytes(c for x in range(w) for c in pixel(x,y)) for y in range(h))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")
def rgb(hexcolor):
    return tuple(int(hexcolor[i:i+2],16) for i in (1,3,5))
def rounded_image(master,top,bottom,border,radius=10,w=64,h=44):
    a,b,edge=map(rgb,(top,bottom,border))
    def pixel(x,y):
        dx=max(radius-x,0,x-(w-1-radius));dy=max(radius-y,0,y-(h-1-radius))
        d=math.hypot(dx,dy)
        alpha=max(0,min(255,round((radius+.5-d)*255)))
        t=y/max(1,h-1)
        color=tuple(round(u+(v-u)*t) for u,v in zip(a,b))
        if x==0 or y==0 or x==w-1 or y==h-1 or d>radius-1.1:color=edge
        return (*color,alpha)
    return tk.PhotoImage(master=master,data=base64.b64encode(png(w,h,pixel)),format="png")
# Original line icons in a 24-unit coordinate system.
PATHS={
"wifi":[[(2,8),(6,5),(12,3),(18,5),(22,8)],[(5,12),(9,9),(15,9),(19,12)],[(9,16),(12,14),(15,16)],[(12,19),(12,20)]],
"link":[[(10,7),(14,3),(18,3),(21,6),(21,10),(17,14)],[(14,17),(10,21),(6,21),(3,18),(3,14),(7,10)],[(8,16),(16,8)]],
"monitor":[[(3,4),(21,4),(21,17),(3,17),(3,4)],[(12,17),(12,21)],[(7,21),(17,21)]],
"usb":[[(12,3),(12,21)],[(9,6),(12,3),(15,6)],[(12,14),(6,10),(6,7)],[(12,17),(18,12),(18,9)],[(16,7),(20,7),(20,11),(16,11),(16,7)]],
"refresh":[[(20,9),(18,5),(12,3),(6,5),(3,10)],[(20,3),(20,9),(14,9)],[(4,15),(6,19),(12,21),(18,19),(21,14)],[(4,21),(4,15),(10,15)]],
"film":[[(3,4),(21,4),(21,20),(3,20),(3,4)],[(7,4),(7,20)],[(17,4),(17,20)],[(3,9),(7,9)],[(17,9),(21,9)],[(3,15),(7,15)],[(17,15),(21,15)]],
"chart":[[(3,20),(21,20)],[(6,17),(6,12)],[(12,17),(12,8)],[(18,17),(18,3)]],
"folder":[[(3,6),(9,6),(12,9),(21,9),(21,20),(3,20),(3,6)]],
"layers":[[(3,8),(12,3),(21,8),(12,13),(3,8)],[(3,12),(12,17),(21,12)],[(3,16),(12,21),(21,16)]],
"pulse":[[(2,12),(7,12),(10,5),(14,19),(17,12),(22,12)]],
"phone":[[(7,2),(17,2),(17,22),(7,22),(7,2)],[(11,19),(13,19)]],
"search":[[(17,12),(15,16),(11,18),(7,17),(4,13),(4,8),(7,4),(12,3),(16,6),(18,10),(17,12)],[(16,16),(21,21)]],
"play":[[(7,3),(21,12),(7,21),(7,3)]],
"check":[[(5,12),(10,17),(20,6)]],
"clock":[[(12,2),(19,5),(22,12),(19,19),(12,22),(5,19),(2,12),(5,5),(12,2)],[(12,6),(12,12),(17,15)]],
"close":[[(6,6),(18,18)],[(18,6),(6,18)]],
"info":[[(12,2),(19,5),(22,12),(19,19),(12,22),(5,19),(2,12),(5,5),(12,2)],[(12,10),(12,17)],[(12,6),(12,7)]],
"grid":[[(3,3),(10,3),(10,10),(3,10),(3,3)],[(14,3),(21,3),(21,10),(14,10),(14,3)],[(3,14),(10,14),(10,21),(3,21),(3,14)],[(14,14),(21,14),(21,21),(14,21),(14,14)]],
"android":[[(4,15),(4,11),(7,7),(12,6),(17,7),(20,11),(20,15),(4,15)],[(7,7),(5,3)],[(17,7),(19,3)],[(8,11),(8,12)],[(16,11),(16,12)],[(6,18),(18,18)]],
}
def line_icon(master,name,color="#e6f3ff",size=20):
    paths=PATHS.get(name,PATHS["info"]);segments=[(a,b) for p in paths for a,b in zip(p,p[1:])]
    col=rgb(color)
    def pixel(x,y):
        xx=(x+.5)*24/size;yy=(y+.5)*24/size
        best=100
        for (ax,ay),(bx,by) in segments:
            dx=bx-ax;dy=by-ay;den=dx*dx+dy*dy
            t=max(0,min(1,((xx-ax)*dx+(yy-ay)*dy)/den)) if den else 0
            best=min(best,math.hypot(xx-ax-t*dx,yy-ay-t*dy))
        return (*col,max(0,min(255,round((1.45-best)*255))))
    return tk.PhotoImage(master=master,data=base64.b64encode(png(size,size,pixel)),format="png")
