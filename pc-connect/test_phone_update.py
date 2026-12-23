import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import phone_update
import window_helper


class PhoneUpdateTests(unittest.TestCase):
    def bundle_dir(self, code=27, digest=None, body=b"apk"):
        d = Path(tempfile.mkdtemp())
        (d / "DroidDesk.apk").write_bytes(body)
        meta = {"file": "DroidDesk.apk", "versionCode": code, "versionName": "0.22.5",
                "sha256": digest or hashlib.sha256(body).hexdigest()}
        (d / "version.json").write_text(json.dumps(meta), "utf-8")
        return d

    def test_bundle_is_read_and_verified(self):
        b = phone_update.bundled(self.bundle_dir())
        self.assertEqual(b["versionCode"], 27)
        self.assertTrue(phone_update.verified(b))

    def test_tampered_apk_is_refused(self):
        b = phone_update.bundled(self.bundle_dir(digest="0" * 64))
        self.assertFalse(phone_update.verified(b))

    def test_only_upgrades_never_downgrades(self):
        b = {"versionCode": 27}
        self.assertTrue(phone_update.needs_update(None, b))
        self.assertTrue(phone_update.needs_update(26, b))
        self.assertFalse(phone_update.needs_update(27, b))
        self.assertFalse(phone_update.needs_update(30, b))

    def test_installed_version_from_dumpsys(self):
        self.assertEqual(phone_update.installed_version("    versionCode=26 minSdk=29 targetSdk=35"), 26)
        self.assertIsNone(phone_update.installed_version("Unable to find package"))

    def test_install_keeps_data(self):
        self.assertEqual(phone_update.install_command("adb", "S", {"path": "x.apk"}), ["adb", "-s", "S", "install", "-r", "x.apk"])

    def test_signature_change_tells_user_to_uninstall_once(self):
        ok, msg = phone_update.install_result("Failure [INSTALL_FAILED_UPDATE_INCOMPATIBLE: ...]")
        self.assertFalse(ok)
        self.assertIn("Gỡ DroidDesk", msg)
        self.assertEqual(phone_update.install_result("Performing Streamed Install\nSuccess\n")[0], True)


class HelperLogTests(unittest.TestCase):
    def test_log_lives_in_local_appdata(self):
        p = window_helper.log_path({"LOCALAPPDATA": "C:/X"})
        self.assertEqual(p.parts[-3:], ("DroidDesk", "logs", "wm-helper.log"))

    def test_log_rotates_when_large(self):
        d = Path(tempfile.mkdtemp())
        p = d / "logs" / "wm-helper.log"
        p.parent.mkdir()
        p.write_bytes(b"x" * (window_helper.LOG_LIMIT + 1))
        f = window_helper.open_log(p, "SER")
        f.close()
        self.assertTrue((d / "logs" / "wm-helper.log.1").exists())
        self.assertIn(b"WmHelper SER", p.read_bytes())


if __name__ == "__main__":
    unittest.main()
