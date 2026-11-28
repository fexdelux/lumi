import fcntl
import hashlib
import logging
import tempfile

from concurrent.futures import Future
from pathlib import Path
from queue import Queue, Full, Empty
from threading import Event, Lock, Thread

from .config import SpeechConfig
from .cache import SpeechCache
from .engine import synthesize
from .resources import resource_lock
from .playback import AudioPlayback
from .process import SpeechCancelled
from .providers.base import SpeechError


ROOT = Path(__file__).resolve().parents[1]

logger = logging.getLogger("lumi.speech")


class SpeechManager:

    def __init__(self, config=None, playback=None, notify=None):

        self.config = config or SpeechConfig()
        self.playback = playback or AudioPlayback()
        self.notify = notify

        self.queue = Queue(maxsize=8)
        self.lock = Lock()
        self.closed = Event()
        self.current = None

        self.worker = Thread(
            target=self._worker,
            name="lumi-speech",
            daemon=True
        )

        self.worker.start()

    def _state(self, state):

        logger.info("TTS state: %s", state)

        if self.notify:
            try:
                self.notify(state)
            except Exception:
                logger.exception("TTS notification failed")

    def speak(self, text):

        if not isinstance(text, str):
            raise SpeechError("Texto invalido")

        text = text.strip()

        if not text or len(text) > 2000:
            raise SpeechError("Tamanho de texto invalido")

        future = Future()
        cancel = Event()

        with self.lock:

            if self.closed.is_set():
                raise SpeechError("Speech Manager encerrado")

            try:
                self.queue.put_nowait(
                    (text, future, cancel)
                )
            except Full:
                raise SpeechError("Fila TTS cheia")

        return future

    def cancel(self):

        pending = []

        with self.lock:

            if self.current is not None:
                self.current.set()

            while True:

                try:
                    item = self.queue.get_nowait()
                except Empty:
                    break

                pending.append(item)
                self.queue.task_done()

        for _, future, cancel in pending:
            cancel.set()
            future.cancel()

    def close(self):

        with self.lock:
            self.closed.set()

        self.cancel()
        self.worker.join(timeout=5)

        return not self.worker.is_alive()

    def _worker(self):

        while not self.closed.is_set():

            with self.lock:

                try:
                    item = self.queue.get_nowait()
                except Empty:
                    item = None

                if item is not None:
                    self.current = item[2]

            if item is None:
                self.closed.wait(0.1)
                continue

            text, future, cancel = item

            try:

                if future.set_running_or_notify_cancel():
                    result = self._execute(text, cancel)
                    future.set_result(result)

            except Exception as exc:

                if not future.done():
                    future.set_exception(exc)

            finally:

                self._state("idle")

                with self.lock:
                    self.current = None

                self.queue.task_done()

    @staticmethod
    def _identity(engine, settings):

        identity = dict(settings)

        if engine.name == "piper":

            for path in (engine.model, engine.config):

                stat = path.stat()

                identity[path.name] = [
                    stat.st_size,
                    stat.st_mtime_ns
                ]

            constraints = ROOT / "config/constraints-tts.txt"

            if constraints.is_file():
                identity["dependencies"] = hashlib.sha256(
                    constraints.read_bytes()
                ).hexdigest()

        return identity

    @staticmethod
    def _check_cancel(cancel):

        if cancel.is_set():
            raise SpeechCancelled("Fala cancelada")

    def _execute(self, text, cancel):

        runtime = ROOT / "cache"
        runtime.mkdir(exist_ok=True)

        with (runtime / "speech.lock").open("a") as file:

            while True:

                self._check_cancel(cancel)

                try:
                    fcntl.flock(
                        file,
                        fcntl.LOCK_EX | fcntl.LOCK_NB
                    )
                    break
                except BlockingIOError:
                    cancel.wait(0.1)

            return self._speak_locked(text, cancel)

    def _speak_locked(self, text, cancel):

        data = self.config.load()

        if not data["enabled"]:
            return {"status": "disabled"}

        engines = self.config.engines(data)

        cache = SpeechCache(
            enabled=data["cache"]["enabled"],
            max_size_mb=data["cache"]["max_size_mb"]
        )

        candidates = [data["engine"]]

        fallback = data["fallback"]

        if fallback and fallback not in candidates:
            candidates.append(fallback)

        last_error = None

        with tempfile.TemporaryDirectory(
            prefix="lumi-speech-"
        ) as directory:

            output = Path(directory) / "speech.wav"

            for name in candidates:

                self._check_cancel(cancel)

                engine = engines[name]

                try:

                    if not engine.available():
                        raise SpeechError(
                            f"Motor indisponivel: {name}"
                        )

                    settings = self._identity(
                        engine, data[name]
                    )

                    key = cache.key(
                        text, name, settings
                    )

                    audio = cache.get(key)
                    cached = audio is not None

                    if audio is None:

                        self._state("processing")

                        if name == "piper":

                            with resource_lock(
                                "inference",
                                cancel=cancel,
                                timeout=30
                            ):

                                logger.info(
                                    "Inference resource acquired: piper"
                                )

                                synthesize(
                                    engine,
                                    text,
                                    output,
                                    cancel=cancel
                                )

                        else:

                            synthesize(
                                engine,
                                text,
                                output,
                                cancel=cancel
                            )

                        self._check_cancel(cancel)

                        # Nao armazenar a voz de fallback.
                        if name == data["engine"]:
                            audio = cache.put(key, output)

                        if audio is None:
                            audio = output

                except SpeechCancelled:
                    raise

                except (SpeechError, OSError) as exc:

                    logger.warning(
                        "TTS engine unavailable: %s",
                        name
                    )

                    last_error = exc
                    continue

                self._check_cancel(cancel)

                with resource_lock(
                    "audio",
                    cancel=cancel,
                    timeout=10
                ):

                    self._state("speaking")

                    self.playback.play(
                        audio,
                        cancel=cancel
                    )

                return {
                    "status": "completed",
                    "engine": name,
                    "cached": cached,
                    "fallback": name != data["engine"]
                }

        raise SpeechError(
            "Nenhum motor TTS conseguiu sintetizar"
        ) from last_error
