"""Extract reverse channel state reports separately from server logs."""
import re
def state_report(log):
    states=[int(x) for x in re.findall(r"(?m)^\s*(?:INFO:\s*)?DDLAB ACK STATE ([1-4])\s*$",log)]
    cycles=0;released=False;anomalies=0
    for v in states:
        if v==1:
            if released:anomalies+=1
            released=True
        elif v==2:
            if released:cycles+=1
            else:anomalies+=1
            released=False
    return {"reports":len(states),"release_resume_pairs":cycles,"anomalies":anomalies,
            "last_codec_state":"released" if released else "recreated" if cycles else "unknown",
            "background_reports":states.count(3),"foreground_reports":states.count(4)}
