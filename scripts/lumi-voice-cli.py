import argparse
import sys
import time

from pathlib import Path
from threading import Event


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message

from stt.config import DEFAULT_WAKE_ALIAS, WAKE_ALIASES

from common.correlation import (
    new_request_id,
    request_context,
    matches_request,
    request_id,
)


def main():

    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--wake", action="store_true",
        help="Aguardar a palavra de ativacao antes de iniciar o reconhecimento",
    )
    mode.add_argument(
        "--wake-on", action="store_true",
        help="Ativar escuta continua e acompanhar a proxima interacao",
    )
    mode.add_argument(
        "--wake-off", action="store_true",
        help="Desativar escuta continua",
    )
    args = parser.parse_args()

    bus = MessageBusClient()

    finished = Event()
    failed = Event()

    command_id = new_request_id()
    value = None if args.wake_on else command_id
    mode_reply = Event()

    def send(event, correlation=command_id):
        bus.emit(Message(event, {}, request_context(correlation, "lumi-voice-cli")))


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

    def wake_name(message):
        alias = message.data.get("alias", DEFAULT_WAKE_ALIAS)
        return WAKE_ALIASES.get(alias if isinstance(alias, str) else None, "Lumi")

    def on_wake_state(message):

        if not matches_request(message, value):
            return

        state = message.data.get("state")
        if state == "listening":
            print(f"DIGA {wake_name(message).upper()}!", flush=True)
        elif state in ("timeout", "cancelled"):
            print("Wake:", state, flush=True)
            failed.set()
            finished.set()

    def on_wake_mode(message):
        if not matches_request(message, command_id):
            return
        enabled = message.data.get("enabled")
        if args.wake_on and enabled:
            print("Escuta continua habilitada. Aguarde a indicacao para falar.", flush=True)
        elif args.wake_off and not enabled:
            print("Escuta continua desativada.", flush=True)
            finished.set()
        else:
            print("Nao foi possivel alterar a escuta continua.", flush=True)
            failed.set()
            finished.set()
        mode_reply.set()

    def on_wake_ready(message):
        if value is None:
            print(f"DIGA {wake_name(message).upper()}!", flush=True)

    def on_wake_detected(message):
        nonlocal value, started
        if args.wake_on and value is None and message.data.get("continuous") is True:
            value = request_id(message)
            started = time.monotonic()

        if matches_request(message, value):
            print(f"{wake_name(message)} detectada. Aguarde FALE AGORA!", flush=True)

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
    if args.wake or args.wake_on:
        bus.on("lumi.wake.state", on_wake_state)
        bus.on("lumi.wake.detected", on_wake_detected)
        bus.on("lumi.wake.error", on_error)

    if args.wake_on:
        bus.on("lumi.wake.ready", on_wake_ready)
    if args.wake_on or args.wake_off:
        bus.on("lumi.wake.mode", on_wake_mode)

    bus.on(
        "complete_intent_failure",
        on_error,
    )

    bus.run_in_thread()

    try:

        if not bus.connected_event.wait(10):

            print("ERRO: MessageBus indisponivel")

            return 1

        if args.wake_on or args.wake_off:
            send("lumi.wake.enable" if args.wake_on else "lumi.wake.disable")
            if not mode_reply.wait(10):
                print("Timeout aguardando estado da escuta continua")
                return 2
        else:
            print("Request ID:", value)
            input("Pressione ENTER para iniciar...")
            started = time.monotonic()
            send("lumi.wake.start" if args.wake else "lumi.stt.start")

        if not finished.wait(480):

            print("Timeout aguardando resposta correlacionada")

            return 2

        return 1 if failed.is_set() else 0

    except KeyboardInterrupt:

        if args.wake_on:
            send("lumi.wake.disable")
        if value is not None:
            send("lumi.stt.stop", value)

        return 130

    finally:

        bus.close()


if __name__ == "__main__":

    sys.exit(main())
