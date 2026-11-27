import os
import re
import selectors
import subprocess

from threading import Thread, Event
from time import monotonic


class AudioMonitor(Thread):

    DEBOUNCE = 0.5

    EVENT_PATTERN = re.compile(
        r"^UDEV\s+\[[^\]]+\]\s+"
        r"(add|remove|change)\s+.*\(sound\)$"
    )

    def __init__(self, events):

        super().__init__(
            daemon=True,
            name="lumi-audio-monitor"
        )

        self.events = events
        self.stopped = Event()

    def stop(self):

        self.stopped.set()

    def run(self):

        while not self.stopped.is_set():

            try:

                self.monitor()

            except Exception as exc:

                print(
                    f"AUDIO MONITOR: erro {exc}",
                    flush=True
                )

            if not self.stopped.is_set():

                print(
                    "AUDIO MONITOR: reconectando",
                    flush=True
                )

                self.stopped.wait(3)

    def monitor(self):

        process = subprocess.Popen(
            [
                "/usr/bin/stdbuf",
                "-oL",
                "/usr/bin/udevadm",
                "monitor",
                "--udev",
                "--subsystem-match=sound"
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env={
                **os.environ,
                "LANG": "C",
                "LC_ALL": "C"
            }
        )

        buffer = b""

        # Sincroniza os dispositivos ao iniciar
        # ou recuperar o monitor.
        deadline = monotonic() + self.DEBOUNCE

        try:

            with selectors.DefaultSelector() as selector:

                selector.register(
                    process.stdout,
                    selectors.EVENT_READ
                )

                print(
                    "AUDIO MONITOR: iniciado",
                    flush=True
                )

                while not self.stopped.is_set():

                    now = monotonic()

                    timeout = 0.5

                    if deadline is not None:

                        timeout = min(
                            timeout,
                            max(0, deadline - now)
                        )

                    ready = selector.select(timeout)

                    for key, mask in ready:

                        chunk = os.read(
                            key.fileobj.fileno(),
                            4096
                        )

                        if not chunk:
                            return

                        buffer += chunk

                        while b"\n" in buffer:

                            line, buffer = buffer.split(
                                b"\n", 1
                            )

                            line = line.decode(
                                "utf-8",
                                errors="replace"
                            ).strip()

                            if self.EVENT_PATTERN.match(line):

                                deadline = (
                                    monotonic()
                                    + self.DEBOUNCE
                                )

                    if (
                        deadline is not None
                        and monotonic() >= deadline
                        and not self.stopped.is_set()
                    ):

                        self.events.put(
                            ("audio_changed",)
                        )

                        deadline = None

                        print(
                            "AUDIO MONITOR: hardware alterado",
                            flush=True
                        )

        finally:

            if process.poll() is None:

                process.terminate()

                try:
                    process.wait(timeout=1)

                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

            process.stdout.close()

            print(
                "AUDIO MONITOR: encerrado",
                flush=True
            )
