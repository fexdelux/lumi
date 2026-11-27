import sys

from pathlib import Path
from queue import Queue, Empty
from datetime import datetime

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from ui.providers.audio_monitor import AudioMonitor
from ui.providers.audio_devices import AudioDevices


events = Queue()
monitor = AudioMonitor(events)
devices = AudioDevices()

monitor.start()

print(
    "Desconecte e reconecte o microfone.",
    flush=True
)

print(
    "Pressione Ctrl+C para finalizar.",
    flush=True
)

try:

    while True:

        try:

            event = events.get(timeout=1)

        except Empty:
            continue

        print(
            "\nEvento:", event,
            datetime.now().isoformat(),
            flush=True
        )

        print("Entradas:", devices.inputs())
        print("Saidas:", devices.outputs())

except KeyboardInterrupt:

    print("\nFinalizando teste.")

finally:

    monitor.stop()
    monitor.join(timeout=3)

    print(
        "Thread encerrada:",
        not monitor.is_alive()
    )
