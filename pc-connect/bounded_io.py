"""Bounded binary subprocess output, including an absolute deadline.

The reader only queues fixed-size blocks; only the caller writes to the sink.
No shell=True, no unbounded capture_output, no background writes to a file.
"""
import os,subprocess,time,threading,queue,io
CHUNK=64*1024
class OutputLimitError(ValueError):pass

def bounded_output(args,sink,limit,timeout):
    if not isinstance(limit,int) or limit<0 or timeout<=0:raise ValueError("Invalid output budget")
    opts={"creationflags":subprocess.CREATE_NO_WINDOW} if os.name=="nt" else {}
    proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL,**opts)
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
        worker.start()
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
        if proc.wait(timeout=remaining)!=0:raise RuntimeError("ADB không hoàn tất truyền dữ liệu.")
        return count
    finally:
        stop.set()
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=5)
        if worker.ident is not None:worker.join(timeout=1)
        else:proc.stdout.close()

def bounded_text(args,limit,timeout):
    data=io.BytesIO()
    bounded_output(args,data,limit,timeout)
    return data.getvalue().decode("utf-8","replace")
