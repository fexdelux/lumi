from copy import deepcopy
from threading import Thread, Lock
from time import monotonic


class SkillsCache:

    TTL = 60
    COOLDOWN = 10

    def __init__(self, provider, notify=None):

        self.provider = provider
        self.notify = notify

        self.lock = Lock()
        self.last_attempt = None
        self.last_success = None
        self.busy = False
        self.closed = False

        self.data = {
            "available": False,
            "core_running": None,
            "total": 0,
            "skills": [],
            "error": None,
            "loading": False,
            "stale": False
        }

    def snapshot(self):

        with self.lock:

            data = deepcopy(self.data)

            data["loading"] = self.busy

            return data

    def refresh(self, force=False):

        with self.lock:

            if self.closed or self.busy:
                return False

            now = monotonic()

            if self.last_attempt is not None:

                elapsed = now - self.last_attempt

                if elapsed < self.COOLDOWN:
                    return False

            if not force and self.last_success is not None:

                age = now - self.last_success

                if age < self.TTL:
                    return False

            self.busy = True
            self.last_attempt = now

            worker = Thread(
                target=self._refresh,
                daemon=True,
                name="lumi-skills-refresh"
            )

            try:
                worker.start()
            except RuntimeError:
                self.busy = False
                raise

            return True

    def _refresh(self):

        try:

            result = self.provider.snapshot()

        except Exception as exc:

            result = {
                "available": False,
                "core_running": None,
                "error": str(exc)
            }

        with self.lock:

            if result.get("available"):

                self.data.update(result)
                self.data["stale"] = False
                self.last_success = monotonic()

            else:

                self.data["core_running"] = (
                    result.get("core_running")
                )

                self.data["error"] = (
                    result.get("error")
                )

                self.data["stale"] = (
                    self.data["available"]
                )

            self.busy = False

            notify = (
                self.notify
                if not self.closed else None
            )

        if notify is not None:
            notify()

    def close(self):

        with self.lock:

            self.closed = True
            self.notify = None
