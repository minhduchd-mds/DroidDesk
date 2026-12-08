"""Read-only shared storage navigation and explicitly selected file downloads."""
import os,shlex,tempfile
from pathlib import Path
from bounded_io import bounded_output,bounded_text,OutputLimitError
from workspace_core import safe_shared_path,listing_command,file_entries
MAX_BYTES=256*1024*1024
def checked_remote(run,adb,serial,parts,kind):
    path=safe_shared_path(parts)
    if kind not in ("d","f"):raise ValueError("Invalid path type")
    q=shlex.quote(path)
    # No following symlinks into other folders. Canonical emulated root varies by OEM.
    command=f"test -{kind} {q} && realpath {q}"
    resolved=run([adb,"-s",serial,"shell",command],timeout=10).strip()
    root=run([adb,"-s",serial,"shell","realpath /storage/emulated/0"],timeout=10).strip()
    if root not in ("/storage/emulated/0","/mnt/user/0/emulated/0","/mnt/runtime/default/emulated/0") or resolved!=root+"/"+"/".join(parts):raise ValueError("Đường dẫn không xác minh được trong vùng chia sẻ; không truy cập liên kết.")
    return path
MAX_LIST_BYTES=1024*1024
MAX_METADATA_BYTES=16*1024
def bounded_metadata(args,timeout=10):
    return bounded_text(args,MAX_METADATA_BYTES,timeout)
class _LimitedSink:
    """Enforce the budget at the actual file-writing boundary."""
    def __init__(self,sink,limit):
        if not isinstance(limit,int) or not 0<=limit<=MAX_BYTES:raise ValueError("Invalid file budget")
        self.sink=sink
        self.remaining=limit
    def write(self,data):
        size=len(data)
        if size>self.remaining:raise OutputLimitError("Dữ liệu vượt giới hạn cho phép.")
        written=self.sink.write(data)
        if written!=size:raise OSError("Không ghi đủ dữ liệu.")
        self.remaining-=written
        return written
def list_shared(run,adb,serial,parts,*,capture=bounded_text):
    checked_remote(run,adb,serial,parts,"d")
    results=[]
    for kind in ("d","f"):
        command=listing_command(adb,serial,parts,kind)
        command.insert(4,"-T")
        try:output=capture(command,MAX_LIST_BYTES,15)
        except OutputLimitError as exc:raise ValueError("Thư mục quá lớn để hiển thị an toàn.") from exc
        results.append(file_entries(output,parts))
    return tuple(results)
def download_shared(run,adb,serial,parts,dest,overwrite=False,*,stream=bounded_output):
    remote=checked_remote(run,adb,serial,parts,"f")
    raw=run([adb,"-s",serial,"shell","stat -c %s "+shlex.quote(remote)],timeout=10).strip()
    if len(raw)>9 or not raw.isascii() or not raw.isdecimal() or int(raw)>MAX_BYTES:raise ValueError("Tệp vượt 256 MiB hoặc không đọc được kích thước.")
    target=Path(dest)
    if target.exists() and not overwrite:raise FileExistsError("Tệp đích đã tồn tại.")
    fd,tmp=tempfile.mkstemp(prefix=".droiddesk-",dir=target.parent)
    try:
        # Remote head is a secondary bound; the host independently caps actual bytes.
        # shell -T uses a non-PTY binary stream with shell exit status.
        expected=int(raw)
        command=f"head -c {expected+1} < {shlex.quote(remote)}"
        # Keep the original secure descriptor rather than reopening by path.
        with os.fdopen(fd,"wb") as sink:
            fd=None
            limited=_LimitedSink(sink,expected)
            count=stream([adb,"-s",serial,"shell","-T",command],limited,expected,120)
            if limited.remaining:raise ValueError("Tải chưa đủ dữ liệu.")
        if count!=expected or os.stat(tmp).st_size!=expected:raise ValueError("Kích thước đã thay đổi hoặc tải chưa đủ.")
        if target.exists() and not overwrite:raise FileExistsError("Tệp đích đã tồn tại.")
        os.replace(tmp,target)
    finally:
        if fd is not None:os.close(fd)
        if os.path.exists(tmp):os.unlink(tmp)
    return target.name
