"""Exercise native Vosk with a repeatable synthetic pt-BR corpus on the Pi."""

import array
import io
import json
import statistics
import subprocess
import sys
import wave

from pathlib import Path

from speech.resources import resource_lock
from stt.providers.vosk_model import VoskModelProvider
from stt.vad import VoiceActivityDetector
from stt.wake_word import WakeWordDetector


RATE = VoiceActivityDetector.RATE
FRAME_BYTES = VoiceActivityDetector.FRAME_BYTES
ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/stt/vosk-model-small-pt-0.3"


def fixture(phrase, speed, amplitude):
    wav = subprocess.check_output([
        "espeak-ng", "-v", "pt-br", "-s", str(speed),
        "-a", str(amplitude), "--stdout", phrase,
    ])
    with wave.open(io.BytesIO(wav)) as audio:
        if (audio.getnchannels(), audio.getsampwidth()) != (1, 2):
            raise ValueError("Expected mono PCM16 from eSpeak NG")
        rate = audio.getframerate()
        samples = array.array("h", audio.readframes(audio.getnframes()))

    if sys.byteorder != "little":
        samples.byteswap()

    pcm = array.array(
        "h", (samples[i * rate // RATE] for i in range(len(samples) * RATE // rate))
    )
    if sys.byteorder != "little":
        pcm.byteswap()

    raw = bytes(FRAME_BYTES * 25) + pcm.tobytes() + bytes(FRAME_BYTES * 45)
    return [
        raw[i:i + FRAME_BYTES]
        for i in range(0, len(raw) - FRAME_BYTES + 1, FRAME_BYTES)
    ]


def run():
    detector = WakeWordDetector(VoskModelProvider(), MODEL)
    vad = VoiceActivityDetector()
    positives = [(speed, gain) for speed in (120, 145, 170) for gain in (70, 100, 130)]
    negatives = [
        "bom dia", "boa noite", "quem é você", "luna", "volume alto", "oi tudo bem",
    ]
    cases = [("Lumi", speed, gain, True) for speed, gain in positives]
    cases += [(phrase, speed, 100, False) for phrase in negatives for speed in (120, 145, 170)]
    latencies = []
    false_positives = []

    with resource_lock("inference", timeout=10):
        for phrase, speed, gain, expected in cases:
            frames = fixture(phrase, speed, gain)
            last_active = max(
                (index for index, frame in enumerate(frames, 1) if vad.active(frame)),
                default=0,
            )
            position = 0

            def audio():
                nonlocal position
                for position, frame in enumerate(frames, 1):
                    yield frame

            for _ in detector.detect(audio(), lambda: False):
                if expected:
                    latencies.append((position - last_active) * vad.FRAME_MS)
                else:
                    false_positives.append({"phrase": phrase, "speed": speed})
                break

    print(json.dumps({
        "corpus": "synthetic eSpeak NG pt-BR",
        "positive_cases": len(positives),
        "detected_positives": len(latencies),
        "negative_cases": len(negatives) * 3,
        "false_positives": false_positives,
        "audio_time_latency_ms": {
            "minimum": min(latencies, default=None),
            "median": statistics.median(latencies) if latencies else None,
            "maximum": max(latencies, default=None),
        },
    }, ensure_ascii=False))


if __name__ == "__main__":
    run()
