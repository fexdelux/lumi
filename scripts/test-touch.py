import sys

from pathlib import Path
from queue import Queue, Empty


sys.path.insert(
    0, str(Path.home() / "lumi")
)

from ui.touch import TouchReader


events = Queue()

reader = TouchReader(events)
reader.start()

print("Toque na tela para testar.")
print("Pressione Ctrl+C para sair.")

try:

    while reader.is_alive():

        try:
            event = events.get(timeout=1)
        except Empty:
            continue
        print(event, flush=True)

except KeyboardInterrupt:
    pass

finally:
    reader.stop()
    reader.join(timeout=2)
