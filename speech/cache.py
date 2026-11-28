import hashlib
import json
import os
import tempfile
import time
import shutil
import wave
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class SpeechCache:

    def __init__(
        self,
        directory=None,
        max_size_mb=50,
        enabled=True
    ):

        self.directory = Path(
            directory or ROOT / "cache/speech"
        )

        self.max_bytes = max_size_mb * 1024 * 1024
        self.enabled = enabled

        if self.enabled:
            self.directory.mkdir(
                mode=0o700,
                parents=True,
                exist_ok=True
            )

    @staticmethod
    def key(text, engine, settings):

        content = json.dumps(
            {
                "version": 1,
                "text": text.strip(),
                "engine": engine,
                "settings": settings
            },
            ensure_ascii=False,
            sort_keys=True
        )

        return hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def valid(filename):

        try:

            with wave.open(str(filename), "rb") as wav:

                if (
                    wav.getnframes() <= 0
                    or wav.getsampwidth() != 2
                    or wav.getnchannels() != 1
                    or wav.getframerate() <= 0
                ):
                    return False

                expected = (
                    wav.getnframes()
                    * wav.getsampwidth()
                    * wav.getnchannels()
                )

                return (
                    len(wav.readframes(wav.getnframes()))
                    == expected
                )

        except (OSError, EOFError, wave.Error):

            return False

    def path(self, key):

        if (
            len(key) != 64
            or any(c not in "0123456789abcdef" for c in key)
        ):
            raise ValueError("Chave de cache invalida")

        return self.directory / f"{key}.wav"

    def get(self, key):

        if not self.enabled:
            return None

        filename = self.path(key)

        if not filename.is_file():
            return None

        if not self.valid(filename):

            filename.unlink(missing_ok=True)

            return None

        now = time.time()

        os.utime(filename, (now, now))

        return filename

    def put(self, key, source):

        if not self.enabled:
            return None

        source = Path(source)

        if not self.valid(source):
            return None

        if source.stat().st_size > self.max_bytes:
            return None

        destination = self.path(key)

        with tempfile.TemporaryDirectory(
            prefix=".tts-",
            dir=self.directory
        ) as directory:

            temporary = Path(directory) / "audio.wav"

            shutil.copyfile(source, temporary)

            temporary.chmod(0o600)

            temporary.replace(destination)

        self.prune(protected=destination)

        return destination

    def prune(self, protected=None):

        if not self.enabled:
            return

        files = [
            file for file in self.directory.glob("*.wav")
            if file.is_file()
        ]

        total = sum(
            file.stat().st_size for file in files
        )

        files.sort(key=lambda file: file.stat().st_mtime)

        for file in files:

            if total <= self.max_bytes:
                break

            if file == protected:
                continue

            size = file.stat().st_size

            file.unlink(missing_ok=True)

            total -= size
