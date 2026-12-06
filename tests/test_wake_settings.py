import tempfile
import unittest

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from stt.config import STTConfig
from ui.stt_controller import DIAGNOSTIC, ENABLED, WAKE_ALIAS, WAKE_ENABLED, STTController


class WakeSettingsTests(unittest.TestCase):
    def test_touchscreen_persists_switch_and_alias_before_live_reload(self):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "stt.json"
        config = STTConfig(path)
        reloaded = []

        def reload():
            saved = STTConfig(path).load()
            reloaded.append((saved["enabled"], saved["wake_enabled"], saved["wake_alias"]))
            return True

        controller = STTController(SimpleNamespace(), config, apply_wake=reload)
        for x, y, _, _ in (WAKE_ENABLED, WAKE_ALIAS, ENABLED):
            self.assertTrue(controller.handle_touch(x + 80, y + 5))

        self.assertEqual(reloaded, [
            (True, True, "lume"), (True, True, "luna"), (False, True, "luna"),
        ])
        x, y, _, _ = DIAGNOSTIC
        self.assertTrue(controller.handle_touch(x + 80, y + 5))
        self.assertEqual(len(reloaded), 3)
        self.assertTrue(config.load()["diagnostic_log"])

    def test_failed_save_does_not_reload(self):
        config = Mock()
        config.load.return_value = {"wake_enabled": False}
        config.save.side_effect = OSError("falha de teste")
        reload = Mock()
        controller = STTController(SimpleNamespace(), config, apply_wake=reload)

        x, y, _, _ = WAKE_ENABLED
        self.assertTrue(controller.handle_touch(x + 80, y + 5))
        self.assertEqual(controller.message, "Falha na configuracao")
        reload.assert_not_called()
