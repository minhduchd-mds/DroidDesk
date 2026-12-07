import tempfile,unittest
from pathlib import Path
from run_lab import build_args
from state_evidence import state_report
class StabilizationTest(unittest.TestCase):
    def test_reverse_channel(self):
        x=state_report("INFO: DDLAB ACK STATE 4\nINFO: DDLAB ACK STATE 1\nINFO: DDLAB ACK STATE 3\nINFO: DDLAB ACK STATE 2\n")
        self.assertEqual(x["release_resume_pairs"],1)
        self.assertEqual(x["anomalies"],0)
        self.assertEqual(state_report("DDLAB RELEASED")["reports"],0)
        self.assertEqual(state_report("INFO: DDLAB ACK STATE 2")["anomalies"],1)
    def test_launcher(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(ValueError):build_args(root,"ABC","com.demo.app")
            (root/("scrcpy.exe" if os.name=="nt" else "scrcpy")).touch()
            (root/"scrcpy-server").touch()
            cmd,env=build_args(root,"ABC","com.demo.app",True,False)
            self.assertIn("--serial=ABC",cmd)
            self.assertIn("--no-audio",cmd)
            self.assertEqual(env["DROIDDESK_LAB_SUSPEND"],"1")
            self.assertEqual(env["DROIDDESK_LAB_ADAPTIVE"],"0")
            with self.assertRaises(ValueError):build_args(root,"ABC","bad;cmd")
