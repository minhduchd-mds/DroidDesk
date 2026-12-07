"""Explicit local-to-Android copy into shared Download, never overwrite user files."""
import re,shlex,secrets
from pathlib import Path
from finder_core import checked_remote,MAX_BYTES
def upload_name(name,token):
    if not re.fullmatch(r"[a-f0-9]{12}",token):raise ValueError("Invalid token")
    p=Path(name)
    stem=re.sub(r"[^A-Za-z0-9_-]","_",p.stem)[:70] or "file"
    ext=re.sub(r"[^A-Za-z0-9.]","",p.suffix)[:15]
    return stem+"-droiddesk-"+token+ext
def upload_shared(run,adb,serial,source):
    src=Path(source)
    if not src.is_file() or src.is_symlink():raise ValueError("Chọn tệp thường trên PC.")
    size=src.stat().st_size
    if size>MAX_BYTES:raise ValueError("Tệp vượt 256 MiB.")
    root=checked_remote(run,adb,serial,["Download"],"d")
    name=upload_name(src.name,secrets.token_hex(6))
    dest=root+"/"+name
    # Exclusive creation via noclobber, then push only to the reserved random path.
    q=shlex.quote(dest)
    run([adb,"-s",serial,"shell","(set -C; : > "+q+")"],timeout=10)
    try:
        run([adb,"-s",serial,"push",str(src),dest],timeout=120)
        result=run([adb,"-s",serial,"shell","stat -c %s "+q],timeout=10).strip()
        if not result.isdecimal() or int(result)!=size:raise ValueError("Tệp tải lên chưa đủ.")
    except Exception:
        # Only our newly reserved random file, not arbitrary storage.
        try:run([adb,"-s",serial,"shell","rm -f "+q],timeout=10)
        except Exception:pass
        raise
    return name
