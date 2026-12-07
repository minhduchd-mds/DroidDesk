import unittest
from lifecycle_policy import eligible_package,stop_guard
from lifecycle_state import Lifecycle
from process_inspector import process_ids,pss_kib,mem_available_kib,stop_package

APP="com.zhiliaoapp.musically"
KEY=("ABC",APP)
class LifecycleTests(unittest.TestCase):
    def test_opt_in_and_close(self):
        m=Lifecycle();m.started(KEY)
        self.assertFalse(m.ended(KEY,0,True))
        m.started(KEY);m.allow(KEY);self.assertTrue(m.ended(KEY,0,True))
        self.assertTrue(m.can_stop(KEY))
    def test_crash_does_not_prompt(self):
        m=Lifecycle();m.started(KEY);m.allow(KEY)
        self.assertFalse(m.ended(KEY,1,True))
    def test_disconnect_revokes(self):
        m=Lifecycle();m.started(KEY);m.allow(KEY);m.disconnect("ABC")
        self.assertFalse(m.ended(KEY,0,False));self.assertFalse(m.can_stop(KEY))
    def test_shutdown_does_not_prompt(self):
        m=Lifecycle();m.started(KEY);m.allow(KEY);m.mark_close(KEY,"exit")
        self.assertFalse(m.ended(KEY,0,True))
    def test_system_and_untracked(self):
        m=Lifecycle()
        with self.assertRaises(ValueError):m.allow(KEY)
        key=("ABC","com.android.settings");m.started(key)
        with self.assertRaises(ValueError):m.allow(key)
        self.assertFalse(eligible_package("com.android.systemui"))
        self.assertFalse(eligible_package("com.demo;cmd"))
    def test_process_matching(self):
        self.assertEqual(process_ids("PID NAME\n1 "+APP+"\n2 "+APP+":service\n3 "+APP+".fake\n",APP),[1,2])
        with self.assertRaises(ValueError):process_ids("permission denied",APP)
    def test_pss(self):
        self.assertEqual(pss_kib("TOTAL PSS: 400,000 TOTAL RSS: 500000\nTOTAL PSS: 20000"),420000)
        self.assertEqual(pss_kib("  TOTAL  12345  0  0  0"),12345)
        self.assertIsNone(pss_kib("unknown"))
        self.assertEqual(mem_available_kib("MemAvailable:  10000 kB"),10000)
    def fake(self,system=False,home=False,admin=False,user="0"):
        calls=[]
        def run(cmd,**kwargs):
            calls.append(cmd);args=cmd[3:]
            if args==["get-state"]:return "device\n"
            if args[:3]==["shell","am","get-current-user"]:return user
            if args[:4]==["shell","pm","list","packages"]:
                if "-3" in args:return "package:"+APP
                return "package:"+APP if system else "package:com.android.settings"
            if args[:4]==["shell","cmd","package","resolve-activity"]:return (APP if home else "com.android.launcher")+"/.Main"
            if args[:2]==["shell","settings"]:return "null"
            if args==["shell","dumpsys","device_policy"]:return "Device policy "+(APP if admin else "none")
            if args==["shell","dumpsys","package",APP]:return "Package ["+APP+"]\n flags=[ HAS_CODE ]"
            if args==["shell","am","force-stop","--user","0",APP]:return ""
            if args==["shell","ps","-A","-o","PID,NAME"]:return "PID NAME\n"
            raise AssertionError(args)
        return run,calls
    def test_guard_and_verification(self):
        run,calls=self.fake()
        self.assertEqual(stop_package(run,"adb","ABC",APP)["pids"],[])
        self.assertIn(["adb","-s","ABC","shell","am","force-stop","--user","0",APP],calls)
    def test_fail_closed(self):
        for kwargs in ({"system":True},{"home":True},{"admin":True},{"user":"10"}):
            run,calls=self.fake(**kwargs)
            with self.assertRaises(ValueError):stop_package(run,"adb","ABC",APP)
            self.assertFalse(any("force-stop" in c for c in calls))
