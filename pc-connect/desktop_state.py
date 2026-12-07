"""Pure desktop presentation and launch placement policy."""
LAYOUTS=("Tự động","Nửa trái","Nửa phải","Giữa")
def launch_geometry(width,height,index,layout="Tự động"):
    from workspace_core import window_geometry
    if layout not in LAYOUTS:raise ValueError("Invalid placement")
    if layout=="Tự động":return window_geometry(width,height,index)
    gap=24;top=60
    usable_w=max(200,width-2*gap);usable_h=max(260,height-top-65)
    w=max(180,usable_w//2-gap//2) if layout!="Giữa" else min(760,usable_w)
    x=gap if layout=="Nửa trái" else max(gap,width-gap-w) if layout=="Nửa phải" else max(gap,(width-w)//2)
    return {"--window-width":w,"--window-height":usable_h,"--window-x":x,"--window-y":top}
def live_packages(processes,serial):
    return sorted(k[1] for k,p in processes.items() if k[0]==serial and "." in k[1] and k[1]!="com.droiddesk.workspace" and p[0].poll() is None)
def dock_items(recent,pinned,live,available,limit=7):
    valid=set(available);out=[]
    for p in [*live,*pinned,*recent]:
        if p in valid and p not in out:out.append(p)
    return out[:limit]
def event_add(events,message,stamp,limit=50):
    value=str(message).strip()[:500]
    if value and (not events or events[-1][1]!=value):events.append((stamp,value))
    del events[:-limit]
