#!/usr/bin/env python3

import logging
import signal
import sys

from pathlib import Path
from threading import Event


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from ovos_bus_client import MessageBusClient

from stt.service import ListeningService


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


def main():

    shutdown = Event()

    bus = MessageBusClient()

    service = ListeningService(bus)

    def stop(*args):

        shutdown.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    service.register()

    try:

        bus.run_in_thread()

        if not bus.connected_event.wait(10):

            logging.error("MessageBus indisponivel")

            return 1

        service.load_wake_preferences()

        logging.info(
            "LUMI Listening Service ready"
        )

        shutdown.wait()

        return 0

    finally:

        closed = service.close()

        logging.info(
            "Listening Service closed: %s",
            closed,
        )

        bus.close()


if __name__ == "__main__":

    sys.exit(main())
