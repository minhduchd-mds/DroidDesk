#!/usr/bin/env python3
"""Sinh token MXUI ra CSS (Tauri), Android XML và hằng số Python (Tk), đồng thời kiểm tra tương phản WCAG 4.5:1."""
import json,sys,pathlib
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parent.parent
T=json.loads((HERE/"mxui.tokens.json").read_text("utf-8"))
def lum(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    c=[x/12.92 if x<=.03928 else ((x+.055)/1.055)**2.4 for x in c]
    return .2126*c[0]+.7152*c[1]+.0722*c[2]
def ratio(a,b):
    x,y=sorted((lum(a),lum(b)),reverse=True);return (x+.05)/(y+.05)
def check():
    bad=[]
    for mode,c in T["color"].items():
        for fg,bg in T["contrast_pairs"]:
            r=ratio(c[fg],c[bg])
            if r<4.5:bad.append(f"{mode}: {fg}/{bg} = {r:.2f}")
    return bad
def rgba(h,a):return f"rgba({int(h[1:3],16)},{int(h[3:5],16)},{int(h[5:7],16)},{a})"
def css():
    o=["/* TỰ SINH từ design/mxui/mxui.tokens.json. Không sửa tay. */",":root{color-scheme:dark light"]
    d,l=T["color"]["dark"],T["color"]["light"]
    for k,v in d.items():o.append(f";--mx-{k}:{v}")
    for k,v in T["radius"].items():o.append(f";--mx-r-{k}:{v}px")
    for k,v in T["space"].items():o.append(f";--mx-s{k}:{v}px")
    for k,v in T["font"]["size"].items():o.append(f";--mx-fs-{k}:{v}px")
    o.append(f";--mx-target:{T['font']['min-target']}px")
    for k,v in T["glass"].items():o.append(f";--mx-glass-{k}:{rgba(d['surface'],v['alpha'])};--mx-blur-{k}:blur({v['blur']}px) saturate({v['saturate']})")
    for k,v in T["elevation"].items():o.append(f";--mx-e{k}:{v}")
    for k,v in T["motion"].items():o.append(f";--mx-t-{k}:{v}ms")
    o.append("}\n@media(prefers-color-scheme:light){:root{color-scheme:light")
    for k,v in l.items():o.append(f";--mx-{k}:{v}")
    for k,v in T["glass"].items():o.append(f";--mx-glass-{k}:{rgba(l['surface'],v['alpha'])}")
    o.append("}}\n@media(prefers-reduced-transparency:reduce){:root{--mx-glass-thin:var(--mx-surface);--mx-glass-regular:var(--mx-surface);--mx-glass-thick:var(--mx-surface);--mx-blur-thin:none;--mx-blur-regular:none;--mx-blur-thick:none}}\n@media(prefers-reduced-motion:reduce){:root{--mx-t-fast:0ms;--mx-t-base:0ms;--mx-t-slow:0ms}}\n")
    return "".join(o)
def android():
    n=lambda k:"mx_"+k.replace("-","_")
    def block(mode):return "".join(f'    <color name="{n(k)}">{v.upper()}</color>\n' for k,v in T["color"][mode].items())
    dm="".join(f'    <dimen name="mx_radius_{k}">{v}dp</dimen>\n' for k,v in T["radius"].items() if k!="pill")
    dm+="".join(f'    <dimen name="mx_space_{k}">{v}dp</dimen>\n' for k,v in T["space"].items())
    dm+=f'    <dimen name="mx_min_target">48dp</dimen>\n'
    h='<?xml version="1.0" encoding="utf-8"?>\n<!-- TỰ SINH từ mxui.tokens.json -->\n'
    return {"values/mxui.xml":h+"<resources>\n"+block("light")+dm+"</resources>\n","values-night/mxui.xml":h+"<resources>\n"+block("dark")+"</resources>\n"}
def py():
    o=['"""TỰ SINH từ design/mxui/mxui.tokens.json. Không sửa tay."""\n']
    for k,v in T["color"]["light"].items():o.append(f'{k.upper().replace("-","_")}="{v}"\n')
    o.append(f"RADIUS={T['radius']!r}\nSPACE={ {int(k):v for k,v in T['space'].items()}!r}\n")
    o.append(f"FONT_SIZE={T['font']['size']!r}\n")
    return "".join(o)
def kotlin():
    d=T["color"]["dark"]
    o=["// TỰ SINH từ mxui.tokens.json. Không sửa tay.\npackage com.droiddesk.workspace\n\ninternal object MxTokens {\n"]
    for k,v in d.items():o.append(f"    val {k.upper().replace('-','_')} = 0xFF{v[1:].upper()}.toInt()\n")
    for k,v in T["radius"].items():
        if k!="pill":o.append(f"    const val R_{k.upper()} = {v}\n")
    o.append("}\n")
    return "".join(o)
def outputs():
    # Bản Rust/Tauri đã dừng (12/12): chỉ sinh cho Python/Tk và Android.
    out={ROOT/"pc-connect/mxui_tokens.py":py()}
    for k,v in android().items():out[HERE/"android"/k]=v
    out[HERE/"android"/"MxuiTokens.kt"]=kotlin()
    return out
if __name__=="__main__":
    bad=check()
    if bad:print("Tương phản thấp:",*bad,sep="\n  ");sys.exit(1)
    for p,s in outputs().items():
        if "--check" in sys.argv:
            if not p.exists() or p.read_text("utf-8")!=s:print("Lỗi thời:",p);sys.exit(2)
        else:p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf-8")
    print("OK",len(outputs()),"tệp, tương phản đạt 4.5:1")
