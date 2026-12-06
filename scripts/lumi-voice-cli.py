import argparse
import sys
import time

from pathlib import Path
from threading import Event


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message

from common.correlation import (
    new_request_id,
    request_context,
    matches_request,
    request_id,
)


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--wake", action="store_true",
        help="Aguardar a palavra Lumi antes de iniciar o reconhecimento",
    )
    args = parser.parse_args()

    bus = MessageBusClient()

    finished = Event()
    failed = Event()

    value = new_request_id()

    started = time.monotonic()

    def on_state(message):

        if matches_request(message, value):

            state = message.data.get("state")

            print("STT:", state, flush=True)

            if state == "listening":

                print("FALE AGORA!", flush=True)

            elif state == "cancelled":

                failed.set()
                finished.set()

    def on_wake_state(message):

        if not matches_request(message, value):
            return

        state = message.data.get("state")
        if state == "listening":
            print("DIGA LUMI!", flush=True)
        elif state in ("timeout", "cancelled"):
            print("Wake:", state, flush=True)
            failed.set()
            finished.set()

    def on_wake_detected(message):

        if matches_request(message, value):
            print("Lumi detectada. Aguarde FALE AGORA!", flush=True)

    def on_recognized(message):

        if matches_request(message, value):

            print(
                "VOCE:",
                message.data.get("text"),
                flush=True,
            )

            print(
                "STT metrics:",
                message.data,
                flush=True,
            )

    def on_error(message):

        if matches_request(message, value):

            print(
                "ERRO:",
                message.data.get("error"),
                flush=True,
            )

            failed.set()
            finished.set()

    def on_speak(message):

        received = request_id(message)

        if not matches_request(message, value):

            print(
                "[DIAGNOSTICO] speak sem correlacao:",
                received,
                flush=True,
            )

            return

        print(
            "LUMI:",
            message.data.get("utterance"),
            flush=True,
        )

        print(
            "Tempo ate resposta:",
            round(time.monotonic() - started, 3),
            "s",
            flush=True,
        )

        print("Aguardando conclusao do TTS...", flush=True)

    def on_tts_completed(message):

        if not matches_request(message, value):
            return

        print(
            "TTS:", message.data,
            flush=True,
        )

        if message.data.get("status") != "completed":
            failed.set()

        print(
            "Tempo total da interacao:",
            round(time.monotonic() - started, 3),
            "s",
            flush=True,
        )

        finished.set()

    def on_tts_error(message):

        if matches_request(message, value):

            print("TTS interrompido ou indisponivel")

            failed.set()
            finished.set()

    bus.on("lumi.tts.completed", on_tts_completed)
    bus.on("lumi.tts.error", on_tts_error)
    bus.on("lumi.tts.cancelled", on_tts_error)

    bus.on("lumi.stt.state", on_state)
    bus.on("lumi.stt.completed", on_recognized)
    bus.on("lumi.stt.error", on_error)
    bus.on("speak", on_speak)
    if args.wake:
        bus.on("lumi.wake.state", on_wake_state)
        bus.on("lumi.wake.detected", on_wake_detected)
        bus.on("lumi.wake.error", on_error)

    bus.on(
        "complete_intent_failure",
        on_error,
    )

    bus.run_in_thread()

    try:

        if not bus.connected_event.wait(10):

            print("ERRO: MessageBus indisponivel")

            return 1

        print("Request ID:", value)

        input("Pressione ENTER para iniciar...")

        started = time.monotonic()

        bus.emit(
            Message(
                "lumi.wake.start" if args.wake else "lumi.stt.start",
                {},
                request_context(
                    value, "lumi-voice-cli"
                ),
            )
        )

        if not finished.wait(480):

            print("Timeout aguardando resposta correlacionada")

            return 2

        return 1 if failed.is_set() else 0

    except KeyboardInterrupt:

        bus.emit(
            Message(
                "lumi.stt.stop",
                {},
                request_context(
                    value, "lumi-voice-cli"
                ),
            )
        )

        return 130

    finally:

        bus.close()


if __name__ == "__main__":

    sys.exit(main())
