import shutil
import subprocess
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

    def play(self, filename, timeout=120):

        try:
            subprocess.run(
                self.command(filename),
                capture_output=True,
                timeout=timeout,
                check=True
            )

        except (
            subprocess.SubprocessError,
            OSError
        ) as exc:
            raise SpeechError(
                f"Falha na reproducao: {exc}"
            ) from exc
