import fcntl
import json
import math
import os
import tempfile

from contextlib import contextmanager
from pathlib import Path
from time import monotonic


class WeatherGuard:

    MIN_INTERVAL = 60

    def __init__(self, directory):
        self.directory = Path(directory)
        self.lock = self.directory / "weather.lock"
        self.state = self.directory / "weather-attempt.json"

    @contextmanager
    def acquire(self):

        self.directory.mkdir(
            parents=True, exist_ok=True
        )

        with self.lock.open("a+") as file:

            try:
                fcntl.flock(
                    file,
                    fcntl.LOCK_EX | fcntl.LOCK_NB
                )
            except BlockingIOError:
                yield False
                return

            try:
                yield True
            finally:
                fcntl.flock(file, fcntl.LOCK_UN)

    def boot_id(self):

        return Path(
            "/proc/sys/kernel/random/boot_id"
        ).read_text().strip()

    def remaining(self):

        try:
            data = json.loads(self.state.read_text())

            if data["boot_id"] != self.boot_id():
                return 0

            attempt = float(data["attempt"])

        except (
            FileNotFoundError, ValueError,
            TypeError, KeyError, OverflowError
        ):
            return 0

        elapsed = monotonic() - attempt

        if not math.isfinite(elapsed) or elapsed < 0:
            return 0

        return max(
            0,
            self.MIN_INTERVAL - elapsed
        )

    def record_attempt(self):

        temporary = None

        try:

            with tempfile.NamedTemporaryFile(
                mode="w",
                dir=self.directory,
                delete=False
            ) as file:

                temporary = Path(file.name)

                json.dump({
                    "boot_id": self.boot_id(),
                    "attempt": monotonic()
                }, file)

            os.replace(temporary, self.state)

        finally:

            if temporary is not None:
                temporary.unlink(missing_ok=True)
