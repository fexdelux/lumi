import queue
import time
from common.correlation import new_request_id, validate_request_id

from dataclasses import dataclass
from threading import Event, Lock, Thread

from speech.resources import resource_lock

from .config import STTConfig
from .engine import create_engine
from .stream import AudioStream
from .vad import VoiceActivityDetector

from .providers.base import (
    STTError,
    STTCancelled,
    RecognitionResult,
)


@dataclass(frozen=True)
class ListeningResult:

    request_id: str
    recognition: RecognitionResult
    elapsed: float


class ListeningManager:

    MAX_FRAMES = 1501

    def __init__(
        self,
        engine_factory=create_engine,
        stream=None,
        vad_factory=None,
    ):

        self.engine_factory = engine_factory

        self.stream = (
            stream if stream is not None
            else AudioStream()
        )

        self.vad_factory = (
            vad_factory if vad_factory is not None
            else lambda: VoiceActivityDetector(
                start_frames=10,
                silence_frames=150,
                preroll_frames=50,
            )
        )

        self._busy = Lock()
        self._state_lock = Lock()
        self._cancel = None

    def cancel(self):

        with self._state_lock:

            if self._cancel is not None:
                self._cancel.set()

    def listen(
        self, seconds=12, notify=None, request_id=None, *, model_provider=None
    ):

        if type(seconds) is not int \
                or not 1 <= seconds <= 30:
            raise STTError("Duracao invalida")

        request_id = (
            new_request_id()
            if request_id is None
            else validate_request_id(request_id)
        )

        if not self._busy.acquire(blocking=False):
            raise STTError("Escuta ja em andamento")

        cancel = Event()

        with self._state_lock:
            self._cancel = cancel

        notify = notify or (lambda state: None)


        start = time.monotonic()

        engine = None

        try:

            config = STTConfig().load()

            if model_provider is None:
                engine = self.engine_factory(config)
            else:
                engine = self.engine_factory(config, model_provider=model_provider)

            with resource_lock(
                "inference",
                cancel=cancel,
                timeout=30,
            ):

                try:

                    notify("loading")

                    engine.load()

                    with resource_lock(
                        "audio",
                        cancel=cancel,
                        timeout=10,
                    ):

                        result = self._recognize(
                            engine,
                            seconds,
                            cancel,
                            notify,
                        )

                    if cancel.is_set():
                        raise STTCancelled(
                            "Escuta cancelada"
                        )

                    return ListeningResult(
                        request_id=request_id,
                        recognition=result,
                        elapsed=time.monotonic() - start,
                    )

                finally:

                    engine.close()

        finally:

            with self._state_lock:
                self._cancel = None

            self._busy.release()

    def _recognize(
        self,
        engine,
        seconds,
        cancel,
        notify,
    ):

        pcm = queue.Queue(maxsize=self.MAX_FRAMES)

        done = Event()
        stop = Event()

        failures = []

        vad = self.vad_factory()

        def cancelled():

            return cancel.is_set() or stop.is_set()

        def capture():

            frames = self.stream.frames(
                seconds,
                cancelled,
            )

            try:

                for frame in frames:

                    if cancelled():
                        break

                    for block in vad.feed(frame):

                        pcm.put_nowait(block)

                    if vad.finished:
                        break

            except Exception as exc:

                failures.append(exc)

            finally:

                try:
                    close = getattr(frames, "close", None)

                    if callable(close):
                        close()

                except Exception as exc:
                    failures.append(exc)

                done.set()

        def blocks():

            while True:

                if cancel.is_set():
                    raise STTCancelled(
                        "Escuta cancelada"
                    )

                if done.is_set() and pcm.empty():

                    if failures:

                        raise STTError(
                            str(failures[0])
                        ) from failures[0]

                    break

                try:

                    yield pcm.get(timeout=0.1)

                except queue.Empty:
                    continue

        notify("listening")

        worker = Thread(
            target=capture,
            name="lumi-stt-capture",
        )

        worker.start()

        try:

            result = engine.recognize_stream(
                blocks(),
                cancel=cancel,
            )

            if failures:
                raise STTError(str(failures[0]))

            if not vad.started:
                raise STTError("Nenhuma fala detectada")

            notify("recognized")

            return result

        finally:

            stop.set()

            worker.join()
