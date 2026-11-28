import fcntl

from pathlib import Path

from .providers.base import SpeechError


ROOT = Path(__file__).resolve().parents[1]


class CacheAdmin:

    def __init__(self, root=None):

        self.root = Path(root or ROOT)
        self.runtime = self.root / "cache"
        self.directory = self.runtime / "speech"

    def files(self):

        return [
            path
            for path in self.directory.glob("*.wav")
            if (
                path.is_file()
                and not path.is_symlink()
                and len(path.stem) == 64
                and all(
                    c in "0123456789abcdef"
                    for c in path.stem
                )
            )
        ]

    def snapshot(self):

        count = 0
        size = 0

        for path in self.files():

            try:
                size += path.stat().st_size
                count += 1

            except FileNotFoundError:
                continue

        return {
            "files": count,
            "bytes": size,
            "mib": size / (1024 * 1024)
        }

    def clear(self):

        self.runtime.mkdir(
            parents=True, exist_ok=True
        )

        with (self.runtime / "speech.lock").open("a") as lock:

            try:

                fcntl.flock(
                    lock,
                    fcntl.LOCK_EX | fcntl.LOCK_NB
                )

            except BlockingIOError:

                raise SpeechError("TTS ocupado")

            removed = 0

            for path in self.files():

                path.unlink(missing_ok=True)
                removed += 1

            return removed
