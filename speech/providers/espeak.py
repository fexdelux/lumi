import shutil
from pathlib import Path

from .base import SpeechEngine


class EspeakEngine(SpeechEngine):

    name = "espeak"

    def __init__(
        self,
        voice="pt-br+f3",
        speed=160,
        pitch=63,
        amplitude=100,
        timeout=15
    ):
        self.voice = voice
        self.speed = speed
        self.pitch = pitch
        self.amplitude = amplitude
        self.timeout = timeout

    def available(self):
        return shutil.which("espeak-ng") is not None

    def command(self, output: Path):
        return [
            "espeak-ng",
            "-v", self.voice,
            "-s", str(self.speed),
            "-p", str(self.pitch),
            "-a", str(self.amplitude),
            "-w", str(output),
            "--stdin"
        ]
