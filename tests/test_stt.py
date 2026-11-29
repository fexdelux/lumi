import copy
import unittest

from pathlib import Path
from threading import Event
from unittest.mock import Mock

from stt.config import STTConfig
from stt.engine import create_engine
from stt.capture import AudioCapture
from stt.providers.vosk import VoskEngine
from stt.providers.base import STTError, STTCancelled


class STTTests(unittest.TestCase):

    def setUp(self):

        root = Path(__file__).resolve().parents[1]

        self.config = STTConfig(
            root / "config/stt.example.json"
        ).load()

    def test_default_config(self):

        STTConfig.validate(self.config)

    def test_invalid_model(self):

        data = copy.deepcopy(self.config)
        data["model"] = "../../invalid"

        with self.assertRaises(ValueError):
            STTConfig.validate(data)

    def test_invalid_duration(self):

        data = copy.deepcopy(self.config)
        data["capture_seconds"] = 100

        with self.assertRaises(ValueError):
            STTConfig.validate(data)

    def test_disabled_engine(self):

        data = copy.deepcopy(self.config)
        data["enabled"] = False

        with self.assertRaises(STTError):
            create_engine(data)

    def test_engine_factory(self):

        engine = create_engine(self.config)

        self.assertIsInstance(engine, VoskEngine)

    def test_microphone_resolution(self):

        selector = Mock()

        selector.resolve.return_value = {
            "pcm": "plughw:CARD=TEST,DEV=0"
        }

        capture = AudioCapture(selector)

        self.assertEqual(
            capture.resolve(),
            "plughw:CARD=TEST,DEV=0"
        )

        selector.resolve.assert_called_once_with("input")

    def test_missing_microphone(self):

        selector = Mock()
        selector.resolve.return_value = None

        with self.assertRaises(STTError):
            AudioCapture(selector).resolve()

    def test_capture_cancelled(self):

        cancel = Event()
        cancel.set()

        with self.assertRaises(STTCancelled):
            AudioCapture().capture(cancel=cancel)

    def test_recognition_cancelled(self):

        cancel = Event()
        cancel.set()

        engine = VoskEngine("/invalid")

        with self.assertRaises(STTCancelled):
            engine.recognize(b"\x00\x00", cancel)

    def test_invalid_pcm(self):

        engine = VoskEngine("/invalid")

        for pcm in (b"", b"\x00", None):

            with self.assertRaises(STTError):
                engine.recognize(pcm)

    def test_unloaded_model(self):

        engine = VoskEngine("/invalid")

        with self.assertRaises(STTError):
            engine.recognize(b"\x00\x00")


if __name__ == "__main__":

    unittest.main()
