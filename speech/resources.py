import fcntl
import json
import time

from contextlib import contextmanager
from pathlib import Path
from urllib.request import build_opener, ProxyHandler

from .providers.base import SpeechError
from .process import SpeechCancelled


RUNTIME = Path.home() / "lumi/cache"


@contextmanager
def resource_lock(name, cancel=None, timeout=30):

    if name not in ("inference", "audio"):
        raise ValueError("Recurso invalido")

    RUNTIME.mkdir(parents=True, exist_ok=True)

    deadline = time.monotonic() + timeout

    with (RUNTIME / f"{name}.lock").open("a") as lock:

        while True:

            if cancel is not None and cancel.is_set():
                raise SpeechCancelled("Operacao cancelada")

            if time.monotonic() >= deadline:
                raise SpeechError(f"Recurso ocupado: {name}")

            try:

                fcntl.flock(
                    lock,
                    fcntl.LOCK_EX | fcntl.LOCK_NB
                )

                break

            except BlockingIOError:

                if cancel is not None:
                    cancel.wait(0.1)
                else:
                    time.sleep(0.1)

        try:
            yield

        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def wait_ollama_unloaded(cancel=None, timeout=20):

    deadline = time.monotonic() + timeout

    opener = build_opener(ProxyHandler({}))

    while True:

        if cancel is not None and cancel.is_set():
            raise SpeechCancelled("Operacao cancelada")

        if time.monotonic() >= deadline:
            raise SpeechError("Ollama ainda ocupa memoria")

        try:

            with opener.open(
                "http://127.0.0.1:11434/api/ps",
                timeout=2
            ) as response:

                data = json.load(response)

            models = data.get("models")

            if isinstance(models, list) and not models:
                return

        except (OSError, ValueError):
            pass

        if cancel is not None:
            cancel.wait(0.25)
        else:
            time.sleep(0.25)
