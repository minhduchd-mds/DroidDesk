import unittest
from connect import performance_options, session_budget, valid_resolution, PERFORMANCE, bridge_command, bridge_requests, child_command, devices_from_output, packages_from_output, app_command, device_states, endpoint, pair_command, connection_summary, session_options, mirror_command, DESKTOP_SIZE, DESKTOP_PACKAGE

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

    def test_bridge_token_and_stale_requests(self):
        token="a"*32
        request="12345678-1234-1234-1234-123456789abc"
        text=f"{token}|{request}|com.android.settings\n"+"b"*32+f"|{request}|com.android.chrome\n"+f"{token}|{request}|bad;cmd\n"
        self.assertEqual(list(bridge_requests(text,token)),[(request,"com.android.settings")])
        self.assertIn("run-as com.droiddesk.workspace",bridge_command("adb","ABC",token,True)[-1])
        with self.assertRaises(ValueError):
            bridge_command("adb","ABC","bad;cmd",True)
    def test_child_window_has_controls_and_no_audio_conflict(self):
        flags="--new-display --start-app --no-power-on --no-vd-destroy-content --window-width --window-height --window-x --window-y --max-fps"
        cmd=child_command("scrcpy","ABC","com.android.settings",flags,1920,1080,1)
        self.assertIn("--new-display=540x960/180",cmd)
        self.assertIn("--window-width=400",cmd)
        self.assertIn("--no-audio",cmd)
        self.assertNotIn("--no-vd-destroy-content",cmd)
        self.assertNotIn("--window-borderless",cmd)

    def test_performance_budgets(self):
        self.assertEqual(session_budget("Cân bằng","desktop"),("1280x720/120",15,"1M"))
        self.assertEqual(session_budget("Cân bằng","app"),("540x960/180",30,"2M"))
        self.assertEqual(session_budget("Tiết kiệm","app"),("480x854/160",20,"1M"))
        self.assertEqual(session_budget("Cân bằng","manual","1920x1080/240"),("960x540/120",30,"2M"))
        self.assertEqual(PERFORMANCE["Cân bằng"]["limit"],3)
        self.assertTrue(valid_resolution("540x960/180"))
        self.assertFalse(valid_resolution("9999x9999/160"))
        self.assertFalse(valid_resolution("540x960/180;cmd"))
    def test_performance_flags(self):
        args=performance_options("--max-fps --video-bit-rate --video-codec --video-buffer",15,"1M")
        self.assertEqual(args,["--max-fps=15","--video-bit-rate=1M","--video-codec=h264","--video-buffer=0"])
        self.assertEqual(performance_options("--help",15,"1M"),[])

if __name__ == "__main__":
    unittest.main()
