import unittest
from launch_compat import compatible_window_args,launch_error
from launch_queue import LaunchQueue
from connect import app_command,child_command,DESKTOP_PACKAGE
FLAGS="--new-display --start-app --flex-display --no-vd-destroy-content --window-width --window-height --window-x --window-y --no-power-on"
class LaunchRegressionTests(unittest.TestCase):
    def test_native_explicit_geometry(self):
        raw=app_command("scrcpy","ABC","com.demo.app","540x960/180",FLAGS)
        self.assertIn("--flex-display",raw)
        fixed=compatible_window_args(raw+["--window-width=400","--window-height=600"])
        self.assertNotIn("--flex-display",fixed)
        self.assertIn("--start-app=com.demo.app",fixed)
        self.assertIn("--window-width=400",fixed)
        self.assertEqual(compatible_window_args(fixed),fixed)
    def test_android_bridge_child(self):
        cmd=child_command("scrcpy","ABC","com.demo.app",FLAGS,1920,1080,1)
        self.assertNotIn("--flex-display",cmd)
        self.assertNotIn("--no-vd-destroy-content",cmd)
        self.assertIn("--window-height=700",cmd)
        self.assertIn("--start-app=com.demo.app",cmd)
    def test_desktop_keeps_flex_without_dimensions(self):
        cmd=app_command("scrcpy","ABC",DESKTOP_PACKAGE,"1280x720/120",FLAGS)
        self.assertIn("--flex-display",compatible_window_args(cmd))
    def test_error_retains_cause(self):
        self.assertIn("incompatible",launch_error(["ERROR: incompatible options","INFO: exit"],1))
    def test_queue_dedup_and_expiry(self):
        q=LaunchQueue()
        self.assertTrue(q.put("A","com.demo.app","540x960/180",now=1))
        self.assertTrue(q.put("A","com.demo.app","540x960/180",now=2))
        self.assertEqual(len(q.items),1)
        self.assertEqual(q.take("A",True,now=3),("com.demo.app","540x960/180",False))
        q.put("A","com.demo.app",None,now=4)
        self.assertIsNone(q.take("A",True,now=25))
        q.put("A","com.demo.app",None,now=30)
        self.assertIsNone(q.take("B",True,now=31))
        q.put("A","com.demo.app",None,now=40)
        self.assertIsNone(q.take("A",False,now=41))
