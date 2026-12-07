import unittest
from desktop_audio import audio_requested,audio_state,audio_api_ok
from host_media import audio_command
from connect import child_command
class DesktopAudioTests(unittest.TestCase):
    def test_output_only(self):
        self.assertTrue(audio_requested("Máy tính"))
        self.assertFalse(audio_requested("Điện thoại"))
        self.assertTrue(audio_state({("A","audio-only")},"A"))
        self.assertFalse(audio_state({("B","audio-only"),("A","com.demo.app")},"A"))
        with self.assertRaises(ValueError):audio_api_ok(29,False)
        with self.assertRaises(ValueError):audio_api_ok(32,True)
        audio_api_ok(30,False);audio_api_ok(33,True)
    def test_bridge_video_no_audio(self):
        flags="--new-display --start-app --window-width --window-height --flex-display"
        cmd=child_command("scrcpy","A","com.demo.app",flags,1280,720,0)
        self.assertIn("--no-audio",cmd)
        self.assertNotIn("--flex-display",cmd)
