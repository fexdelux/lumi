"""Run a bounded manual wake-word check without activating the assistant."""

import argparse

from contextlib import closing
from threading import Event

from speech.resources import resource_lock
from stt.config import STTConfig, WAKE_ALIASES
from stt.engine import ROOT
from stt.providers.vosk_model import VoskModelProvider
from stt.stream import AudioStream
from stt.wake_word import WakeWordDetector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, choices=range(1, 31), default=20,
                        metavar="1..30")
    args = parser.parse_args()

    config = STTConfig().load()
    path = ROOT / "models/stt" / config["model"]
    provider = VoskModelProvider()
    alias = config["wake_alias"]
    detector = WakeWordDetector(provider, path, alias=alias)
    stream = AudioStream()
    cancelled = Event()

    with resource_lock("inference", timeout=5):
        provider.load(path)
        with resource_lock("audio", timeout=5):
            with closing(stream.frames(args.seconds, cancelled.is_set)) as frames:
                print(f"Escutando por {args.seconds} s. Diga '{WAKE_ALIASES[alias]}'.", flush=True)
                detections = 0
                for alias in detector.detect(frames, cancelled.is_set):
                    detections += 1
                    print(f"Ativacao: {alias}", flush=True)
                print(f"Total de ativacoes: {detections}", flush=True)


if __name__ == "__main__":
    main()
