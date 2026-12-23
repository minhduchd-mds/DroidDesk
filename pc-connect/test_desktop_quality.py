import os,tempfile,unittest
import desktop_quality as dq
from connect import valid_resolution
from mxui_prefs import load_desktop_level,save_desktop_level

class DesktopQualityTests(unittest.TestCase):
    def test_default_follows_the_window_up_to_2k(self):
        self.assertEqual(dq.DEFAULT_LEVEL,dq.AUTO_LEVEL)
        self.assertEqual(dq.budget(dq.DEFAULT_LEVEL,(1651,928)),("2472x1392/262",60,"24M"))
        self.assertEqual(dq.budget(dq.DEFAULT_LEVEL),("1920x1080/203",60,"16M"),"chưa biết cỡ cửa sổ")
        self.assertEqual(dq.budget(dq.LABELS[1],(1651,928)),("3840x2160/406",60,"40M"),"chọn tay thì giữ đúng mức đã chọn")
        for w,h in ((1000,562),(1651,928),(2200,1238),(3300,1856)):
            size,_,_=dq.budget(dq.AUTO_LEVEL,(w,h));self.assertTrue(valid_resolution(size),size)
            dw,dh=map(int,size.split("/")[0].split("x"));self.assertLessEqual(dw,min(w*1.5,2560));self.assertGreaterEqual(dw,min(w,2552));self.assertEqual((dw%8,dh%8),(0,0))
            self.assertAlmostEqual(dw*160/int(size.split("/")[1]),1512,delta=8);self.assertAlmostEqual(dw/dh,w/h,delta=.02)
        with tempfile.TemporaryDirectory() as d:
            p=os.path.join(d,"ui.json")
            self.assertEqual(load_desktop_level(p),dq.DEFAULT_LEVEL)
            save_desktop_level(dq.LABELS[2],p);self.assertEqual(load_desktop_level(p),dq.LABELS[2])
            with self.assertRaises(ValueError):save_desktop_level("8K",p)
    def test_every_level_is_a_valid_scrcpy_display(self):
        for label in dq.LABELS:
            size,fps,bitrate=dq.budget(label)
            self.assertTrue(valid_resolution(size),size)
            w,h=map(int,size.split("/")[0].split("x"));dpi=int(size.split("/")[1])
            # Giao diện Desktop giữ 1512 dp chiều ngang (khung Figma) ở mọi mức.
            self.assertAlmostEqual(w*160/dpi,1512,delta=8)
    def test_fallback_chain(self):
        chain=[dq.DEFAULT_LEVEL]
        while dq.lower(chain[-1]):chain.append(dq.lower(chain[-1]))
        self.assertEqual([c.split(" ·")[0] for c in chain],["Tự động","Full HD","HD"])
        self.assertEqual(dq.lower(dq.LABELS[1]),dq.LABELS[2])
    def test_requests_from_android_desktop(self):
        self.assertTrue(dq.from_request("com.droiddesk.res1080").startswith("Full HD"))
        self.assertIsNone(dq.from_request("com.droiddesk.res9999"))
        self.assertIsNone(dq.from_request("com.evil.res1080"))
        cmds=dq.freeform_commands("adb","ABC")
        self.assertEqual(cmds[0],["adb","-s","ABC","shell","settings","put","global","enable_freeform_support","1"])
        self.assertEqual(len(cmds),3)
        self.assertEqual(cmds[-1][-3:],["com.droiddesk.workspace","SYSTEM_ALERT_WINDOW","allow"])

if __name__=="__main__":unittest.main()
