import unittest

from ui.wake_status import WakeStatus


class WakeDisplayTests(unittest.TestCase):
    def setUp(self):
        self.wake = WakeStatus()

    def test_continuous_ready_renewal_pause_and_expiry(self):
        self.wake.update("lumi.wake.ready", "monitor", {}, 100)
        self.assertEqual(self.wake.remaining(101), 24)
        self.wake.update("lumi.wake.ready", "monitor", {}, 120)
        self.assertEqual(self.wake.remaining(126), 19)
        self.wake.update("lumi.wake.paused", "monitor", {}, 127)
        self.assertEqual(self.wake.remaining(127), 0)
        self.wake.update("lumi.wake.ready", "monitor", {}, 130)
        self.assertEqual(self.wake.remaining(155), 0)

    def test_one_shot_clears_only_on_its_own_terminal_event(self):
        self.wake.update("lumi.wake.state", "single", {"state": "listening"}, 100)
        self.wake.update("lumi.wake.state", "other", {"state": "timeout"}, 105)
        self.assertGreater(self.wake.remaining(105), 0)
        self.wake.update("lumi.wake.detected", "single", {"alias": "lume"}, 106)
        self.assertEqual(self.wake.remaining(106), 0)

    def test_disabling_continuous_mode_preserves_one_shot_indicator(self):
        self.wake.update("lumi.wake.ready", "monitor", {}, 100)
        self.wake.update("lumi.wake.state", "single", {"state": "listening"}, 101)
        self.wake.update("lumi.wake.mode", "disable", {"enabled": False}, 102)
        self.assertGreater(self.wake.remaining(102), 0)
        self.wake.update("lumi.wake.error", "single", {}, 103)
        self.assertEqual(self.wake.remaining(103), 0)

    def test_uncorrelated_ready_is_ignored(self):
        self.wake.update("lumi.wake.ready", None, {}, 100)
        self.assertEqual(self.wake.remaining(100), 0)

    def test_indicator_uses_configured_alias_from_ready_event(self):
        self.wake.update("lumi.wake.ready", "monitor", {"alias": "luna"}, 100)
        self.assertEqual(self.wake.label(101), "Luna")
        self.assertIsNone(self.wake.label(125))
