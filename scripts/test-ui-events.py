from time import sleep

from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message


bus = MessageBusClient()
bus.run_in_thread()


def emit(event, data=None):

    print(f"Evento: {event}", flush=True)

    bus.emit(Message(event, data or {}))


try:

    if not bus.connected_event.wait(10):
        raise RuntimeError("MessageBus indisponivel")

    emit("recognizer_loop:record_begin")
    sleep(5)

    emit("recognizer_loop:record_end")
    sleep(5)

    emit("recognizer_loop:audio_output_start")
    sleep(5)

    emit("recognizer_loop:audio_output_end")
    sleep(5)

    emit("lumi.display.error")
    sleep(7)

    print("Teste concluido.")

finally:

    bus.close()
