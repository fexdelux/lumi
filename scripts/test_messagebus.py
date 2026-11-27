from threading import Event
from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message

received = Event()

def on_message(message):
    print("Mensagem recebida:", message.data)
    received.set()

receiver = MessageBusClient()
sender = MessageBusClient()

receiver.on("lumi.test.ping", on_message)

try:
    receiver.run_in_thread()
    sender.run_in_thread()

    sender.emit(Message("lumi.test.ping", {
        "project": "LUMI Genesis",
        "status": "online",
        "message": "Ola, Lumi!"
    }))

    if not received.wait(timeout=5):
        raise RuntimeError("Timeout no MessageBus")

    print("LUMI MessageBus: OK")

finally:
    receiver.close()
    sender.close()
