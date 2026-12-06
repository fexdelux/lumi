import json
import tempfile
import unittest

from pathlib import Path
from stt.config import STTConfig


class STTConfigTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.path = Path(self.temp.name) / "stt.json"
        self.config = STTConfig(self.path)

    def test_save_and_reload(self):

        data = self.config.load()
        data["capture_seconds"] = 12
        data["diagnostic_log"] = True

        self.config.save(data)

        self.assertEqual(self.config.load(), data)

        self.assertEqual(
            json.loads(self.path.read_text()),
            data,
        )

    def test_legacy_config_defaults_to_wake_disabled(self):
        original = self.config.load()
        original.pop("wake_enabled")
        original.pop("wake_alias")
        self.path.write_text(json.dumps(original))

        self.assertFalse(self.config.load()["wake_enabled"])
        self.assertEqual(self.config.load()["wake_alias"], "lume")
        self.assertNotIn("wake_enabled", json.loads(self.path.read_text()))

    def test_wake_preferences_persist_and_reject_invalid_values(self):
        data = dict(self.config.load(), wake_enabled=True, wake_alias="luna")
        self.config.save(data)
        self.assertEqual(STTConfig(self.path).load(), data)

        for change in ({"wake_enabled": "true"}, {"wake_alias": "unknown"}, {"wake_alias": []}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.config.save(dict(data, **change))
        self.assertEqual(self.config.load(), data)

    def test_permissions(self):

        self.config.save(self.config.load())

        self.assertEqual(
            self.path.stat().st_mode & 0o777,
            0o600,
        )

    def test_invalid_diagnostic(self):

        data = self.config.load()
        data["diagnostic_log"] = "true"

        with self.assertRaises(ValueError):
            self.config.save(data)

    def test_invalid_duration(self):

        data = self.config.load()
        data["capture_seconds"] = 31

        with self.assertRaises(ValueError):
            self.config.save(data)

    def test_preserve_previous_configuration(self):

        original = self.config.load()
        self.config.save(original)

        invalid = dict(original)
        invalid["capture_seconds"] = 100

        with self.assertRaises(ValueError):
            self.config.save(invalid)

        self.assertEqual(self.config.load(), original)


if __name__ == "__main__":
    unittest.main()
