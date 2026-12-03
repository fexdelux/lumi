import os
import selectors
import subprocess
import tempfile
import time

from .capture import AudioCapture
from .providers.base import STTError, STTCancelled


class AudioStream:

    FRAME_BYTES = 640

    def __init__(self, capture=None):

        self.capture = (
            capture if capture is not None
            else AudioCapture()
        )

    def frames(self, seconds, cancelled):

        if type(seconds) is not int \
                or not 1 <= seconds <= 30:
            raise STTError("Duracao invalida")

        if cancelled():
            raise STTCancelled("Captura cancelada")

        device = self.capture.resolve()

        command = [
            "/usr/bin/arecord",
            "-q",
            "-D", device,
            "-f", "S16_LE",
            "-r", "16000",
            "-c", "1",
            "-t", "raw",
            "-d", str(seconds),
        ]

        deadline = time.monotonic() + seconds + 5

        with tempfile.TemporaryFile() as errors:

            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=errors,
                env={
                    **os.environ,
                    "LANG": "C",
                    "LC_ALL": "C",
                },
            )

            buffer = bytearray()
            intentional_stop = False

            try:

                with selectors.DefaultSelector() as poll:

                    poll.register(
                        process.stdout,
                        selectors.EVENT_READ,
                    )

                    while True:

                        if cancelled():
                            raise STTCancelled(
                                "Captura cancelada"
                            )

                        if time.monotonic() >= deadline:
                            raise STTError(
                                "Timeout de captura"
                            )

                        if not poll.select(timeout=0.1):
                            continue

                        data = os.read(
                            process.stdout.fileno(),
                            4096,
                        )

                        if not data:
                            break

                        buffer.extend(data)

                        while len(buffer) >= self.FRAME_BYTES:

                            frame = bytes(
                                buffer[:self.FRAME_BYTES]
                            )

                            del buffer[:self.FRAME_BYTES]

                            yield frame

                if process.wait(timeout=2) != 0:
                    raise STTError("Falha ALSA")

            except GeneratorExit:

                intentional_stop = True
                raise

            finally:

                if process.poll() is None:

                    process.terminate()

                    try:
                        process.wait(timeout=2)

                    except subprocess.TimeoutExpired:

                        process.kill()
                        process.wait()

                process.stdout.close()

                errors.seek(0)
                diagnostics = errors.read().lower()

                if b"overrun" in diagnostics:
                    raise STTError("Perda de audio ALSA")

                if not intentional_stop \
                        and not cancelled() \
                        and process.returncode == 0 \
                        and buffer:
                    raise STTError("Frame PCM incompleto")
