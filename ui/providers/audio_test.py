import math
import struct
import subprocess
import tempfile
import wave
import os

from pathlib import Path
from .audio_selector import AudioSelector


class AudioTestProvider:

    RATE = 16000
    RECORD_SECONDS = 5

    def __init__(self):
        self.selector = AudioSelector()

    def device(self, direction):

        selected = self.selector.resolve(direction)

        if not selected:
            raise OSError(
                f"Dispositivo {direction} indisponivel"
            )

        return selected["pcm"]

    def generate_tone(self, path):

        rate = self.RATE
        amplitude = 32767 * 0.15

        with wave.open(str(path), "wb") as audio:

            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(rate)

            frames = bytearray()

            for frequency in (440, 660, 880):

                count = int(rate * 0.6)

                for i in range(count):

                    envelope = min(
                        1.0,
                        i / (rate * 0.02),
                        (count - 1 - i) / (rate * 0.02)
                    )

                    sample = int(
                        amplitude * envelope *
                        math.sin(
                            2 * math.pi *
                            frequency * i / rate
                        )
                    )

                    frames.extend(
                        struct.pack("<h", sample)
                    )

                frames.extend(
                    b"\x00\x00" * int(rate * 0.15)
                )

            audio.writeframes(frames)

    def command(self, executable, *args, timeout=15):

        return subprocess.run(
            [executable, *args],
            check=True,
            timeout=timeout,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env={
                **os.environ,
                "LANG": "C",
                "LC_ALL": "C"
            }
        )

    def play(self, path, device):

        self.command(
            "/usr/bin/aplay",
            "-q",
            "-D", device,
            str(path)
        )

    def record(self, path, device):

        self.command(
            "/usr/bin/arecord",
            "-q",
            "-D", device,
            "-t", "wav",
            "-f", "S16_LE",
            "-r", str(self.RATE),
            "-c", "1",
            "-d", str(self.RECORD_SECONDS),
            str(path)
        )

    @staticmethod
    def dbfs(value):

        if value <= 0:
            return None

        return round(
            20 * math.log10(value / 32768), 2
        )

    def analyze(self, path):

        with wave.open(str(path), "rb") as audio:

            if audio.getsampwidth() != 2:
                raise ValueError("Formato PCM invalido")

            frames = audio.readframes(
                audio.getnframes()
            )

            duration = (
                audio.getnframes()
                / audio.getframerate()
            )

        samples = [
            value[0]
            for value in struct.iter_unpack(
                "<h", frames
            )
        ]

        if not samples:
            raise ValueError("Gravacao vazia")

        peak = max(abs(value) for value in samples)

        rms = math.sqrt(
            sum(value * value for value in samples)
            / len(samples)
        )

        clipped = sum(
            abs(value) >= 32767
            for value in samples
        )

        return {
            "duration": round(duration, 2),
            "peak_dbfs": self.dbfs(peak),
            "rms_dbfs": self.dbfs(rms),
            "clipped_samples": clipped,
            "samples": len(samples)
        }

    def test_output(self):

        output = self.device("output")

        with tempfile.TemporaryDirectory(
            prefix="lumi-audio-"
        ) as directory:

            path = Path(directory) / "tone.wav"

            self.generate_tone(path)
            self.play(path, output)

        return {
            "success": True,
            "device": output
        }

    def test_microphone(self, notify=None):

        microphone = self.device("input")
        output = self.device("output")

        notify = notify or (lambda state: None)

        with tempfile.TemporaryDirectory(
            prefix="lumi-audio-"
        ) as directory:

            path = Path(directory) / "recording.wav"

            notify("recording")

            self.record(path, microphone)

            notify("analyzing")

            result = self.analyze(path)

            notify("playing")

            self.play(path, output)

        return {
            "success": True,
            "input": microphone,
            "output": output,
            **result
        }
