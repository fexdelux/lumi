import tempfile
import unittest
import wave

from pathlib import Path
from threading import Event, Thread
from unittest.mock import patch

from speech.config import SpeechConfig
from speech.cache import SpeechCache
from speech.cache_admin import CacheAdmin
from speech.resources import ResourceBusy, foreground_requested, resource_lock
from speech.process import SpeechCancelled
from speech.providers.base import SpeechError

from ui.processing import ProcessingStatus


class SpeechTests(unittest.TestCase):

    def test_config_save_load(self):

        with tempfile.TemporaryDirectory() as directory:

            config = SpeechConfig(
                Path(directory) / "speech.json"
            )

            data = SpeechConfig().load()

            config.save(data)

            self.assertEqual(config.load(), data)

    def test_invalid_engine(self):

        data = SpeechConfig().load()
        data["engine"] = "invalid"

        with self.assertRaises(SpeechError):
            SpeechConfig.validate(data)

    def test_invalid_model_path(self):

        data = SpeechConfig().load()
        data["piper"]["model"] = "../invalid"

        with self.assertRaises(SpeechError):
            SpeechConfig.validate(data)

    def test_cache_key(self):

        first = SpeechCache.key("Ola", "piper", {"speed": 1})
        second = SpeechCache.key("Ola", "piper", {"speed": 2})

        self.assertNotEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_cache_roundtrip(self):

        with tempfile.TemporaryDirectory() as directory:

            root = Path(directory)
            cache = SpeechCache(root / "cache")

            audio = root / "source.wav"

            with wave.open(str(audio), "wb") as wav:

                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(22050)
                wav.writeframes(b"\x00\x00" * 2205)

            key = cache.key("Ola", "piper", {})

            self.assertIsNone(cache.get(key))

            cache.put(key, audio)

            self.assertTrue(cache.get(key).is_file())

    def test_cache_disabled(self):

        with tempfile.TemporaryDirectory() as directory:

            cache = SpeechCache(
                directory, enabled=False
            )

            key = cache.key("Ola", "piper", {})

            self.assertIsNone(cache.get(key))

    def test_cache_admin(self):

        with tempfile.TemporaryDirectory() as directory:

            admin = CacheAdmin(directory)
            admin.directory.mkdir(parents=True)

            audio = admin.directory / ("a" * 64 + ".wav")
            audio.write_bytes(b"test")

            self.assertEqual(admin.snapshot()["files"], 1)
            self.assertEqual(admin.clear(), 1)
            self.assertEqual(admin.snapshot()["files"], 0)

    def test_resource_exclusive(self):

        with tempfile.TemporaryDirectory() as directory:

            with patch(
                "speech.resources.RUNTIME",
                Path(directory)
            ):

                with resource_lock("inference"):

                    with self.assertRaises(SpeechError):

                        with resource_lock(
                            "inference", timeout=0.2
                        ):
                            pass

                with resource_lock("inference"):
                    pass

    def test_foreground_waiter_is_visible_to_background(self):
        with tempfile.TemporaryDirectory() as directory, patch(
            "speech.resources.RUNTIME", Path(directory)
        ):
            entered = Event()

            def foreground():
                with resource_lock("audio", timeout=2):
                    entered.set()

            with resource_lock("audio", background=True):
                worker = Thread(target=foreground)
                worker.start()
                for _ in range(100):
                    if foreground_requested("audio"):
                        break
                    entered.wait(0.01)
                self.assertTrue(foreground_requested("audio"))
                self.assertFalse(entered.is_set())
                with self.assertRaises(ResourceBusy):
                    with resource_lock("audio", background=True):
                        pass

            worker.join(2)
            self.assertTrue(entered.is_set())
            self.assertFalse(foreground_requested("audio"))

    def test_resource_cancel(self):

        cancel = Event()
        cancel.set()

        with tempfile.TemporaryDirectory() as directory:

            with patch(
                "speech.resources.RUNTIME",
                Path(directory)
            ):

                with self.assertRaises(SpeechCancelled):

                    with resource_lock("audio", cancel):
                        pass

    def test_processing_timer(self):

        status = ProcessingStatus()

        with patch(
            "ui.processing.monotonic",
            return_value=100
        ):

            status.start("intent")

        with patch(
            "ui.processing.monotonic",
            return_value=3823
        ):

            status.update("tts")

            self.assertEqual(
                status.formatted, "01:02:03"
            )

        status.reset()

        self.assertEqual(status.formatted, "00:00:00")


if __name__ == "__main__":
    unittest.main()
