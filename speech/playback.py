import shutil
import subprocess
from threading import Event
from .process import run_process
from pathlib import Path

from ui.providers.audio_selector import AudioSelector

from .providers.base import SpeechError


class AudioPlayback:

    def __init__(self, selector=None):

        self.selector = selector or AudioSelector()

    def resolve(self):

        device = self.selector.resolve("output")

        if device is None:
            raise SpeechError(
                "Dispositivo de audio indisponivel"
            )

        return (
            f"plughw:CARD={device['id']},"
            f"DEV={device['device']}"
        )

    def command(self, filename):

        filename = Path(filename)

        if not filename.is_file():
            raise SpeechError("Arquivo de audio inexistente")

        if shutil.which("aplay") is None:
            raise SpeechError("ALSA aplay indisponivel")

        return [
            "aplay",
            "-q",
            "-D", self.resolve(),
            str(filename)
        ]

    def play(self, filename, timeout=120, cancel=None):

        cancel = cancel if cancel is not None else Event()

        try:
            run_process(
                self.command(filename),
                timeout=timeout,
                cancel=cancel
            )

        except (
            subprocess.SubprocessError,
            OSError
        ) as exc:
            raise SpeechError(
                f"Falha na reproducao: {exc}"
            ) from exc
