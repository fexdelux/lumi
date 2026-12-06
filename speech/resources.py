import fcntl
import json
import time

from contextlib import contextmanager, nullcontext
from pathlib import Path
from urllib.request import build_opener, ProxyHandler

from .providers.base import SpeechError
from .process import SpeechCancelled


RUNTIME = Path.home() / "lumi/cache"


class ResourceBusy(SpeechError):
    pass


def _resource_path(name):
    if name not in ("inference", "audio"):
        raise ValueError("Recurso invalido")
    RUNTIME.mkdir(parents=True, exist_ok=True)
    return RUNTIME / f"{name}.lock"


def foreground_requested(name):
    """Check for a foreground holder or waiter on the resource."""
    intent_path = _resource_path(name).with_suffix(".intent")
    with intent_path.open("a") as intent:
        try:
            fcntl.flock(intent, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        return False


@contextmanager
def resource_lock(name, cancel=None, timeout=30, *, background=False):
    path = _resource_path(name)
    deadline = time.monotonic() + timeout
    intent_context = (
        nullcontext() if background else path.with_suffix(".intent").open("a")
    )

    with intent_context as intent, path.open("a") as lock:
        if intent is not None:
            # Advertise the request before waiting for the actual resource.
            fcntl.flock(intent, fcntl.LOCK_SH)

        while True:
            if cancel is not None and cancel.is_set():
                raise SpeechCancelled("Operacao cancelada")

            if time.monotonic() >= deadline or (
                background and foreground_requested(name)
            ):
                raise ResourceBusy(f"Recurso ocupado: {name}")

            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if cancel is not None:
                    cancel.wait(0.1)
                else:
                    time.sleep(0.1)

        yield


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
