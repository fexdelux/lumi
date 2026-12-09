import unittest
import wave

from contextlib import contextmanager
from threading import Event
from unittest.mock import patch

from speech.cue import play_activation_beep


class ActivationCueTests(unittest.TestCase):
    def test_tone_uses_bounded_audio_lock_and_is_removed_after_playback(self):
        cancel = Event()
        locked = Event()
        paths = []

        @contextmanager
        def resource_lock(name, *, cancel, timeout):
            self.assertEqual(name, "audio")
            self.assertEqual(timeout, 2)
            locked.set()
            try:
                yield
            finally:
                locked.clear()

        def play(path, *, timeout, cancel, reconnect):
            self.assertTrue(locked.is_set())
            self.assertEqual(timeout, 3)
            paths.append(path)
            with wave.open(str(path), "rb") as audio:
                self.assertEqual(audio.getnchannels(), 1)
                self.assertEqual(audio.getsampwidth(), 2)
                self.assertEqual(audio.getframerate(), 16000)
                self.assertEqual(audio.getnframes(), 1920)
                pcm = audio.readframes(1920)
                self.assertEqual(pcm[:2], bytes(2))
                self.assertEqual(pcm[-2:], bytes(2))
                self.assertNotEqual(pcm, bytes(len(pcm)))

        with patch("speech.cue.resource_lock", side_effect=resource_lock) as lock:
            with patch("speech.cue.AudioPlayback") as playback:
                playback.return_value.play.side_effect = play
                play_activation_beep(cancel)

        lock.assert_called_once_with("audio", cancel=cancel, timeout=2)
        playback.return_value.play.assert_called_once_with(paths[0], timeout=3, cancel=cancel, reconnect=False)
        self.assertFalse(paths[0].exists())
        self.assertFalse(locked.is_set())
