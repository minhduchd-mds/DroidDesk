import unittest
from workspace_core import launcher_packages,safe_shared_path,listing_command,file_entries,window_geometry
from connect import PERFORMANCE,session_budget,bridge_command
class WorkspaceTests(unittest.TestCase):
    def test_launcher(self):
        self.assertEqual(launcher_packages("2 activities found:\n  com.android.settings/.Settings\n com.example.app/com.example.Main\nbad;cmd/.Main"),["com.android.settings","com.example.app"])
    def test_paths(self):
        self.assertEqual(safe_shared_path(["Download","my folder"]),"/storage/emulated/0/Download/my folder")
        for parts in (["Android"],["Download",".."],["Download","/etc"],["Download","x\nz"],[]):
            with self.assertRaises(ValueError):safe_shared_path(parts)
        self.assertIn("'/storage/emulated/0/Download/a; b'",listing_command("adb","ABC",["Download","a; b"],"d")[-1])
    def test_files(self):
        self.assertEqual(file_entries("/storage/emulated/0/Download/a.txt\0/storage/emulated/0/Download/nested/b\0/etc/passwd\0",["Download"]),["a.txt"])
    def test_window(self):
        g=window_geometry(1920,1080,1)
        self.assertEqual(g["--window-width"],400)
        self.assertLess(g["--window-height"],1080)
    def test_bridge_capability(self):
        # bridgeInit trên điện thoại ghi cả pc-files-capability (PcBridge.init); máy tính chỉ gọi đúng phương thức.
        self.assertIn("bridgeInit",bridge_command("adb","ABC","a"*32,True))
    def test_smooth_single_stream(self):
        self.assertEqual(session_budget("Mượt 60 FPS (thử)","app"),("720x1280/240",60,"6M"))
        self.assertEqual(PERFORMANCE["Mượt 60 FPS (thử)"]["limit"],1)
