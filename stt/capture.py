import os
import subprocess
import time

from threading import Event

from ui.providers.audio_selector import AudioSelector

from .providers.base import STTError, STTCancelled


class AudioCapture:

    RATE = 16000

    def __init__(self, selector=None):

        self.selector = (
            selector if selector is not None
            else AudioSelector()
        )

    def resolve(self):

        selected = self.selector.resolve("input")

        if not selected:
            raise STTError("Microfone indisponivel")

        return selected["pcm"]

    def capture(self, seconds=6, cancel=None):

        cancel = cancel if cancel is not None else Event()

        if type(seconds) is not int \
                or not 1 <= seconds <= 30:
            raise STTError("Duracao de captura invalida")

        if cancel.is_set():
            raise STTCancelled("Captura cancelada")

        device = self.resolve()

        command = [
            "/usr/bin/arecord",
            "-q",
            "-D", device,
            "-f", "S16_LE",
            "-r", str(self.RATE),
            "-c", "1",
            "-t", "raw",
            "-d", str(seconds),
        ]

        deadline = time.monotonic() + seconds + 5

        try:

            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={
                    **os.environ,
                    "LANG": "C",
                    "LC_ALL": "C",
                },
            )

        except OSError as exc:
            raise STTError(
                f"Falha ao iniciar captura: {exc}"
            ) from exc

        try:

            while True:

                if cancel.is_set():
                    raise STTCancelled("Captura cancelada")

                remaining = deadline - time.monotonic()

                if remaining <= 0:
                    raise STTError("Tempo limite de captura")

                try:

                    pcm, stderr = process.communicate(
                        timeout=min(0.2, remaining)
                    )

                    break

                except subprocess.TimeoutExpired:
                    continue

            if cancel.is_set():
                raise STTCancelled("Captura cancelada")

            if process.returncode != 0:
                raise STTError(
                    stderr.decode(errors="replace")
                )

            if b"overrun" in stderr.lower():
                raise STTError("Perda de audio ALSA")

            if len(pcm) != seconds * self.RATE * 2:
                raise STTError("Captura incompleta")

            return pcm

        finally:

            if process.poll() is None:

                process.terminate()

                try:
                    process.communicate(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
