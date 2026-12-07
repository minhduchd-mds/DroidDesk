"""Dashboard presentation from actual local session state, not simulated telemetry."""
from app_catalog import app_title
def connection_counts(states):
    return (sum(x=="device" for x in states.values()),sum(x=="unauthorized" for x in states.values()),
            sum(x=="offline" for x in states.values()))
def session_rows(processes,configs,catalog,serial,desktop_package,closing):
    out=[]
    if not serial:return out
    for key,(proc,_) in processes.items():
        if key[0]!=serial or proc.poll() is not None:continue
        pkg=key[1]
        label="Desktop Android" if pkg==desktop_package else "Âm thanh thiết bị" if pkg=="audio-only" else "Màn hình điện thoại" if pkg=="phone" else app_title(catalog,pkg)
        config=configs.get(key,("—","—","—"))
        profile,size,fps=config
        out.append((key,(label,str(profile),str(size),str(fps),"Đang đóng" if key in closing else "Có tiến trình")))
    return out
def catalog_summary(packages,catalog):
    return f"{len(packages)} ứng dụng  ·  {sum(bool(v.get('icon')) for v in catalog.values())} icon thật"
