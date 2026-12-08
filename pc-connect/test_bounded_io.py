import io,sys,unittest,tempfile
from pathlib import Path
from bounded_io import bounded_output,bounded_text,OutputLimitError
from finder_core import download_shared,list_shared,MAX_BYTES,MAX_LIST_BYTES,_LimitedSink

class BoundedIOTests(unittest.TestCase):
    def cmd(self,code):
        return [sys.executable,"-c",code]
    def test_exact_binary_and_zero(self):
        sink=io.BytesIO()
        self.assertEqual(bounded_output(self.cmd("import sys;sys.stdout.buffer.write(bytes([0,255,10]))"),sink,3,5),3)
        self.assertEqual(sink.getvalue(),bytes([0,255,10]))
        self.assertEqual(bounded_output(self.cmd("pass"),io.BytesIO(),0,5),0)
    def test_overflow_never_writes_excess(self):
        sink=io.BytesIO()
        with self.assertRaises(OutputLimitError):
            bounded_output(self.cmd("import sys;sys.stdout.buffer.write(b'x'*1000000)"),sink,10000,5)
        self.assertLessEqual(len(sink.getvalue()),10000)
    def test_timeout(self):
        with self.assertRaises(TimeoutError):
            bounded_output(self.cmd("import time;time.sleep(10)"),io.BytesIO(),20,.2)
    def test_failure(self):
        with self.assertRaises(RuntimeError):
            bounded_text(self.cmd("raise SystemExit(2)"),20,5)

class FinderBudgetTests(unittest.TestCase):
    def metadata(self,size="3"):
        def run(cmd,**kw):
            if cmd[-1]=="realpath /storage/emulated/0":return "/storage/emulated/0"
            if "realpath" in cmd[-1]:return "/storage/emulated/0/Download"+("/a.txt" if "a.txt" in cmd[-1] else "")
            if cmd[-1].startswith("stat"):return size
            raise AssertionError(cmd)
        return run
    def test_growth_cleanup_and_preserve_destination(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"target";dest.write_bytes(b"original")
            def overflow(cmd,sink,limit,timeout):
                self.assertEqual(limit,3)
                self.assertIn("head -c 4",cmd[-1])
                return bounded_output([sys.executable,"-c","print('overflow')"],sink,limit,5)
            with self.assertRaises(OutputLimitError):
                download_shared(self.metadata(),"adb","A",["Download","a.txt"],dest,True,stream=overflow)
            self.assertEqual(dest.read_bytes(),b"original")
            self.assertEqual(list(Path(d).iterdir()),[dest])
    def test_reject_large_before_stream(self):
        with tempfile.TemporaryDirectory() as d:
            for size in (str(MAX_BYTES+1),"9"*1000):
                with self.assertRaises(ValueError):
                    download_shared(self.metadata(size),"adb","A",["Download","a.txt"],Path(d)/"target",
                                    stream=lambda *a: self.fail("must not start stream"))
    def test_destination_sink_rejects_overrun(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"target";dest.write_bytes(b"original")
            def overrun(cmd,sink,limit,timeout):
                sink.write(b"ab")
                sink.write(b"cd")
                return 4
            with self.assertRaises(OutputLimitError):
                download_shared(self.metadata("3"),"adb","A",["Download","a.txt"],dest,True,stream=overrun)
            self.assertEqual(dest.read_bytes(),b"original")
            self.assertEqual(list(Path(d).iterdir()),[dest])
    def test_sink_zero_and_short_write(self):
        sink=io.BytesIO()
        with self.assertRaises(OutputLimitError):_LimitedSink(sink,0).write(b"x")
        self.assertEqual(sink.getvalue(),b"")
        class Short:
            def write(self,data):return 0
        with self.assertRaises(OSError):_LimitedSink(Short(),3).write(b"abc")
    def test_listing_budget(self):
        def capture(cmd,limit,timeout):
            self.assertEqual(limit,MAX_LIST_BYTES)
            self.assertIn("-T",cmd)
            raise OutputLimitError("oversize")
        with self.assertRaisesRegex(ValueError,"Thư mục quá lớn"):
            list_shared(self.metadata(),"adb","A",["Download"],capture=capture)
