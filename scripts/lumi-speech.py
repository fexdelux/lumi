import argparse
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from speech.engine import synthesize
from speech.playback import AudioPlayback
from speech.providers.base import SpeechError
from speech.providers.espeak import EspeakEngine
from speech.providers.piper import PiperEngine
from speech.resources import resource_lock


def main():

    parser = argparse.ArgumentParser(
        description="LUMI Speech Engine"
    )

    parser.add_argument("text", nargs="*")
    parser.add_argument("--check-output", action="store_true",
                        help="Verifica a saida principal sem reproduzir nem conectar")

    parser.add_argument(
        "--engine",
        choices=["piper", "espeak"],
        default="piper"
    )

    args = parser.parse_args()

    playback = AudioPlayback()
    if args.check_output:
        try:
            print("Saida disponivel:", playback.diagnose())
        except SpeechError as exc:
            print("ERRO:", exc, file=sys.stderr)
            return 1
        return 0

    if not args.text:
        parser.error("informe o texto para sintetizar")

    engines = {
        "piper": PiperEngine,
        "espeak": EspeakEngine
    }

    engine = engines[args.engine]()

    text = " ".join(args.text)

    try:

        print("Motor:", engine.name)
        print("Saida:", playback.resolve())

        with tempfile.TemporaryDirectory(
            prefix="lumi-speech-"
        ) as directory:

            output = Path(directory) / "speech.wav"

            start = time.monotonic()

            result = synthesize(
                engine, text, output
            )

            elapsed = time.monotonic() - start

            print("Sintese:", round(elapsed, 3), "s")
            print("Audio:", result)

            with resource_lock("audio", timeout=10):
                playback.play(output)

            print("Reproducao concluida.")

        return 0

    except SpeechError as exc:

        print("ERRO:", exc, file=sys.stderr)

        return 1


if __name__ == "__main__":
    sys.exit(main())
