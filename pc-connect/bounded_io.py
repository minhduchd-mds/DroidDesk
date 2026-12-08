"""Bounded binary subprocess output, including an absolute deadline.

The reader only queues fixed-size blocks; only the caller writes to the sink.
No shell=True, no unbounded capture_output, no background writes to a file.
"""
import os,subprocess,time,threading,queue,io
from log_tail import LogTail
CHUNK=64*1024
class OutputLimitError(ValueError):pass

def bounded_output(args,sink,limit,timeout,*,input_data=None,diagnostics=False):
    if not isinstance(limit,int) or limit<0 or timeout<=0:raise ValueError("Invalid output budget")
    if input_data is not None and (not isinstance(input_data,bytes) or len(input_data)>4096):raise ValueError("Invalid input budget")
    opts={"creationflags":subprocess.CREATE_NO_WINDOW} if os.name=="nt" else {}
    proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE if diagnostics else subprocess.DEVNULL,
                          stdin=subprocess.PIPE if input_data is not None else subprocess.DEVNULL,**opts)
    stderr=LogTail(8192) if diagnostics else None
    deadline=time.monotonic()+timeout
    items=queue.Queue(maxsize=2);stop=threading.Event()
    def emit(item):
        while not stop.is_set():
            try:items.put(item,timeout=.05);return True
            except queue.Full:pass
        return False
    def reader():
        try:
            while not stop.is_set():
                data=proc.stdout.read1(CHUNK)
                if not data:
                    emit(None);return
                if not emit(data):return
        except Exception as exc:emit(exc)
        finally:proc.stdout.close()
    worker=threading.Thread(target=reader,daemon=True)
    count=0
    try:
        if stderr is not None:stderr.attach(proc.stderr)
        worker.start()
        if input_data is not None:
            try:proc.stdin.write(input_data)
            except BrokenPipeError:pass
            finally:
                try:proc.stdin.close()
                except BrokenPipeError:pass
        while True:
            remaining=deadline-time.monotonic()
            if remaining<=0:raise TimeoutError("Quá thời gian đọc dữ liệu.")
            try:item=items.get(timeout=remaining)
            except queue.Empty:raise TimeoutError("Quá thời gian đọc dữ liệu.") from None
            if item is None:break
            if isinstance(item,Exception):raise item
            if len(item)>limit-count:raise OutputLimitError("Dữ liệu vượt giới hạn cho phép.")
            sink.write(item);count+=len(item)
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError("Quá thời gian đọc dữ liệu.")
        code=proc.wait(timeout=remaining)
        if stderr is not None:stderr.finish()
        if code!=0:
            detail=stderr.tail().decode("utf-8","replace").strip() if stderr is not None else ""
            raise RuntimeError(detail[-1000:] or "ADB không hoàn tất truyền dữ liệu.")
        return count
    finally:
        stop.set()
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=5)
        if worker.ident is not None:worker.join(timeout=1)
        else:proc.stdout.close()
        if stderr is not None:stderr.finish();stderr.close()

def bounded_text(args,limit,timeout):
    data=io.BytesIO()
    bounded_output(args,data,limit,timeout)
    return data.getvalue().decode("utf-8","replace")

COMMAND_LIMIT=8_000_000

def bounded_command(args,timeout=20,input_text=None):
    data=io.BytesIO()
    bounded_output(args,data,COMMAND_LIMIT,timeout,input_data=input_text.encode("utf-8") if input_text is not None else None,diagnostics=True)
    return data.getvalue().decode("utf-8","replace").replace("\r\n","\n").replace("\r","\n")
