import numpy as np
from PIL import Image, ImageFilter
W,H=1920,1080
y,x=np.mgrid[0:H,0:W].astype(np.float32)
u=x/W; v=y/H
def lerp(a,b,t): return a+(b-a)*t[...,None]
def col(h): h=h.lstrip('#'); return np.array([int(h[i:i+2],16) for i in (0,2,4)],np.float32)
def make(dark):
    if dark: c0,c1,c2=col('#050d24'),col('#0d2a63'),col('#1f4f9e')
    else:    c0,c1,c2=col('#0b2f78'),col('#2a73e0'),col('#8cc8ff')
    t=np.clip(u*0.65+ (1-v)*0.15 + v*0.2,0,1)
    img=np.where((t<0.5)[...,None],lerp(c0,c1,t*2),lerp(c1,c2,(t-0.5)*2))
    # bloom top-right
    d=np.sqrt(((u-0.78)*1.6)**2+((v-0.12)*1.0)**2)
    img+= (255 if not dark else 120)*np.exp(-(d/0.35)**2)[...,None]*np.array([0.55,0.7,0.9],np.float32)*(0.55 if not dark else 0.5)
    def ribbon(fy,width,glow,tint,fill,below=True):
        nonlocal img
        cy=fy(u)*H
        dist=(y-cy)
        g=np.exp(-(dist/(width*H))**2)
        img+= glow*g[...,None]*tint
        if fill is not None:
            m=1/(1+np.exp(-dist/(0.01*H))) if below else 1/(1+np.exp(dist/(0.01*H)))
            img=img*(1-m[...,None]*fill[1])+m[...,None]*fill[1]*fill[0]
    white=np.array([1,1,1],np.float32); cyan=np.array([0.7,0.85,1],np.float32)
    k=0.6 if dark else 1.0
    ribbon(lambda s:0.80-0.22*np.sin(np.pi*(s*0.9+0.05))+0.08*s, 0.010, 170*k, white, (c1*0.95+col('#ffffff')*0.10, 0.45))
    ribbon(lambda s:0.82-0.21*np.sin(np.pi*(s*0.9+0.05))+0.08*s, 0.045, 60*k, cyan, None)
    ribbon(lambda s:0.86-0.16*np.sin(np.pi*(s*0.8+0.15))+0.05*s, 0.012, 150*k, cyan, (c0*0.9+c1*0.3,0.30))
    ribbon(lambda s:0.93-0.10*np.sin(np.pi*(s*1.1)), 0.02, 90*k, cyan, None)
    # top-right sweeping ribbon
    ribbon(lambda s:0.05+0.55*(1-s)**2.2-0.02, 0.007, 140*k, white, None)
    ribbon(lambda s:0.07+0.55*(1-s)**2.2, 0.05, 45*k, cyan, None)
    ribbon(lambda s:0.10+0.60*(1-s)**2.0, 0.015, 90*k, cyan, None)
    # bottom-left warm glow like the mock
    d2=np.sqrt(((u-0.08)*1.2)**2+((v-0.98)*1.5)**2)
    img+= (140*k)*np.exp(-(d2/0.25)**2)[...,None]*np.array([1.0,0.85,0.75],np.float32)
    img=np.clip(img,0,255).astype(np.uint8)
    im=Image.fromarray(img).filter(ImageFilter.GaussianBlur(2.0))
    return im
make(False).save('wall_light.jpg',quality=88,optimize=True,progressive=True)
make(True).save('wall_dark.jpg',quality=88,optimize=True,progressive=True)
make(False).resize((480,270)).save('prev_light.png'); make(True).resize((480,270)).save('prev_dark.png')
