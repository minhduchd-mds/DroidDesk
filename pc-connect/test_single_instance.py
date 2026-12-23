import os,tempfile,unittest
from single_instance import SingleInstance
from ultra_engine import clean_engine_env,BRANDING

class SingleInstanceTests(unittest.TestCase):
    def test_second_copy_asks_first_to_show(self):
        with tempfile.TemporaryDirectory() as d:
            first=SingleInstance(os.path.join(d,"state"))
            self.assertTrue(first.acquire())
            self.assertFalse(first.consume_show())
            second=SingleInstance(os.path.join(d,"state"))
            self.assertFalse(second.acquire())
            second.request_show()
            self.assertTrue(first.consume_show())
            self.assertFalse(first.consume_show())
            first.release()
            third=SingleInstance(os.path.join(d,"state"))
            self.assertTrue(third.acquire());third.release()
    def test_stale_show_request_is_cleared_on_start(self):
        with tempfile.TemporaryDirectory() as d:
            s=SingleInstance(d);s.request_show()
            self.assertTrue(s.acquire());self.assertFalse(s.consume_show());s.release()

class BrandingTests(unittest.TestCase):
    def test_scrcpy_uses_droiddesk_icon(self):
        self.assertTrue((BRANDING/"scrcpy.png").is_file())
        self.assertTrue((BRANDING/"disconnected.png").is_file())
        self.assertEqual(clean_engine_env("adb")["SCRCPY_ICON_DIR"],str(BRANDING))
        from ultra_engine import ENGINE_SERVER
        self.assertTrue(ENGINE_SERVER.is_file(),"thiếu máy chủ mang tên DroidDesk")
        self.assertEqual(clean_engine_env("adb")["SCRCPY_SERVER_PATH"],str(ENGINE_SERVER))

if __name__=="__main__":unittest.main()
