from threading import Event
from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message

bus = MessageBusClient()
received = Event()


def on_speak(message):
    print("LUMI:", message.data, flush=True)
    received.set()


def on_event(raw):
    if isinstance(raw, str):
        try:
            msg = Message.deserialize(raw)
            if any(key in msg.msg_type for key in (
                "intent", "skill", "speak", "failure", "utterance"
            )):
                print("EVENT:", msg.msg_type, msg.data, flush=True)
        except Exception:
            pass


bus.on("speak", on_speak)
bus.on("message", on_event)

try:
    bus.run_in_thread()

    text = "quem \u00e9 voc\u00ea"

    print("Enviando:", text, flush=True)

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

    if received.wait(15):
        print("LUMI RESPONSE: OK")
    else:
        print("LUMI RESPONSE: TIMEOUT")

finally:
    bus.close()
