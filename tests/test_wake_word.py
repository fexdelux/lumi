import json
import unittest

from contextlib import nullcontext
from itertools import repeat
from threading import Event
from unittest.mock import Mock

from stt.providers.base import STTCancelled, STTError
from stt.wake_word import WakeWordDetector


SILENCE = bytes(640)
VOICE = (4000).to_bytes(2, "little", signed=True) * 320
SEGMENT = [VOICE] * 4 + [SILENCE] * 15


def transcript(text):
    return json.dumps({"text": text})


class WakeWordTests(unittest.TestCase):
    def setUp(self):
        self.decoder = Mock()
        self.decoder.AcceptWaveform.return_value = False
        self.decoder.FinalResult.return_value = transcript("lume")
        self.provider = Mock()
        self.provider.recognizer.return_value = nullcontext(self.decoder)
        self.detector = WakeWordDetector(self.provider, "/model")
        self.cancel = Event()

    def detect(self, frames):
        return list(self.detector.detect(frames, self.cancel.is_set))

    def test_silence_never_feeds_the_decoder(self):
        self.assertEqual(self.detect(repeat(SILENCE, 100)), [])
        self.decoder.AcceptWaveform.assert_not_called()
        self.decoder.FinalResult.assert_not_called()

    def test_preroll_and_exact_match(self):
        self.assertEqual(self.detect([SILENCE] * 30 + SEGMENT), ["lume"])
        self.provider.recognizer.assert_called_once_with(
            self.provider.load.return_value, 16000, grammar=["lume", "[unk]"]
        )
        transmitted = [call.args[0] for call in self.decoder.AcceptWaveform.call_args_list]
        self.assertEqual(transmitted, [SILENCE] * 22 + SEGMENT)

    def test_rejects_unknown_words_and_rearms_between_segments(self):
        self.decoder.FinalResult.side_effect = [
            transcript("[unk] lume"), transcript("lume"), transcript("lume [unk]"),
            transcript("lume")
        ]
        self.assertEqual(self.detect(SEGMENT * 4), ["lume", "lume"])
        self.assertEqual(self.decoder.Reset.call_count, 4)

    def test_combines_vosk_endpoints_before_matching(self):
        self.decoder.AcceptWaveform.side_effect = [True] + [False] * (len(SEGMENT) - 1)
        self.decoder.Result.return_value = transcript("lume")
        self.decoder.FinalResult.return_value = transcript("[unk]")
        self.assertEqual(self.detect(SEGMENT), [])

    def test_drops_overlong_speech_and_recovers_at_silence(self):
        self.assertEqual(self.detect([VOICE] * 400 + [SILENCE] * 15 + SEGMENT), ["lume"])
        self.decoder.FinalResult.assert_called_once()
        self.assertEqual(self.decoder.AcceptWaveform.call_count, 150 + len(SEGMENT))

    def test_flushes_final_speech_at_stream_end(self):
        self.assertEqual(self.detect([VOICE] * 4), ["lume"])

    def test_cancellation_discards_unfinished_audio(self):
        def frames():
            yield from [VOICE] * 4
            self.cancel.set()
            yield SILENCE

        with self.assertRaises(STTCancelled):
            self.detect(frames())
        self.decoder.FinalResult.assert_not_called()

    def test_provider_rejects_alias_outside_vocabulary(self):
        self.provider.recognizer.side_effect = STTError("Palavra fora do vocabulario Vosk")
        with self.assertRaisesRegex(STTError, "fora do vocabulario"):
            self.detect([])

    def test_invalid_alias(self):
        for alias in ("", "  ", "[unk]", None):
            with self.subTest(alias=alias), self.assertRaises(STTError):
                WakeWordDetector(self.provider, "/model", alias)
