import unittest
import window_helper as wh


class WindowHelperTests(unittest.TestCase):
    def test_apk_path_accepts_modern_paths(self):
        out = "package:/data/app/~~Zx3Q==/com.droiddesk.workspace-AbC_d=/base.apk\n"
        self.assertEqual(wh.apk_path(out), "/data/app/~~Zx3Q==/com.droiddesk.workspace-AbC_d=/base.apk")

    def test_apk_path_rejects_shell_tricks(self):
        for bad in ("package:/data/app/x/base.apk; rm -rf /", "package:/data/app/$(id)/base.apk", "package:/sdcard/base.apk",
                    "package:/data/app/../../x/base.apk", "package:/data/app/a b/base.apk", ""):
            self.assertIsNone(wh.apk_path(bad), bad)

    def test_uid(self):
        self.assertEqual(wh.app_uid("package:com.droiddesk.workspace uid:10234\n"), 10234)
        self.assertIsNone(wh.app_uid("package:com.droiddesk.workspace.evil uid:10234"))
        self.assertIsNone(wh.app_uid("package:com.droiddesk.workspace uid:2000"))

    def test_command(self):
        cmd = wh.helper_command("adb", "S1", "/data/app/com.droiddesk.workspace-1/base.apk", 10234)
        self.assertEqual(cmd[:4], ["adb", "-s", "S1", "shell"])
        self.assertEqual(cmd[4], "CLASSPATH=/data/app/com.droiddesk.workspace-1/base.apk app_process /system/bin com.droiddesk.workspace.WmHelper 10234")
        with self.assertRaises(ValueError): wh.helper_command("adb", "S1", "/data/app/x;id/base.apk", 10234)
        with self.assertRaises(ValueError): wh.helper_command("adb", "S1", "/data/app/x/base.apk", 2000)

    def test_overlay(self):
        self.assertEqual(wh.overlay_command("adb", "S1"), ["adb", "-s", "S1", "shell", "appops", "set", "com.droiddesk.workspace", "SYSTEM_ALERT_WINDOW", "allow"])


if __name__ == "__main__":
    unittest.main()
