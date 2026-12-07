import unittest
from metrics import analyze
class MetricsTest(unittest.TestCase):
    def test_log(self):
        x=analyze("INFO: 58 fps (+2 frames skipped)\nINFO: 60 fps\n[server] INFO: DDLAB RELEASED\n[server] INFO: DDLAB RECREATED",[100,120,80])
        self.assertEqual(x["mean_rendered_fps"],59)
        self.assertEqual(x["host_skip_percent"],1.667)
        self.assertEqual(x["logged_release_recreate_cycles"],1)
        self.assertEqual(x["latency_p95_ms"],120)
    def test_unknown(self):
        x=analyze("configured 60 fps")
        self.assertIsNone(x["mean_rendered_fps"]);self.assertIsNone(x["latency_p95_ms"])
        self.assertTrue(analyze("DDLAB RELEASED")["unmatched_release_at_end"])
    def test_bad_latency(self):
        with self.assertRaises(ValueError):analyze("",[-1])
