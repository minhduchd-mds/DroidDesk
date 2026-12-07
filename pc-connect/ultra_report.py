"""Local evidence report: configuration is distinct from measured frames."""
from stream_metrics import fps_summary
def session_report(key,config,log_text,engine="official"):
    result=fps_summary(log_text) if log_text is not None else None
    return {"package":key[1],"engine":engine,"profile":config[0],"configured_size":config[1],"fps_cap":config[2],
        "fps_log":result,"measurement_note":"Recent scrcpy-rendered FPS samples; not end-to-end latency or encoder utilization."}
