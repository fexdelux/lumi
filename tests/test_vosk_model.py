import json
import sys
import unittest

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Event
from types import SimpleNamespace
from unittest.mock import Mock, patch

from stt.config import STTConfig
from stt.engine import create_engine
from stt.providers.base import STTCancelled, STTError
from stt.providers.vosk import VoskEngine
from stt.providers.vosk_model import VoskModelProvider


class VoskModelTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.path = Path(directory)
        self.vosk = SimpleNamespace(
            Model=Mock(side_effect=lambda path: Mock()),
            KaldiRecognizer=Mock(side_effect=self.decoder),
            SetLogLevel=Mock(),
        )
        self.enterContext(patch.dict(sys.modules, {"vosk": self.vosk}))
        self.provider = VoskModelProvider()

    @staticmethod
    def decoder(*args):
        return Mock(
            AcceptWaveform=Mock(return_value=False),
            FinalResult=Mock(return_value='{"text": "teste"}'),
        )

    def test_concurrent_loading_reuses_one_model(self):
        workers = 4
        barrier = Barrier(workers)

        def load():
            barrier.wait(timeout=5)
            return self.provider.load(self.path)

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [executor.submit(load) for _ in range(workers)]
            models = [future.result(timeout=5) for future in futures]

        self.assertTrue(all(model is models[0] for model in models))
        self.vosk.Model.assert_called_once_with(str(self.path))

    def test_factory_shares_model_and_creates_independent_decoders(self):
        with patch("stt.engine.ROOT", self.path):
            config = STTConfig("config/stt.example.json").load()
            (self.path / "models/stt" / config["model"]).mkdir(parents=True)
            first = create_engine(config, model_provider=self.provider)
            second = create_engine(config, model_provider=self.provider)

        first.load()
        second.load()
        first.close()
        self.assertEqual(second.recognize(b"\0\0").text, "teste")
        first.load()
        self.assertEqual(first.recognize(b"\0\0").text, "teste")
        self.assertEqual(self.vosk.Model.call_count, 1)
        self.assertEqual(self.vosk.KaldiRecognizer.call_count, 2)
        first_call, second_call = self.vosk.KaldiRecognizer.call_args_list
        self.assertIs(first_call.args[0], second_call.args[0])

    def test_default_engine_reloads_after_close(self):
        engine = VoskEngine(self.path)
        engine.load()
        engine.load()
        engine.close()
        engine.load()
        self.assertEqual(self.vosk.Model.call_count, 2)

    def test_failed_replacement_keeps_previous_model_and_can_retry(self):
        original = self.provider.load(self.path)
        replacement = self.path / "replacement"
        replacement.mkdir()

        with patch.object(self.vosk, "Model", side_effect=RuntimeError("bad model")):
            with self.assertRaisesRegex(STTError, "Falha ao carregar Vosk"):
                self.provider.load(replacement)
            self.assertIs(self.provider.load(self.path), original)

        self.assertIsNot(self.provider.load(replacement), original)

    def test_restricted_recognizer_validates_words_before_construction(self):
        model = self.provider.load(self.path)
        model.vosk_model_find_word.side_effect = {"lume": 7466, "[unk]": 99090}.get
        with self.provider.recognizer(model, 16000, grammar=["lume", "[unk]"]) as wake:
            with self.provider.recognizer(model, 16000) as stt:
                self.assertIsNot(wake, stt)

        restricted, unrestricted = self.vosk.KaldiRecognizer.call_args_list
        self.assertEqual(json.loads(restricted.args[2]), ["lume", "[unk]"])
        self.assertEqual(unrestricted.args, (model, 16000))

        model.vosk_model_find_word.return_value = -1
        model.vosk_model_find_word.side_effect = None
        with self.assertRaisesRegex(STTError, "fora do vocabulario"):
            with self.provider.recognizer(model, 16000, grammar=["lumi"]):
                self.fail("unknown words must be rejected")
        with self.assertRaisesRegex(STTError, "Gramatica Vosk invalida"):
            with self.provider.recognizer(model, 16000, grammar=[]):
                self.fail("empty grammar must be rejected")
        self.assertEqual(self.vosk.KaldiRecognizer.call_count, 2)

    def test_active_stream_survives_close_and_model_replacement(self):
        engine = VoskEngine(self.path, model_provider=self.provider)
        engine.load()
        original = self.provider.load(self.path)
        replacement = self.path / "replacement"
        replacement.mkdir()

        def blocks():
            engine.close()
            self.assertIsNot(self.provider.load(replacement), original)
            yield b"\0\0"

        self.assertEqual(engine.recognize_stream(blocks()).text, "teste")
        self.assertIs(self.vosk.KaldiRecognizer.call_args.args[0], original)
        with self.assertRaisesRegex(STTError, "nao carregado"):
            engine.recognize(b"\0\0")

    def test_stream_checks_cancellation_and_timeout(self):
        engine = VoskEngine(self.path, timeout=1)
        engine.load()
        cancel = Event()

        def blocks():
            cancel.set()
            yield b"\0\0"

        with self.assertRaises(STTCancelled):
            engine.recognize_stream(blocks(), cancel=cancel)
        with patch("stt.providers.vosk.time.monotonic", side_effect=[0, 2]):
            with self.assertRaisesRegex(STTError, "Tempo limite"):
                engine.recognize(b"\0\0")
