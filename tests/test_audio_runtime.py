import unittest
import tempfile
import subprocess
import struct
import wave

from pathlib import Path
from threading import Event
from unittest.mock import patch

from ui.providers.audio_devices import AudioDevices
from ui.providers.audio_mixer import AudioMixer
from ui.providers.audio_test import AudioTestProvider
from ui.providers.audio_monitor import AudioMonitor

from ui.audio_test_controller import (
    AudioTestController,
    CancellableAudioTest,
    TestCancelled
)


class AudioDevicesTests(unittest.TestCase):

    def setUp(self):

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)

        (self.root / "card0").mkdir()
        (self.root / "card2").mkdir()

        (self.root / "card0/id").write_text(
            "Headphones\n"
        )

        (self.root / "card2/id").write_text(
            "USBMic\n"
        )

        (self.root / "pcm").write_text(
            "00-00: Headphones : playback 8\n"
            "02-00: USB Audio : capture 1\n"
        )

        self.devices = AudioDevices(self.root)

    def test_discover_input(self):

        inputs = self.devices.inputs()

        self.assertEqual(len(inputs), 1)
        self.assertEqual(inputs[0]["id"], "USBMic")
        self.assertEqual(inputs[0]["device"], 0)

    def test_discover_output(self):

        outputs = self.devices.outputs()

        self.assertEqual(len(outputs), 1)
        self.assertEqual(outputs[0]["id"], "Headphones")

    def test_missing_pcm(self):

        (self.root / "pcm").unlink()

        self.assertEqual(self.devices.inputs(), [])
        self.assertEqual(self.devices.outputs(), [])

    def test_missing_card_id(self):

        (self.root / "card2/id").unlink()

        self.assertEqual(self.devices.inputs(), [])


class AudioMixerRuntimeTests(unittest.TestCase):

    def test_command_failure(self):

        mixer = AudioMixer()

        with patch.object(
            mixer,
            "command",
            side_effect=OSError("ALSA unavailable")
        ):

            self.assertEqual(
                mixer.discover("USBMic"), []
            )

    def test_command_timeout(self):

        mixer = AudioMixer()

        with patch.object(
            mixer,
            "command",
            side_effect=subprocess.TimeoutExpired(
                "amixer", 2
            )
        ):

            self.assertEqual(
                mixer.discover("USBMic"), []
            )

    def test_ambiguous_controls(self):

        mixer = AudioMixer()

        controls = mixer.parse(
            "Simple mixer control 'UnknownA',0\n"
            "  Capabilities: pvolume\n"
            "Simple mixer control 'UnknownB',0\n"
            "  Capabilities: pvolume\n"
        )

        self.assertIsNone(
            mixer.find(controls, "pvolume")
        )


class AudioDiagnosticTests(unittest.TestCase):

    def setUp(self):

        directory = tempfile.TemporaryDirectory()

        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)
        self.audio = AudioTestProvider()

    def create_wav(self, samples):

        path = self.root / "test.wav"

        with wave.open(str(path), "wb") as audio:

            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(16000)

            audio.writeframes(
                b"".join(
                    struct.pack("<h", value)
                    for value in samples
                )
            )

        return path

    def test_tone_generation(self):

        path = self.root / "tone.wav"

        self.audio.generate_tone(path)

        with wave.open(str(path), "rb") as audio:

            self.assertEqual(audio.getframerate(), 16000)
            self.assertEqual(audio.getnchannels(), 1)
            self.assertEqual(audio.getsampwidth(), 2)
            self.assertGreater(audio.getnframes(), 0)

    def test_silence(self):

        result = self.audio.analyze(
            self.create_wav([0] * 16000)
        )

        self.assertIsNone(result["peak_dbfs"])
        self.assertIsNone(result["rms_dbfs"])
        self.assertEqual(result["clipped_samples"], 0)
        self.assertEqual(result["duration"], 1.0)

    def test_clipping(self):

        result = self.audio.analyze(
            self.create_wav(
                [32767, -32768, 0, 100]
            )
        )

        self.assertEqual(result["clipped_samples"], 2)
        self.assertEqual(result["peak_dbfs"], 0.0)

    def test_empty_recording(self):

        with self.assertRaises(ValueError):

            self.audio.analyze(
                self.create_wav([])
            )

    def test_missing_device(self):

        with patch.object(
            self.audio.selector,
            "resolve",
            return_value=None
        ):

            with self.assertRaises(OSError):
                self.audio.device("input")


class AudioMonitorTests(unittest.TestCase):

    def test_add_event(self):

        self.assertIsNotNone(
            AudioMonitor.EVENT_PATTERN.match(
                "UDEV [123.456] add /sound/card2 (sound)"
            )
        )

    def test_remove_event(self):

        self.assertIsNotNone(
            AudioMonitor.EVENT_PATTERN.match(
                "UDEV [123.456] remove /sound/card2 (sound)"
            )
        )

    def test_change_event(self):

        self.assertIsNotNone(
            AudioMonitor.EVENT_PATTERN.match(
                "UDEV [123.456] change /sound/card2 (sound)"
            )
        )

    def test_ignore_other_subsystem(self):

        self.assertIsNone(
            AudioMonitor.EVENT_PATTERN.match(
                "UDEV [123.456] add /usb/device (usb)"
            )
        )


class AudioTestControllerTests(unittest.TestCase):

    def test_initial_state(self):

        controller = AudioTestController()

        self.assertFalse(controller.busy)
        self.assertEqual(
            controller.snapshot()["state"], "idle"
        )

    def test_invalid_direction(self):

        controller = AudioTestController()

        with self.assertRaises(ValueError):
            controller.start("invalid")

    def test_cancel_before_execution(self):

        cancelled = Event()
        cancelled.set()

        provider = CancellableAudioTest(cancelled)

        with self.assertRaises(TestCancelled):
            provider.command("/usr/bin/aplay")

    def test_provider_failure(self):

        controller = AudioTestController()

        with patch.object(
            CancellableAudioTest,
            "test_output",
            side_effect=OSError("Device unavailable")
        ):

            controller.start("output")
            controller.thread.join(timeout=3)

            self.assertFalse(controller.busy)

            self.assertEqual(
                controller.snapshot()["state"],
                "error"
            )


if __name__ == "__main__":
    unittest.main()
