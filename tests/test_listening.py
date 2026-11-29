import struct
import unittest

from unittest.mock import Mock
from threading import Event

from stt.vad import VoiceActivityDetector
from stt.manager import ListeningManager

from stt.providers.base import (
    STTError,
    RecognitionResult,
)


SILENCE = bytes(640)

VOICE = struct.pack("<h", 4000) * 320


class VADTests(unittest.TestCase):

    def test_silence(self):

        vad = VoiceActivityDetector()

        for _ in range(100):
            self.assertEqual(vad.feed(SILENCE), [])

        self.assertFalse(vad.started)

    def test_start_detection(self):

        vad = VoiceActivityDetector()

        vad.feed(VOICE)
        vad.feed(VOICE)

        self.assertFalse(vad.started)

        vad.feed(VOICE)

        self.assertTrue(vad.started)

    def test_preroll(self):

        vad = VoiceActivityDetector()

        for _ in range(30):
            vad.feed(SILENCE)

        vad.feed(VOICE)
        vad.feed(VOICE)

        frames = vad.feed(VOICE)

        self.assertEqual(len(frames), 25)

        self.assertEqual(frames[-1], VOICE)

    def test_end_detection(self):

        vad = VoiceActivityDetector()

        for _ in range(3):
            vad.feed(VOICE)

        for _ in range(49):
            vad.feed(SILENCE)

        self.assertFalse(vad.finished)

        vad.feed(SILENCE)

        self.assertTrue(vad.finished)

    def test_internal_pause(self):

        vad = VoiceActivityDetector()

        for _ in range(3):
            vad.feed(VOICE)

        for _ in range(30):
            vad.feed(SILENCE)

        vad.feed(VOICE)

        self.assertFalse(vad.finished)
        self.assertEqual(vad.silent_count, 0)

    def test_invalid_frame(self):

        vad = VoiceActivityDetector()

        with self.assertRaises(ValueError):
            vad.feed(b"\x00")


class ListeningTests(unittest.TestCase):

    def test_concurrent_pipeline(self):

        stream = Mock()

        stream.frames.side_effect = (
            lambda *args: iter(
                [VOICE] * 10 + [SILENCE] * 160
            )
        )

        engine = Mock()

        def recognize(blocks, cancel=None):

            received = list(blocks)

            return RecognitionResult(
                text="teste lumi",
                engine="mock",
                confidence=1.0,
                audio_seconds=len(received) * 0.02,
                decode_seconds=0.1,
            )

        engine.recognize_stream.side_effect = recognize

        manager = ListeningManager(stream=stream)

        result = manager._recognize(
            engine,
            6,
            Event(),
            lambda state: None,
        )

        self.assertEqual(result.text, "teste lumi")

        self.assertAlmostEqual(
            result.audio_seconds,
            3.2,
        )

    def test_no_speech(self):

        stream = Mock()

        stream.frames.side_effect = (
            lambda *args: iter([SILENCE] * 100)
        )

        engine = Mock()

        def recognize(blocks, cancel=None):

            list(blocks)

            return RecognitionResult(
                "", "mock", 0.0, 0.0, 0.0
            )

        engine.recognize_stream.side_effect = recognize

        manager = ListeningManager(stream=stream)

        with self.assertRaises(STTError):

            manager._recognize(
                engine,
                6,
                Event(),
                lambda state: None,
            )

    def test_invalid_duration(self):

        with self.assertRaises(STTError):

            ListeningManager().listen(seconds=31)


if __name__ == "__main__":

    unittest.main()
