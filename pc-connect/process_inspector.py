"""Read-only process/memory snapshots. Unknown is never reported as zero."""
import re
from lifecycle_policy import PKG
def process_ids(output,pkg):
    if not PKG.fullmatch(pkg):raise ValueError("Invalid package")
    lines=output.splitlines()
    if not lines or not re.search(r"\bPID\b",lines[0]):raise ValueError("Unsupported process listing")
    ids=[]
    for line in lines[1:]:
        fields=line.split()
        if len(fields)>=2 and fields[0].isdigit() and (fields[1]==pkg or fields[1].startswith(pkg+":")):ids.append(int(fields[0]))
    return sorted(set(ids))
def pss_kib(output):
    # Per-process app summary blocks, not RSS or total RAM.
    values=re.findall(r"(?m)^\s*TOTAL PSS:\s*([\d,]+)",output)
    if not values:values=re.findall(r"(?m)^\s*TOTAL\s+([\d,]+)(?:\s+[\d,]+){2,}",output)
    return sum(int(s.replace(",","")) for s in values) if values else None
def mem_available_kib(output):
    m=re.search(r"(?m)^MemAvailable:\s*(\d+)\s+kB",output)
    return int(m[1]) if m else None
def inspect_package(run,adb,serial,pkg):
    if not PKG.fullmatch(pkg):raise ValueError("Invalid package")
    def shell(*args):return run([adb,"-s",serial,"shell",*args],timeout=12)
    ids=process_ids(shell("ps","-A","-o","PID,NAME"),pkg)
    memory=pss_kib(shell("dumpsys","meminfo",pkg)) if ids else None
    return {"pids":ids,"pss_kib":memory,"warning":memory is not None and memory>=400*1024}
def stop_package(run,adb,serial,pkg):
    from lifecycle_policy import stop_guard
    stop_guard(run,adb,serial,pkg)
    run([adb,"-s",serial,"shell","am","force-stop","--user","0",pkg],timeout=12)
    # Read-only verification; OEM/isolated processes may not be represented by this name.
    return inspect_package(run,adb,serial,pkg)
