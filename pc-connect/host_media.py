"""Host decoder and independent audio-only session command construction."""
def decoder_args(flags,choice,system):
    native={"Darwin":"videotoolbox","Windows":"d3d11va"}.get(system)
    if choice not in ("auto","disabled","native"):raise ValueError("Invalid decoder choice")
    if "--hwdec" not in flags:
        if choice=="auto":return []
        raise ValueError("scrcpy không hỗ trợ chọn decoder.")
    if choice=="native" and native is None:raise ValueError("Không có backend native đã cấu hình cho hệ điều hành này.")
    return ["--hwdec="+(native if choice=="native" else choice)]
def audio_command(scrcpy,serial,flags,codec="opus",buffer=100,duplicate=False):
    if not serial or codec not in ("opus","aac") or buffer not in (50,100,200):raise ValueError("Invalid audio configuration")
    if not all(f in flags for f in ("--no-video","--no-control","--audio-codec","--audio-buffer","--audio-source","--require-audio")):raise ValueError("scrcpy thiếu tùy chọn audio-only")
    cmd=[scrcpy,"--serial="+serial,"--no-video","--no-control","--audio-codec="+codec,"--audio-buffer="+str(buffer),"--audio-source="+("playback" if duplicate else "output"),"--require-audio"]
    if duplicate:
        if "--audio-dup" not in flags:raise ValueError("Không hỗ trợ audio-dup")
        cmd.append("--audio-dup")
    if "--no-power-on" in flags:cmd.append("--no-power-on")
    # scrcpy 3+ vẫn mở một cửa sổ trống (tên model máy, ví dụ M2101K6G) khi chỉ tắt video; --no-window bỏ hẳn cửa sổ đó.
    if "--no-window" in flags:cmd.append("--no-window")
    return cmd
def video_count(keys,serial):
    return sum(k[0]==serial and k[1]!="audio-only" for k in keys)
