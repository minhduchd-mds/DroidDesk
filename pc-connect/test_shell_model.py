import unittest
from shell_model import Facts, build, fit, phase


class ShellModelTests(unittest.TestCase):
    def test_phases_follow_the_connection(self):
        self.assertEqual(phase(Facts(tools=False)), "tools")
        self.assertEqual(phase(Facts()), "searching")
        self.assertEqual(phase(Facts(states={"A": "unauthorized"})), "unauthorized")
        self.assertEqual(phase(Facts(states={"A": "device", "B": "device"})), "choose")
        ready = dict(states={"A": "device"}, serial="A")
        self.assertEqual(phase(Facts(**ready)), "ready")
        self.assertEqual(phase(Facts(opening=True, **ready)), "preparing")
        self.assertEqual(phase(Facts(error="x", **ready)), "error")
        self.assertEqual(phase(Facts(opening=True, error="cũ", **ready)), "preparing")
        self.assertEqual(phase(Facts(restarting=True, opening=True, **ready)), "restarting")

    def test_unplug_beats_old_error_and_replug_clears_it(self):
        self.assertEqual(phase(Facts(lost=True, error="x", serial="A")), "lost")
        self.assertEqual(phase(Facts(lost=True, states={"A": "device"}, serial="A", opening=True)), "preparing")
        self.assertEqual(phase(Facts(lost=True, states={"A": "unauthorized"})), "lost")

    def test_first_screen_matches_the_design(self):
        s = build(Facts())
        self.assertEqual((s.badge, s.title, len(s.steps)), ("Chưa tìm thấy điện thoại", "Kết nối điện thoại lần đầu", 4))
        self.assertEqual(s.second, ("Dò lại ngay", "refresh")); self.assertEqual(s.progress, "wait")

    def test_steps_advance_one_at_a_time(self):
        last = -1
        for stage in range(0, 6):
            s = build(Facts(states={"A": "device"}, serial="A", opening=True, stage=stage, updating=True))
            marks = [m for m, _ in s.steps]
            self.assertEqual(len(marks), 5); self.assertEqual(marks.count("now"), 1); self.assertEqual(marks[0], "ok")
            self.assertGreaterEqual(s.progress, last); self.assertLess(s.progress, 1); last = s.progress
        self.assertEqual(marks, ["ok"] * 4 + ["now"])

    def test_every_dead_end_has_an_action(self):
        ready = dict(states={"A": "device"}, serial="A")
        for f in (Facts(tools=False), Facts(), Facts(lost=True), Facts(states={"A": "unauthorized"}), Facts(error="x", **ready), Facts(**ready), Facts(by_phone=True, **ready)):
            s = build(f); self.assertTrue(s.main or s.second or s.choose, s.phase)

    def test_fit_is_16_9_and_stays_on_screen(self):
        for w, h in ((1920, 1032), (1366, 728), (2560, 1400), (1280, 760)):
            cw, ch = fit(w, h); self.assertAlmostEqual(cw / ch, 16 / 9, delta=0.01); self.assertLessEqual(cw, w); self.assertLessEqual(ch + 40, h)


if __name__ == "__main__":
    unittest.main()
