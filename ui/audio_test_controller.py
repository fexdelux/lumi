import subprocess
from speech.resources import resource_lock
from speech.process import SpeechCancelled

from threading import Thread, Event, Lock
from time import monotonic

from .providers.audio_test import AudioTestProvider


class TestCancelled(Exception):
    pass


class CancellableAudioTest(AudioTestProvider):

    def __init__(self, cancelled):

        super().__init__()
        self.cancelled = cancelled

    def command(self, executable, *args, timeout=15):

        if self.cancelled.is_set():
            raise TestCancelled()

        deadline = monotonic() + timeout

        with subprocess.Popen(
            [executable, *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        ) as process:

            try:

                while True:

                    if self.cancelled.is_set():
                        raise TestCancelled()

                    remaining = deadline - monotonic()

                    if remaining <= 0:
                        raise TimeoutError("Timeout ALSA")

                    try:

                        stdout, stderr = process.communicate(
                            timeout=min(0.1, remaining)
                        )

                        break

                    except subprocess.TimeoutExpired:
                        continue

                if process.returncode != 0:

                    raise subprocess.CalledProcessError(
                        process.returncode,
                        process.args,
                        stdout,
                        stderr
                    )

                return subprocess.CompletedProcess(
                    process.args,
                    process.returncode,
                    stdout,
                    stderr
                )

            finally:

                if process.poll() is None:

                    process.terminate()

                    try:
                        process.communicate(timeout=1)

                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.communicate()


class AudioTestController:

    def __init__(self):

        self.lock = Lock()
        self.cancelled = Event()

        self.thread = None
        self.state = "idle"
        self.result = None
        self.error = None
        self.started = None
        self.revision = 0

    def update(self, state, result=None, error=None):

        with self.lock:

            self.state = state
            self.result = result
            self.error = error
            self.started = monotonic()
            self.revision += 1

    def snapshot(self):

        with self.lock:

            return {
                "state": self.state,
                "result": self.result,
                "error": self.error,
                "revision": self.revision,
                "elapsed": (
                    monotonic() - self.started
                    if self.started is not None
                    else 0
                )
            }

    @property
    def busy(self):

        return (
            self.thread is not None
            and self.thread.is_alive()
        )

    def start(self, direction):

        if direction not in ("input", "output"):
            raise ValueError("Direcao invalida")

        if self.busy:
            return False

        self.cancelled.clear()
        self.update("starting")

        self.thread = Thread(
            target=self.run,
            args=(direction,),
            daemon=True,
            name="lumi-audio-test"
        )

        self.thread.start()

        return True

    def run(self, direction):

        try:

            provider = CancellableAudioTest(
                self.cancelled
            )

            with resource_lock(
                "audio",
                cancel=self.cancelled,
                timeout=5
            ):

                if direction == "input":

                    result = provider.test_microphone(
                        self.update
                    )

                else:

                    self.update("playing")
                    result = provider.test_output()

            if self.cancelled.is_set():
                raise TestCancelled()

            self.update("completed", result=result)

        except (TestCancelled, SpeechCancelled):

            self.update("cancelled")

        except Exception as exc:

            print(
                f"AUDIO TEST: {exc}",
                flush=True
            )

            self.update(
                "error",
                error=str(exc)
            )

    def cancel(self):

        self.cancelled.set()

    def close(self):

        self.cancel()

        if self.busy:
            self.thread.join(timeout=3)
