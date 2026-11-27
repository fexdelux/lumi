import unittest
import tempfile

from pathlib import Path

from ui.providers.audio_config import AudioConfig
from ui.providers.audio_selector import AudioSelector
from ui.providers.audio_mixer import AudioMixer


class FakeDevices:

    def __init__(self):

        self.capture = [{
            "id": "USBMic",
            "card": 2,
            "device": 0
        }]

    def inputs(self):
        return self.capture

    def outputs(self):
        return [{
            "id": "Headphones",
            "card": 0,
            "device": 0
        }]


class AudioConfigTests(unittest.TestCase):

    def setUp(self):

        self.directory = tempfile.TemporaryDirectory()

        self.addCleanup(self.directory.cleanup)

        self.path = (
            Path(self.directory.name) / "audio.json"
        )

        self.config = AudioConfig(self.path)

    def test_default(self):

        data = self.config.load()

        self.assertEqual(
            data["input"]["mode"], "auto"
        )

        self.assertEqual(
            data["output"]["card"], "Headphones"
        )

    def test_persistence(self):

        self.config.select("input", "USBMic", 0)

        restored = AudioConfig(self.path)

        self.assertEqual(
            restored.get("input")["card"],
            "USBMic"
        )

    def test_invalid_json(self):

        self.path.write_text("{invalid")

        with self.assertRaises(ValueError):
            self.config.load()

    def test_invalid_direction(self):

        with self.assertRaises(ValueError):
            self.config.select("invalid")

    def test_automatic_selection(self):

        selector = AudioSelector(
            devices=FakeDevices(),
            config=self.config
        )

        self.assertEqual(
            selector.resolve("input")["id"],
            "USBMic"
        )

    def test_ambiguous_selection(self):

        devices = FakeDevices()

        devices.capture.append({
            "id": "USBMic2",
            "card": 3,
            "device": 0
        })

        selector = AudioSelector(
            devices=devices,
            config=self.config
        )

        self.assertIsNone(
            selector.resolve("input")
        )

    def test_manual_hotplug(self):

        devices = FakeDevices()

        selector = AudioSelector(
            devices=devices,
            config=self.config
        )

        selector.select("input", "USBMic", 0)

        original = devices.capture.copy()

        devices.capture = []

        self.assertIsNone(
            selector.resolve("input")
        )

        self.assertEqual(
            self.config.get("input")["card"],
            "USBMic"
        )

        devices.capture = original

        self.assertEqual(
            selector.resolve("input")["id"],
            "USBMic"
        )


class AudioMixerTests(unittest.TestCase):

    def setUp(self):

        self.mixer = AudioMixer()

        self.controls = self.mixer.parse(
            "Simple mixer control 'Mic',0\n"
            "  Capabilities: cvolume cswitch\n"
            "  Mono: Capture 140 [95%] [-2.25dB] [on]\n"
            "Simple mixer control 'Auto Gain Control',0\n"
            "  Capabilities: pswitch\n"
            "  Mono: Playback [off]\n"
        )

    def test_capture_volume(self):

        control = self.mixer.find(
            self.controls, "cvolume"
        )

        self.assertEqual(control["name"], "Mic")

    def test_capture_state(self):

        control = self.mixer.find(
            self.controls, "cvolume"
        )

        state = self.mixer.state(
            control, "Capture"
        )

        self.assertEqual(state["percent"], 95)
        self.assertEqual(state["db"], -2.25)
        self.assertTrue(state["enabled"])

    def test_agc(self):

        control = self.mixer.find_agc(
            self.controls
        )

        self.assertEqual(
            control["name"], "Auto Gain Control"
        )

        self.assertFalse(
            self.mixer.state(control)["enabled"]
        )

    def test_agc_is_not_output_switch(self):

        self.assertIsNone(
            self.mixer.find(
                self.controls, "pswitch"
            )
        )

    def test_empty_mixer(self):

        self.assertEqual(
            self.mixer.parse(""), []
        )

        self.assertIsNone(
            self.mixer.find([], "pvolume")
        )


if __name__ == "__main__":
    unittest.main()
