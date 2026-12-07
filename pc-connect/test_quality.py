import json,unittest
from stream_quality import parse_caps,plan,extra_flags,fetch_caps
from stream_metrics import fps_summary,thermal_status
from connect import valid_resolution
class QualityTests(unittest.TestCase):
    def fixture(self):
        return parse_caps(json.dumps({"schema":1,"encoders":[
            {"name":"c2.qti.avc.encoder","mime":"video/avc","hardware":True,"bitrate_max":20000000,"modes":["1280x720@60","720x1280@60"]},
            {"name":"c2.qti.hevc.encoder","mime":"video/hevc","hardware":True,"bitrate_max":45000000,"modes":["3840x2160@60"]},
            {"name":"c2.android.avc.encoder","mime":"video/avc","hardware":False,"bitrate_max":100000000,"modes":["3840x2160@60"]}]}))
    def test_plan(self):
        rows=self.fixture()
        self.assertEqual(plan(rows,"720p60","h264",True),("720x1280/240",60,"6M","c2.qti.avc.encoder"))
        self.assertEqual(plan(rows,"4K60","h265"),("3840x2160/240",60,"40M","c2.qti.hevc.encoder"))
        with self.assertRaises(ValueError):plan(rows,"4K60","h264")
        with self.assertRaises(ValueError):plan(rows,"4K60","h265",True)
    def test_validation(self):
        self.assertTrue(valid_resolution("3840x2160/240"))
        self.assertTrue(valid_resolution("2160x3840/240"))
        self.assertFalse(valid_resolution("3840x3840/240"))
        with self.assertRaises(ValueError):parse_caps('{"schema":2,"encoders":[]}')
        with self.assertRaises(ValueError):fetch_caps(lambda *a,**k:"Error","adb","ABC")
    def test_options(self):
        self.assertEqual(extra_flags("--video-codec --video-buffer --video-encoder --print-fps","h265",50,"c2.test.encoder",True),
            ["--video-codec=h265","--video-buffer=50","--video-encoder=c2.test.encoder","--print-fps"])
        with self.assertRaises(ValueError):extra_flags("--help","h265")
    def test_fps(self):
        self.assertEqual(fps_summary("INFO: 60 fps\nINFO: 58 fps (+2 frames skipped)\nConfigured max 60 fps"),{"count":2,"mean":59.0,"min":58,"max":60})
        self.assertIsNone(fps_summary("Configured max 60 fps"))
        self.assertEqual(thermal_status("Thermal Status: 3"),3)
