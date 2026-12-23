import unittest
import connect
from connect import performance_options, session_budget, valid_resolution, PERFORMANCE, bridge_command, bridge_requests, child_command, devices_from_output, packages_from_output, app_command, device_states, endpoint, pair_command, connection_summary, session_options, mirror_command, DESKTOP_SIZE, DESKTOP_PACKAGE

class ConnectTests(unittest.TestCase):
    def test_devices(self):
        self.assertEqual(devices_from_output("List of devices attached\nABC device\nDEF unauthorized\nXYZ offline\n192.168.1.2:1234 device\n"), ["ABC","192.168.1.2:1234"])
    def test_packages(self):
        self.assertEqual(packages_from_output("package:com.android.settings\npackage:bad;cmd\npackage:com.android.settings\n"),["com.android.settings"])
    def test_app(self):
        cmd=app_command("scrcpy","ABC","com.android.settings","1280x800/160","--new-display --start-app --flex-display --no-vd-destroy-content")
        self.assertIn("--window-title=DroidDesk · com.android.settings",cmd)
        desk=app_command("scrcpy","ABC","com.droiddesk.workspace","1920x1080/160","--new-display --start-app")
        self.assertIn("--window-title=DroidDesk",desk)
        self.assertFalse(any("com.droiddesk.workspace" in a for a in desk if a.startswith("--window-title")))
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
        # 0.22.3+: không dùng run-as (bản phát hành), đi qua ContentProvider chỉ cho ADB shell
        init=bridge_command("adb","ABC",token,True)
        self.assertNotIn("run-as"," ".join(init))
        self.assertEqual(init[-6:],["--uri","content://com.droiddesk.workspace.catalog","--method","bridgeInit","--arg",token])
        self.assertEqual(bridge_command("adb","ABC",token)[-3],"bridgePoll")
        # "content call" trả Bundle[{r=dòng1,dòng2}]
        bundle=f"Result: Bundle[{{r={token}|{request}|com.android.settings,{token}|{request}|bad;cmd}}]"
        self.assertEqual(list(bridge_requests(bundle,token)),[(request,"com.android.settings")])
        with self.assertRaises(ValueError):
            bridge_command("adb","ABC","bad;cmd",True)
    def test_phone_handshake_and_desktop_geometry(self):
        from connect import device_models,hello_command,hello_reply,desktop_geometry
        self.assertEqual(device_models("List of devices attached\nA device product:x model:Redmi_Note_10_Pro device:y\nB unauthorized usb:1-1\n"),{"A":"Redmi Note 10 Pro"})
        self.assertEqual(hello_command("adb","A","Máy của An; rm -rf")[-1],"M-y-c-a-An-rm--rf")
        self.assertEqual(hello_command("adb","A","***")[-1],"PC")
        self.assertEqual(hello_reply("Result: Bundle[{open=true, auto=false}]"),{"open":True,"auto":False})
        self.assertIsNone(hello_reply("Error while accessing provider"))
        self.assertEqual(desktop_geometry(100,60,1600,900,1.25),{"--window-x":"125","--window-y":"75","--window-width":"2000","--window-height":"1125"})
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

class KeepAwakeTests(unittest.TestCase):
    def test_prefers_the_option_that_changes_no_phone_setting(self):
        self.assertIn("--keep-active",session_options("--stay-awake --keep-active --no-audio",keep_awake=True))
        self.assertNotIn("--stay-awake",session_options("--stay-awake --keep-active --no-audio",keep_awake=True))
        self.assertIn("--stay-awake",session_options("--stay-awake --no-audio",keep_awake=True))

class CloseAppsWithDisplayTests(unittest.TestCase):
    def test_miui_never_moves_windows_back_to_the_phone(self):
        cmd=["e","--no-vd-destroy-content","--x"]
        self.assertEqual(connect.close_apps_with_display(cmd,True),["e","--x"]);self.assertEqual(connect.close_apps_with_display(cmd,False),cmd)

class KeyguardTests(unittest.TestCase):
    def test_reads_the_lock_state(self):
        self.assertTrue(connect.keyguard_showing("    isKeyguardShowing=true\n"));self.assertFalse(connect.keyguard_showing("isKeyguardShowing=false"));self.assertFalse(connect.keyguard_showing(""))

class EngineFailureTests(unittest.TestCase):
    def test_only_encoder_trouble_lowers_the_quality(self):
        for line in ("[server] ERROR: Could not open video encoder","android.media.MediaCodec$CodecException: Error 0x80001001","Capture/encoding error"):
            self.assertTrue(connect.encoder_failed(["INFO: x",line]),line)
        for line in ("java.lang.ClassNotFoundException: com.genymobile.scrcpy.Server","ERROR: Server connection failed","Aborted"):
            self.assertFalse(connect.encoder_failed([line]),line)

class RefreshPaceTests(unittest.TestCase):
    def test_replug_is_seen_quickly_once_the_session_ended(self):
        self.assertFalse(connect.refresh_due(100,95,True));self.assertTrue(connect.refresh_due(105,95,True))
        self.assertFalse(connect.refresh_due(96,95,False));self.assertTrue(connect.refresh_due(97,95,False))

if __name__ == "__main__":
    unittest.main()
