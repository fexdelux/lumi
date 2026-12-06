from contextlib import closing
from itertools import chain
from time import monotonic

from speech.resources import foreground_requested, resource_lock

from .config import DEFAULT_WAKE_ALIAS
from .engine import ROOT
from .stream import AudioStream
from .wake_word import WakeWordDetector


def detect_wake(provider, config, seconds, cancel, *, ready=None, paused=None):
    path = ROOT / "models/stt" / config["model"]
    detector = WakeWordDetector(provider, path, alias=config.get("wake_alias", DEFAULT_WAKE_ALIAS))
    background = paused is not None
    next_check = 0
    foreground = False

    def cancelled():
        nonlocal next_check, foreground
        if cancel.is_set() or (background and paused()):
            return True

        if background and monotonic() >= next_check:
            foreground = foreground_requested("inference") or foreground_requested("audio")
            next_check = monotonic() + 0.1
        return foreground

    timeout = 0.25 if background else 5
    with resource_lock("inference", cancel=cancel, timeout=timeout, background=background):
        provider.load(path)
        with resource_lock("audio", cancel=cancel, timeout=timeout, background=background):
            with closing(AudioStream().frames(seconds, cancelled)) as frames:
                initial = next(frames, None)
                if initial is None:
                    return None
                if ready is not None:
                    ready()
                pcm = chain((initial,), frames)
                with closing(detector.detect(pcm, cancelled)) as matches:
                    return next(matches, None)
