"""Capability-gated experimental streaming, no inferred performance claims."""
import json,re
MIME={"h264":"video/avc","h265":"video/hevc"}
MODES={"720p60":(1280,720,60,6),"1080p60":(1920,1080,60,12),"1440p60":(2560,1440,60,20),"4K30":(3840,2160,30,24),"4K60":(3840,2160,60,40)}
def parse_caps(raw):
    if len(raw)>500000:raise ValueError("Capability report too large")
    data=json.loads(raw)
    if not isinstance(data,dict) or data.get("schema")!=1 or not isinstance(data.get("encoders"),list):raise ValueError("Unsupported report")
    rows=[]
    for x in data["encoders"][:100]:
        if not isinstance(x,dict) or x.get("mime") not in MIME.values():continue
        name=x.get("name")
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,160}",name):continue
        if x.get("hardware") is not True:continue
        bitrate=x.get("bitrate_max")
        if type(bitrate) is not int or bitrate<=0:continue
        modes=x.get("modes")
        if not isinstance(modes,list):continue
        rows.append(dict(name=name,mime=x["mime"],bitrate_max=bitrate,modes=[m for m in modes if isinstance(m,str) and re.fullmatch(r"\d+x\d+@\d+",m)]))
    return rows
def fetch_caps(run,adb,serial):
    result=run([adb,"-s",serial,"shell","content","call","--uri","content://com.droiddesk.workspace.catalog","--method","capabilities"],timeout=30)
    if not re.search(r"\bok=true\b",result):raise ValueError("Cần APK v0.12 và ADB được cấp quyền.")
    return parse_caps(run([adb,"-s",serial,"exec-out","content","read","--uri","content://com.droiddesk.workspace.catalog/pc-encoder-capabilities.json"],timeout=15))
def plan(rows,mode,codec,portrait=False):
    if mode not in MODES or codec not in MIME:raise ValueError("Unsupported streaming mode")
    w,h,fps,mbps=MODES[mode]
    if portrait:w,h=h,w
    key=f"{w}x{h}@{fps}"
    found=[x for x in rows if x["mime"]==MIME[codec] and key in x["modes"] and x["bitrate_max"]>=mbps*1000000]
    if not found:raise ValueError("Encoder phần cứng không báo hỗ trợ cấu hình này. Chọn chất lượng thấp hơn hoặc codec khác.")
    # Retain the reported encoder name; no implicit retry to software.
    return f"{w}x{h}/240",fps,f"{mbps}M",found[0]["name"]
def extra_flags(flags,codec="h264",buffer=0,encoder=None,measure=False):
    if codec not in MIME or buffer not in (0,50,100):raise ValueError("Invalid video options")
    result=[]
    for flag,value in (("--video-codec",codec),("--video-buffer",buffer),("--video-encoder",encoder)):
        if value is not None:
            if flag in flags:result.append(f"{flag}={value}")
            elif flag=="--video-encoder" or codec!="h264":raise ValueError("scrcpy không hỗ trợ tùy chọn "+flag)
    if measure and "--print-fps" in flags:result.append("--print-fps")
    return result
