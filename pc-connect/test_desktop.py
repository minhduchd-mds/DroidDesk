import unittest,tempfile
from pathlib import Path
from desktop_design import mix,draw_wallpaper,THEMES
from desktop_state import launch_geometry,dock_items,live_packages,event_add
from finder_core import checked_remote,download_shared,MAX_BYTES

class DesktopTests(unittest.TestCase):
    def test_wallpaper(self):
        self.assertEqual(mix("#000000","#ffffff",.5),"#808080")
        class Canvas:
            def __init__(self):self.rect=0;self.poly=0
            def delete(self,*a):pass
            def create_rectangle(self,*a,**k):self.rect+=1
            def create_polygon(self,*a,**k):self.poly+=1
            def tag_lower(self,*a):pass
        c=Canvas();draw_wallpaper(c,3840,2160,"Aurora")
        self.assertEqual((c.rect,c.poly),(48,3))
        self.assertEqual(len(THEMES),3)
    def test_layout(self):
        left=launch_geometry(1920,1080,0,"Nửa trái")
        right=launch_geometry(1920,1080,0,"Nửa phải")
        self.assertLess(left["--window-x"]+left["--window-width"],right["--window-x"])
        self.assertLessEqual(right["--window-x"]+right["--window-width"],1920)
        with self.assertRaises(ValueError):launch_geometry(1920,1080,0,"bad")
    def test_dock(self):
        self.assertEqual(dock_items(["b","x"],["a","b"],["c"],["a","b","c"]),["c","a","b"])
        class P:
            def __init__(self,code):self.code=code
            def poll(self):return self.code
        self.assertEqual(live_packages({("A","com.x.y"):(P(None),None),("A","com.z.y"):(P(0),None),("A","audio-only"):(P(None),None)},"A"),["com.x.y"])
    def test_events(self):
        e=[]
        for i in range(55):event_add(e,str(i),"now")
        event_add(e,"54","later")
        self.assertEqual(len(e),50);self.assertEqual(e[0][1],"5")
    def fake(self,data=b"abc",resolved="/storage/emulated/0/Download/a.txt"):
        def run(cmd,**kw):
            if cmd[-1]=="realpath /storage/emulated/0":return "/storage/emulated/0\n"
            if "realpath" in cmd[-1]:return resolved+"\n"
            if cmd[-1].startswith("stat"):return str(len(data))
            raise AssertionError(cmd)
        return run
    def fake_stream(self,cmd,sink,limit,timeout):
        self.assertIn("-T",cmd);self.assertEqual(limit,3)
        sink.write(b"abc");return 3
    def test_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"a.txt"
            self.assertEqual(download_shared(self.fake(),"adb","A",["Download","a.txt"],p,stream=self.fake_stream),"a.txt")
            self.assertEqual(p.read_bytes(),b"abc")
            with self.assertRaises(FileExistsError):download_shared(self.fake(),"adb","A",["Download","a.txt"],p,stream=self.fake_stream)
    def test_scope(self):
        with self.assertRaises(ValueError):checked_remote(self.fake(resolved="/data/private"),"adb","A",["Download","a.txt"],"f")
        with self.assertRaises(ValueError):checked_remote(self.fake(),"adb","A",["Download",".."],"f")
