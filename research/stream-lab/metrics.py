"""Analyze actual scrcpy logs and optionally manually measured latency samples."""
import argparse,json,re,statistics
from pathlib import Path
from state_evidence import state_report
FPS=re.compile(r"(?m)^\s*(?:INFO:\s*)?(\d+)\s+fps(?:\s+\(\+(\d+) frames skipped\))?\s*$")
STATE=re.compile(r"DDLAB (RELEASED|RECREATED)")
def analyze(log,latency=None):
    samples=[(int(a),int(b or 0)) for a,b in FPS.findall(log)]
    rendered=sum(a for a,b in samples);skipped=sum(b for a,b in samples)
    released=False;cycles=0;anomalies=0
    for state in STATE.findall(log):
        if state=="RELEASED":
            if released:anomalies+=1
            released=True
        else:
            if released:cycles+=1
            else:anomalies+=1
            released=False
    out={"fps_samples":len(samples),"mean_rendered_fps":round(rendered/len(samples),2) if samples else None,
        "host_skipped_frames":skipped if samples else None,
        "host_skip_percent":round(100*skipped/(rendered+skipped),3) if rendered+skipped else None,
        "logged_release_recreate_cycles":cycles,"state_anomalies":anomalies,
        "unmatched_release_at_end":released,"latency_p95_ms":None}
    if latency:
        if any(type(x) not in (int,float) or not 0<=x<=10000 for x in latency):raise ValueError("Invalid measured latency sample")
        out["latency_p95_ms"]=round(sorted(latency)[max(0, __import__("math").ceil(len(latency)*.95)-1)],2)
    out["reverse_channel"]=state_report(log)
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("log",type=Path);p.add_argument("--latency-json",type=Path)
    a=p.parse_args()
    if a.log.stat().st_size>50_000_000:raise ValueError("Log exceeds 50 MB")
    values=json.loads(a.latency_json.read_text()) if a.latency_json else None
    if values is not None and (not isinstance(values,list) or len(values)>100000):raise ValueError("Invalid latency data")
    print(json.dumps(analyze(a.log.read_text(errors="replace"),values),indent=2))
if __name__=="__main__":main()
