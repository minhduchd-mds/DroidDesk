import unittest
from connect import devices_from_output, packages_from_output, app_command

class ConnectTests(unittest.TestCase):
    def test_devices(self):
        self.assertEqual(devices_from_output("List of devices attached\nABC device\nDEF unauthorized\nXYZ offline\n192.168.1.2:1234 device\n"), ["ABC","192.168.1.2:1234"])
    def test_packages(self):
        self.assertEqual(packages_from_output("package:com.android.settings\npackage:bad;cmd\npackage:com.android.settings\n"),["com.android.settings"])
    def test_app(self):
        cmd=app_command("scrcpy","ABC","com.android.settings","1280x800/160","--new-display --start-app --flex-display --no-vd-destroy-content")
        self.assertIn("--start-app=com.android.settings",cmd)
        self.assertIn("--new-display=1280x800/160",cmd)
        self.assertIn("--no-audio",cmd)
        self.assertIn("--flex-display",cmd)
    def test_invalid(self):
        for package in ["--help","a;ls",""]:
            with self.assertRaises(ValueError):
                app_command("scrcpy","ABC",package,"1280x800/160","--new-display --start-app")
    def test_old_version(self):
        with self.assertRaises(ValueError):
            app_command("scrcpy","ABC","com.android.settings","1280x800/160","--help")

if __name__ == "__main__":
    unittest.main()
