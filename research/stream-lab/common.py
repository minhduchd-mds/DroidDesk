"""Apply exact-anchor experimental changes to a clean, pinned upstream checkout."""
from pathlib import Path
import subprocess
UPSTREAM="a60891aea193d92e7e5c3942700eca63f9d19a5f"
JAVA="server/src/main/java/com/genymobile/scrcpy/"
def replace(root,path,old,new):
    p=root/path
    s=p.read_text(encoding="utf-8")
    if s.count(old)!=1:raise ValueError(f"{path}: expected one anchor, got {s.count(old)}: {old[:100]}")
    p.write_text(s.replace(old,new,1),encoding="utf-8")
def verify(root):
    sha=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    if sha!=UPSTREAM:raise ValueError("Wrong upstream commit: "+sha)
    if subprocess.check_output(["git","-C",str(root),"status","--porcelain"],text=True).strip():raise ValueError("Use clean upstream checkout")
