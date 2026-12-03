import argparse
import resource
import sys
import time

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from stt.config import STTConfig
from stt.engine import create_engine
from stt.capture import AudioCapture
from stt.providers.base import STTError
from speech.providers.base import SpeechError
from speech.resources import resource_lock


def main():

    parser = argparse.ArgumentParser(
        description="LUMI Speech-to-Text"
    )

    parser.add_argument("--seconds", type=int)

    args = parser.parse_args()

    engine = None

    try:

        config = STTConfig().load()

        seconds = (
            config["capture_seconds"]
            if args.seconds is None
            else args.seconds
        )

        if not 1 <= seconds <= 30:
            raise ValueError("Duracao invalida")

        engine = create_engine(config)

        capture = AudioCapture()

        print("Motor:", engine.name)
        print("Microfone:", capture.resolve())

        with resource_lock("inference", timeout=30):

            try:

                print("Carregando modelo...", flush=True)

                start = time.monotonic()

                engine.load()

                print(
                    "Modelo carregado:",
                    round(time.monotonic() - start, 3),
                    "s",
                )

                with resource_lock("audio", timeout=10):

                    input("Pressione ENTER para falar...")

                    print("OUVINDO...", flush=True)

                    pcm = capture.capture(seconds)

                print("PROCESSANDO...", flush=True)

                result = engine.recognize(pcm)

                print("\n===== RESULTADO =====")

                print(
                    "Texto:",
                    result.text or "[VAZIO]",
                )

                print(
                    "Confianca:",
                    f"{result.confidence:.2%}",
                )

                print(
                    "Audio:",
                    round(result.audio_seconds, 3),
                    "s",
                )

                print(
                    "Reconhecimento:",
                    round(result.decode_seconds, 3),
                    "s",
                )

                print(
                    "Pico RSS:",
                    round(
                        resource.getrusage(
                            resource.RUSAGE_SELF
                        ).ru_maxrss / 1024,
                        2,
                    ),
                    "MiB",
                )

                return 0 if result.text else 2

            finally:
                engine.close()

    except KeyboardInterrupt:

        print("\nOperacao cancelada")
        return 130

    except (STTError, SpeechError, ValueError, OSError) as exc:

        print("ERRO:", exc, file=sys.stderr)

        return 1


if __name__ == "__main__":

    sys.exit(main())
