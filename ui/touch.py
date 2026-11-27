import sys

from pathlib import Path
from select import select
from threading import Thread, Event


# Importa o driver original sem conflito
# com o modulo ui.touch.
DRIVER = Path.home() / "LCD-show/lumi-lcd"

sys.path.insert(0, str(DRIVER))

from touch import (
    Touch,
    open_touch,
    load_calibration,
    apply_affine
)


class TouchReader(Thread):

    def __init__(self, events):

        super().__init__(daemon=True)

        self.events = events
        self.stop_event = Event()

    def stop(self):
        self.stop_event.set()

    def run(self):

        device = None

        try:

            device = open_touch()

            touch = Touch(device)

            identity = {
                **touch.identity,
                "rotation": 90,
                "resolution": [480, 320]
            }

            matrix = load_calibration(
                Path.home() / "lumi-touch.json",
                identity
            )

            print(
                f"Touch conectado: {device.name}",
                flush=True
            )

            while not self.stop_event.is_set():

                ready, _, _ = select(
                    [device.fd], [], [], 1
                )

                if not ready:
                    continue

                for point in touch.taps():

                    x, y = apply_affine(
                        matrix, point
                    )

                    x = max(
                        0, min(479, round(x * 479))
                    )

                    y = max(
                        0, min(319, round(y * 319))
                    )

                    self.events.put(
                        ("touch", x, y)
                    )

        except Exception as exc:

            print(
                f"Touch indisponivel: {exc}",
                flush=True
            )

        finally:

            if device is not None:
                device.close()
