import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from window_native import operate,target_rect
from workspace_recipe import recipe,read_recipe,write_recipe
from file_transfer import upload_name,upload_shared
class AdvancedTests(unittest.TestCase):
    def test_window_rect(self):
        x,y,w,h=target_rect(1920,1080,"Nửa phải")
        self.assertGreater(x,900);self.assertLessEqual(x+w,1920)
    def test_window_dispatch(self):
        class P:
            pid=321
            def poll(self):return None
        with patch("window_native.mac_action",return_value="ok") as fn:
            self.assertEqual(operate(P(),"focus",system="Darwin"),"ok")
            fn.assert_called_once_with(321,"focus",None)
        with self.assertRaises(ValueError):operate(P(),"snap",(-1,0,100,100),system="Windows")
        with self.assertRaises(ValueError):operate(P(),"bad",system="Darwin")
    def test_recipe(self):
        self.assertEqual(recipe(["com.demo.app","com.demo.app"],"Giữa")["apps"],["com.demo.app"])
        with self.assertRaises(ValueError):recipe(["bad;cmd"],"Giữa")
        with self.assertRaises(ValueError):recipe(["com.droiddesk.workspace"],"Giữa")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"workspace.json"
            write_recipe(p,["com.demo.app"],"Nửa trái")
            self.assertEqual(read_recipe(p),{"schema":1,"apps":["com.demo.app"],"layout":"Nửa trái"})
    def test_upload(self):
        self.assertEqual(upload_name("hello world.txt","012345abcdef"),"hello_world-droiddesk-012345abcdef.txt")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"hello.txt";p.write_bytes(b"abc")
            calls=[]
            def run(cmd,**kw):
                calls.append(cmd)
                if "push" in cmd:return ""
                if cmd[-1]=="realpath /storage/emulated/0":return "/storage/emulated/0"
                if "realpath" in cmd[-1]:return "/storage/emulated/0/Download"
                if cmd[-1].startswith("stat"):return "3"
                if "set -C" in cmd[-1]:return ""
                raise AssertionError(cmd)
            name=upload_shared(run,"adb","ABC",p)
            self.assertTrue(name.startswith("hello-droiddesk-"))
            self.assertTrue(any("push" in c for c in calls))
