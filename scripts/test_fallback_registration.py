from threading import Event

from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message

bus = MessageBusClient()
received = Event()


def on_pong(message):
    print("FALLBACK:", message.data, flush=True)

    if message.data.get("skill_id") == "lumi-fallback.lumi":
        if message.data.get("can_handle"):
            received.set()


bus.on("ovos.skills.fallback.pong", on_pong)
bus.run_in_thread()

try:
    if not bus.connected_event.wait(10):
        raise RuntimeError("MessageBus indisponivel")

    bus.emit(Message(
        "ovos.skills.fallback.ping",
        {
            "utterances": ["pergunta de teste"],
            "lang": "pt-BR",
            "range": [90, 101]
        }
    ))

    if received.wait(5):
        print("LUMI Fallback registration: OK")
    else:
        print("LUMI Fallback registration: TIMEOUT")

finally:
    bus.close()
