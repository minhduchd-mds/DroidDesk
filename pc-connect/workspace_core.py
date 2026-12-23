"""Pure host workspace helpers."""
import re
import shlex
from pathlib import PurePosixPath
ROOT="/storage/emulated/0"
FOLDERS=("Download","Documents","DCIM","Pictures","Movies","Music")
FILES_REQUEST="com.droiddesk.files"
CLOSE_REQUEST="com.droiddesk.close"   # bấm "Ngắt kết nối" trên điện thoại
PKG=re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
def launcher_packages(output):
    result=set()
    for line in output.splitlines():
        match=re.fullmatch(r"\s*([A-Za-z0-9_.]+)/[A-Za-z0-9_.$]+\s*",line)
        if match and PKG.fullmatch(match[1]): result.add(match[1])
    return sorted(result)
def safe_shared_path(parts):
    if not parts or parts[0] not in FOLDERS: raise ValueError("Choose a shared folder.")
    if any(not isinstance(p,str) or p in ("",".","..") or "/" in p or "\\" in p or any(ord(c)<32 for c in p) for p in parts):
        raise ValueError("Unsupported file name.")
    return str(PurePosixPath(ROOT,*parts))
def listing_command(adb,serial,parts,kind):
    if kind not in ("d","f"): raise ValueError("Invalid listing type")
    return [adb,"-s",serial,"shell",f"find {shlex.quote(safe_shared_path(parts))} -mindepth 1 -maxdepth 1 -type {kind} -print0"]
def file_entries(output,parts):
    parent=safe_shared_path(parts)+"/"
    names=set()
    for path in output.split("\0"):
        if not path.startswith(parent): continue
        name=path[len(parent):]
        try: safe_shared_path([*parts,name])
        except ValueError: continue
        names.add(name)
    return sorted(names,key=str.casefold)[:500]
def window_geometry(width,height,index):
    w=max(200,min(400,width//3))
    h=max(260,min(700,height-120))
    return {"--window-width":w,"--window-height":h,"--window-x":max(0,width-w-55-(index%4)*45),"--window-y":45+(index%4)*35}
