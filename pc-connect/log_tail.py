"""Bounded in-memory diagnostic tails. Never spool streaming logs onto disk."""
import threading
LOG_LIMIT=64*1024
class LogTail:
    def __init__(self,limit=LOG_LIMIT):
        if not isinstance(limit,int) or not 1<=limit<=LOG_LIMIT:raise ValueError("Invalid log budget")
        self.limit=limit
        self._buffer=bytearray()
        self._lock=threading.Lock()
        self._thread=None
        self._stop=threading.Event()
    def append(self,data):
        with self._lock:
            if len(data)>=self.limit:
                self._buffer[:]=data[-self.limit:]
            else:
                excess=len(self._buffer)+len(data)-self.limit
                if excess>0:del self._buffer[:excess]
                self._buffer.extend(data)
    def tail(self,limit=LOG_LIMIT):
        with self._lock:
            n=max(0,min(self.limit,int(limit)))
            return bytes(self._buffer[-n:]) if n else b""
    def attach(self,pipe):
        if self._thread is not None:raise RuntimeError("Already attached")
        def read():
            try:
                with pipe:
                    while not self._stop.is_set():
                        data=pipe.read1(16384)
                        if not data:break
                        self.append(data)
            except (OSError,ValueError):
                pass
        self._thread=threading.Thread(target=read,daemon=True)
        self._thread.start()
    def finish(self,timeout=.15):
        # EOF is expected after the owning subprocess exits.
        if self._thread is not None:self._thread.join(timeout=timeout)
        self._stop.set()
    def close(self):
        self._stop.set()
