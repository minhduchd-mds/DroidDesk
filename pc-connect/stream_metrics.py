"""Parse only measured scrcpy FPS log lines, never substitute configured frame cap."""
import re
def fps_samples(log):
    return [int(x) for x in re.findall(r"(?im)^\s*(?:INFO:\s*)?(\d+)\s+fps(?:\s|$)",log) if 0<=int(x)<=240]
def fps_summary(log):
    samples=fps_samples(log)
    return None if not samples else {"count":len(samples),"mean":round(sum(samples)/len(samples),1),"min":min(samples),"max":max(samples)}
def thermal_status(output):
    m=re.search(r"(?im)^\s*(?:Thermal Status|mStatus)\s*[:=]\s*(\d+)\s*$",output)
    return int(m[1]) if m else None
