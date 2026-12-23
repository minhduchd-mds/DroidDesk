import unittest
from host_media import decoder_args,audio_command,video_count
from adaptive_scheduler import battery_temperature,snapshot,admission,describe
from lifecycle_state import Lifecycle
class SchedulerTests(unittest.TestCase):
    def test_decoder(self):
        self.assertEqual(decoder_args("--hwdec","native","Darwin"),["--hwdec=videotoolbox"])
        self.assertEqual(decoder_args("--hwdec","native","Windows"),["--hwdec=d3d11va"])
        self.assertEqual(decoder_args("--hwdec","auto","Darwin"),["--hwdec=auto"])
        self.assertEqual(decoder_args("--hwdec","disabled","Windows"),["--hwdec=disabled"])
        self.assertEqual(decoder_args("--help","auto","Darwin"),[])
        with self.assertRaises(ValueError):decoder_args("--help","native","Windows")
    def test_audio(self):
        flags="--no-video --no-control --audio-codec --audio-buffer --audio-dup --no-power-on --audio-source --require-audio"
        cmd=audio_command("scrcpy","ABC",flags,"opus",100,True)
        self.assertIn("--no-video",cmd);self.assertIn("--no-control",cmd)
        self.assertIn("--audio-dup",cmd);self.assertIn("--audio-buffer=100",cmd)
        self.assertIn("--audio-source=playback",cmd);self.assertIn("--require-audio",cmd)
        output=audio_command("scrcpy","ABC",flags,"aac",100,False)
        self.assertIn("--audio-source=output",output);self.assertIn("--audio-codec=aac",output)
        self.assertNotIn("--audio-dup",output)
        with self.assertRaises(ValueError):audio_command("scrcpy","ABC",flags.replace("--require-audio",""),"aac")
        self.assertNotIn("--new-display",cmd)
        with self.assertRaises(ValueError):audio_command("scrcpy","ABC",flags,"opus",999)
        # Bản scrcpy có --no-window: phiên âm thanh không mở cửa sổ trống mang tên model máy.
        self.assertNotIn("--no-window",cmd)
        quiet=audio_command("scrcpy","ABC",flags+" --no-window","opus",100,False)
        self.assertIn("--no-window",quiet)
        self.assertEqual(video_count([("ABC","audio-only"),("ABC","com.demo.app"),("DEF","phone")],"ABC"),1)
    def test_sensor(self):
        self.assertEqual(battery_temperature("  temperature: 425"),42.5)
        self.assertIsNone(battery_temperature("temperature: 9999"))
        def run(cmd,**kwargs):
            if "thermalservice" in cmd:return "Thermal Status: 2"
            if "battery" in cmd:return "temperature: 405"
            return "MemAvailable:  1048576 kB"
        self.assertEqual(snapshot(run,"adb","ABC"),{"thermal":2,"available_kib":1048576,"battery_c":40.5})
        self.assertIn("không rõ",describe({}))
    def test_admission(self):
        self.assertEqual(admission("Chất lượng cao",False,1,{})[0],"Cân bằng")
        self.assertEqual(admission("Cân bằng",False,2,{})[0],"Tiết kiệm")
        self.assertEqual(admission("Cân bằng",False,0,{"thermal":3})[0],"Tiết kiệm")
        self.assertEqual(admission("Cân bằng",False,0,{"available_kib":1000})[0],"Tiết kiệm")
        self.assertEqual(admission("Chất lượng cao",False,2,{},False)[0],"Chất lượng cao")
        with self.assertRaises(ValueError):admission("Cân bằng",True,0,{"thermal":3})
        with self.assertRaises(ValueError):admission("Cân bằng",False,0,{"battery_c":48})
    def test_park_does_not_prompt_stop(self):
        key=("ABC","com.zhiliaoapp.musically")
        m=Lifecycle();m.started(key);m.allow(key);m.mark_close(key,"park")
        self.assertFalse(m.ended(key,0,True))
