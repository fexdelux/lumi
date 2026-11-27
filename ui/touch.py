import sys

from pathlib import Path
from select import select
from threading import Thread, Event


DRIVER = Path.home() / "LCD-show/lumi-lcd"

sys.path.insert(0, str(DRIVER))

from touch import (
    Touch,
    open_touch,
    load_calibration,
    apply_affine
)


class TouchReader(Thread):

    RETRY_INTERVAL = 3
    SELECT_TIMEOUT = 1

    def __init__(self, events):

        super().__init__(daemon=True)

        self.events = events
        self.stop_event = Event()

    def stop(self):

        self.stop_event.set()

    def run(self):

        while not self.stop_event.is_set():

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

                self.read_events(
                    device, touch, matrix
                )

            except Exception as exc:

                if not self.stop_event.is_set():

                    print(
                        f"Touch indisponivel: {exc}",
                        flush=True
                    )

            finally:

                if device is not None:

                    try:
                        device.close()

                    except OSError as exc:

                        print(
                            f"Touch close: {exc}",
                            flush=True
                        )

            if not self.stop_event.is_set():

                print(
                    "Touch reconectando...",
                    flush=True
                )

                self.stop_event.wait(
                    self.RETRY_INTERVAL
                )

        print(
            "Touch Reader encerrado.",
            flush=True
        )

    def read_events(self, device, touch, matrix):

        while not self.stop_event.is_set():

            ready, _, _ = select(
                [device.fd],
                [],
                [],
                self.SELECT_TIMEOUT
            )

            if not ready:
                continue

            if self.stop_event.is_set():
                break

            for point in touch.taps():

                if self.stop_event.is_set():
                    break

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
