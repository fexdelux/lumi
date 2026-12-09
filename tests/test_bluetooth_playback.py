import json
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from speech.playback import A2DP_SINK, AudioPlayback
from speech.process import SpeechCancelled
from speech.providers.base import SpeechError
from ui.providers.audio_config import AudioConfig
from ui.providers.audio_selector import AudioSelector


ADDRESS = "02:00:00:00:00:01"
PCM_PATH = "/org/bluealsa/hci0/dev_02_00_00_00_00_01/a2dpsrc/sink"
CONVENTIONAL_PCM = "plughw:CARD=Headphones,DEV=0"


class BluetoothPlaybackTests(unittest.TestCase):
    def setUp(self):
        workspace = self.enterContext(tempfile.TemporaryDirectory())
        root = Path(workspace)
        self.wav = root / "test.wav"
        self.wav.touch()
        self.config = AudioConfig(root / "audio.json")
        self.data = self.config.load()
        self.data["bluetooth"] = {"enabled": True, "pcm": "test_speaker",
                                  "address": ADDRESS, "reconnect_attempts": 2}
        self.config.save(self.data)
        self.selector = AudioSelector(config=self.config)
        self.playback = AudioPlayback(self.selector)
        self.enterContext(patch("speech.playback.shutil.which", return_value="/usr/bin/aplay"))
        self.resolve_card = self.enterContext(patch.object(
            self.selector, "resolve",
            return_value={"id": "Headphones", "device": 0, "pcm": CONVENTIONAL_PCM}
        ))
        self.commands = []
        self.connected = True
        self.trusted = True
        self.profile = PCM_PATH
        self.connect_succeeds = True
        self.enterContext(patch("speech.playback.run_process", side_effect=self.run_command))
        self.cancel = Event()
        self.enterContext(patch.object(self.cancel, "wait", return_value=False))

    def run_command(self, command, timeout, cancel, **kwargs):
        self.assertGreater(timeout, 0)
        self.commands.append(command)
        if cancel.is_set():
            raise SpeechCancelled("cancelled")
        if command == ["aplay", "-L"]:
            return "null\ntest_speaker\n    Test alias\n"
        if command[:2] == ["bluetoothctl", "info"]:
            return (f"Paired: yes\nTrusted: {'yes' if self.trusted else 'no'}\n"
                    f"Connected: {'yes' if self.connected else 'no'}\n")
        if command[:2] == ["bluetoothctl", "connect"]:
            if not self.connect_succeeds:
                raise SpeechError("connect failed")
            self.connected = True
        if command == ["bluealsa-cli", "list-pcms"]:
            return self.profile
        return ""

    def play(self):
        self.playback.play(self.wav, cancel=self.cancel)

    def test_named_pcm_and_independent_existing_microphone_preference(self):
        expected_input = self.data["input"]
        self.play()
        self.assertEqual(self.commands[-1], ["aplay", "-q", "-D", "test_speaker", str(self.wav)])
        self.resolve_card.assert_not_called()
        self.assertEqual(self.config.load()["input"], expected_input)

    def test_disconnected_speaker_reconnects_to_a2dp(self):
        self.connected = False
        self.play()
        self.assertIn(["bluetoothctl", "connect", ADDRESS, A2DP_SINK], self.commands)
        self.assertEqual(self.commands[-1][3], "test_speaker")

    def test_untrusted_target_never_connects(self):
        self.trusted = False
        with self.assertRaisesRegex(SpeechError, "pareada e confiavel"):
            self.play()
        self.assertEqual(self.commands, [["aplay", "-L"], ["bluetoothctl", "info", ADDRESS]])

    def test_failed_reconnect_is_bounded_and_can_use_explicit_fallback(self):
        self.connected = self.connect_succeeds = False
        with self.assertRaisesRegex(SpeechError, "desconectada"):
            self.play()
        self.assertEqual(sum(cmd[:2] == ["bluetoothctl", "connect"] for cmd in self.commands), 2)
        self.resolve_card.assert_not_called()

        self.data["bluetooth"]["fallback_to_alsa"] = True
        self.config.save(self.data)
        self.play()
        self.assertEqual(self.commands[-1][3], CONVENTIONAL_PCM)

    def test_other_speaker_endpoint_does_not_make_selected_speaker_ready(self):
        self.profile = PCM_PATH.replace("00_01/", "00_02/")
        with self.assertRaisesRegex(SpeechError, "A2DP indisponivel"):
            self.playback.diagnose()
        self.assertNotIn("connect", [command[1] for command in self.commands])

    def test_cancellation_prevents_fallback(self):
        self.data["bluetooth"]["fallback_to_alsa"] = True
        self.config.save(self.data)
        self.cancel.set()
        with self.assertRaises(SpeechCancelled):
            self.play()
        self.resolve_card.assert_not_called()

    def test_legacy_config_uses_conventional_output_without_probes(self):
        self.data["bluetooth"] = {"enabled": False}
        self.config.save(self.data)
        self.play()
        self.assertEqual(self.commands, [["aplay", "-q", "-D", CONVENTIONAL_PCM, str(self.wav)]])

    def test_invalid_config_is_reported_as_speech_error(self):
        self.data["bluetooth"]["address"] = "unconfigured"
        self.config.path.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(SpeechError, "Endereco Bluetooth invalido"):
            self.play()
