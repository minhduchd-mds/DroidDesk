import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from ultra_engine import clean_engine_env,validate_lab,lab_args
from ultra_report import session_report
class UltraTests(unittest.TestCase):
    def test_clean_env(self):
        with patch.dict(os.environ,{"SCRCPY_SERVER_PATH":"bad","DROIDDESK_LAB_SUSPEND":"1","DROIDDESK_LAB_ADAPTIVE":"1"}):
            env=clean_engine_env("adb")
            from ultra_engine import ENGINE_SERVER
            self.assertEqual(env.get("SCRCPY_SERVER_PATH"),str(ENGINE_SERVER) if ENGINE_SERVER.is_file() else None,"chỉ dùng máy chủ DroidDesk, bỏ biến lạ")
            self.assertNotIn("DROIDDESK_LAB_SUSPEND",env)
            self.assertEqual(env["ADB"],"adb")
    def test_lab_validation(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):validate_lab(d,lambda _: "scrcpy 5.0.1-ddlab.2")
            root=Path(d)
            (root/("scrcpy.exe" if os.name=="nt" else "scrcpy")).touch()
            (root/"scrcpy-server").touch()
            with self.assertRaises(ValueError):validate_lab(d,lambda _: "scrcpy 5.0.1")
            exe,server=validate_lab(d,lambda _: "scrcpy 5.0.1-ddlab.2")
            self.assertTrue(Path(exe).is_file())
            self.assertTrue(Path(server).is_file())
            self.assertIn("--no-audio",lab_args(exe,"ABC","com.demo.app"))
            with self.assertRaises(ValueError):lab_args(exe,"ABC","bad;cmd")
    def test_report(self):
        r=session_report(("secret-serial","com.demo.app"),("Cân bằng","720x1280/240",30),None)
        self.assertIsNone(r["fps_log"])
        self.assertNotIn("secret-serial",str(r))
        self.assertEqual(r["fps_cap"],30)
