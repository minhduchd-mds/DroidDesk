import base64,json,struct,unittest
from app_catalog import parse_catalog,app_title,app_order,fetch_catalog
class CatalogTests(unittest.TestCase):
    def test_labels_and_invalid_icons(self):
        raw=json.dumps({"schema":1,"apps":[{"package":"com.demo.app","label":"Ứng dụng","icon":"not PNG"},{"package":"bad;cmd","label":"Bad"}]})
        self.assertEqual(parse_catalog(raw),{"com.demo.app":{"label":"Ứng dụng","icon":""}})
    def test_png_header(self):
        png=base64.b64encode(b"\x89PNG\r\n\x1a\n"+b"\x00\x00\x00\rIHDR"+struct.pack(">II",80,80)).decode()
        self.assertEqual(parse_catalog(json.dumps({"schema":1,"apps":[{"package":"com.demo.app","icon":png}]}))["com.demo.app"]["icon"],png)
    def test_search(self):
        self.assertEqual(app_order(["com.a.b","com.c.d"],{"com.c.d":{"label":"Camera"}},"camera"),["com.c.d"])
        self.assertEqual(app_title({},"com.a.b"),"com.a.b")
    def test_schema(self):
        with self.assertRaises(ValueError):parse_catalog('{"schema":2,"apps":[]}')
    def test_shell_failure(self):
        with self.assertRaises(RuntimeError):fetch_catalog(lambda *a,**k:"Error", "adb","ABC")
