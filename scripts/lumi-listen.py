import argparse
import resource
import sys

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from stt.manager import ListeningManager
from stt.providers.base import STTError
from speech.providers.base import SpeechError


def main():

    parser = argparse.ArgumentParser(
        description="LUMI Listening Manager"
    )

    parser.add_argument(
        "--seconds",
        type=int,
        default=12,
    )

    args = parser.parse_args()

    manager = ListeningManager()

    def notify(state):

        if state == "loading":

            print(
                "Carregando Vosk...",
                flush=True,
            )

        elif state == "listening":

            input(
                "Pressione ENTER para falar..."
            )

            print("OUVINDO...", flush=True)

        elif state == "recognized":

            print("Reconhecimento concluido.")

    try:

        result = manager.listen(
            seconds=args.seconds,
            notify=notify,
        )

        recognition = result.recognition

        print("\n===== RESULTADO =====")

        print("Request ID:", result.request_id)
        print("Texto:", recognition.text or "[VAZIO]")

        print(
            "Confianca:",
            f"{recognition.confidence:.2%}",
        )

        print(
            "Audio:",
            round(recognition.audio_seconds, 3),
            "s",
        )

        print(
            "Reconhecimento com streaming:",
            round(recognition.decode_seconds, 3),
            "s",
        )

        print(
            "Tempo total:",
            round(result.elapsed, 3),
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

        return 0 if recognition.text else 2

    except KeyboardInterrupt:

        manager.cancel()

        print("\nEscuta cancelada")

        return 130

    except (STTError, SpeechError, OSError, ValueError) as exc:

        print("ERRO:", exc, file=sys.stderr)

        return 1


if __name__ == "__main__":
    sys.exit(main())
