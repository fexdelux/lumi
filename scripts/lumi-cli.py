import sys
import time
import unicodedata
from threading import Event

from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message

sys.stdin.reconfigure(
    encoding="utf-8",
    errors="replace"
)

bus = MessageBusClient()
response_received = Event()

started_at = 0


def normalize(text):
    return unicodedata.normalize(
        "NFC", text
    ).lower().strip().rstrip("?!.")


def on_speak(message):
    utterance = message.data.get("utterance", "")

    if utterance:
        elapsed = time.monotonic() - started_at

        print(f"\nLUMI: {utterance}", flush=True)
        print(f"[Resposta: {elapsed:.3f}s]")

        response_received.set()


def on_failure(message):
    print("\nLUMI: Intencao nao reconhecida.")
    response_received.set()


bus.on("speak", on_speak)
bus.on("complete_intent_failure", on_failure)

bus.run_in_thread()

if not bus.connected_event.wait(timeout=10):
    print("ERRO: MessageBus indisponivel.")
    bus.close()
    sys.exit(1)

print("MessageBus conectado.")

print("=" * 45)
print("LUMI Genesis - Terminal v0.2.2")
print("Digite sair para encerrar.")
print("=" * 45)

try:
    while True:
        text = input("\nVoce: ").strip()

        if text.lower() in ("sair", "exit", "quit"):
            break

        if not text:
            continue

        text = normalize(text)

        response_received.clear()
        started_at = time.monotonic()

        bus.emit(Message(
            "recognizer_loop:utterance",
            {
                "utterances": [text],
                "lang": "pt-br"
            },
            {
                "source": "lumi-cli",
                "lang": "pt-br"
            }
        ))

        if not response_received.wait(150):
            print("\nLUMI: Tempo limite excedido.")

except (KeyboardInterrupt, EOFError):
    pass

finally:
    bus.close()
    print("\nLUMI CLI encerrado.")
