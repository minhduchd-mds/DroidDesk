import unittest
from connect import devices_from_output, packages_from_output, app_command, device_states, endpoint, pair_command, connection_summary, session_options, mirror_command, DESKTOP_SIZE, DESKTOP_PACKAGE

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

    def test_unauthorized_and_offline(self):
        states = device_states("List of devices attached\nUSB1 unauthorized\nUSB2 offline\nUSB3 device product:phone\n")
        self.assertEqual(states, {"USB1":"unauthorized","USB2":"offline","USB3":"device"})
        self.assertEqual(connection_summary(states),"1 ready · 1 awaiting approval · 1 offline")
    def test_endpoint(self):
        self.assertEqual(endpoint("192.168.1.20:37111"),"192.168.1.20:37111")
        self.assertEqual(endpoint("[fe80::1]:1234"),"[fe80::1]:1234")
        for value in ["127.0.0.1:1234","192.168.1.20:0","192.168.1.20:65536","example.com:123","--help","192.168.1.20:12;cmd"]:
            with self.assertRaises(ValueError):
                endpoint(value)
    def test_pair_code_is_not_command_argument(self):
        cmd=pair_command("adb","192.168.1.20:1234","123456")
        self.assertEqual(cmd,["adb","pair","192.168.1.20:1234"])
        with self.assertRaises(ValueError):
            pair_command("adb","192.168.1.20:1234","123")

    def test_screen_off_and_audio(self):
        flags="--turn-screen-off --stay-awake --no-power-on --new-display --start-app"
        cmd=app_command("scrcpy","ABC",DESKTOP_PACKAGE,DESKTOP_SIZE,flags,audio=True,screen_off=True,keep_awake=True,codec="aac")
        self.assertIn("--turn-screen-off",cmd)
        self.assertIn("--stay-awake",cmd)
        self.assertIn("--audio-codec=aac",cmd)
        self.assertIn("--new-display=1920x1080/160",cmd)
        self.assertNotIn("--no-audio",cmd)
    def test_secondary_session(self):
        cmd=mirror_command("scrcpy","ABC","--no-power-on",audio=False,power_on=False)
        self.assertIn("--no-power-on",cmd)
        self.assertIn("--no-audio",cmd)
        self.assertNotIn("--stay-awake",cmd)
    def test_audio_dup_and_missing_flag(self):
        self.assertIn("--audio-dup",session_options("--audio-dup",audio=True,duplicate=True))
        with self.assertRaises(ValueError):
            session_options("",audio=True,duplicate=True)
        with self.assertRaises(ValueError):
            session_options("",screen_off=True)

if __name__ == "__main__":
    unittest.main()
