import logging

from threading import Event, Lock, Thread

from ovos_bus_client.message import Message

from common.correlation import (
    request_id,
    request_context,
)

from .manager import ListeningManager
from .config import STTConfig
from .providers.base import STTCancelled


logger = logging.getLogger("lumi.stt")


class ListeningService:

    def __init__(self, bus, manager=None):

        self.bus = bus
        self.config = STTConfig()

        self.manager = (
            manager if manager is not None
            else ListeningManager()
        )

        self.lock = Lock()
        self.active = None
        self.worker = None
        self.closed = False
        self.cancelled = Event()

    def register(self):

        self.bus.on(
            "lumi.stt.start", self.on_start
        )

        self.bus.on(
            "lumi.stt.stop", self.on_stop
        )

    def emit(self, event, value, data=None):

        logged_data = dict(data or {})

        try:
            diagnostic = self.config.load()["diagnostic_log"]
        except (OSError, ValueError):
            diagnostic = False

        if not diagnostic:
            logged_data.pop("text", None)
            logged_data.pop("utterances", None)

        logger.info(
            "STT event=%s request=%s data=%s",
            event,
            value,
            logged_data,
        )

        self.bus.emit(
            Message(
                event,
                data or {},
                request_context(value, "lumi-stt"),
            )
        )

    def state(self, value, state):

        self.emit(
            "lumi.stt.state",
            value,
            {"state": state},
        )

    def on_start(self, message):

        value = request_id(message)

        if value is None:

            logger.warning("Request ID invalido")
            return

        try:
            config = self.config.load()

        except (OSError, ValueError):

            self.emit(
                "lumi.stt.error",
                value,
                {"error": "Configuracao STT invalida"},
            )
            return

        if not config["enabled"]:

            self.emit(
                "lumi.stt.error",
                value,
                {"error": "Reconhecimento desativado"},
            )
            return

        seconds = message.data.get(
            "seconds", config["capture_seconds"]
        )

        if type(seconds) is not int or not 1 <= seconds <= 30:

            self.emit(
                "lumi.stt.error",
                value,
                {"error": "Duracao invalida"},
            )

            return

        with self.lock:

            if self.closed or self.active is not None:

                rejected = True

            else:

                rejected = False
                self.active = value
                self.cancelled.clear()

                self.worker = Thread(
                    target=self.listen,
                    args=(value, seconds),
                    name="lumi-listening",
                )

                self.worker.start()

        if rejected:

            self.emit(
                "lumi.stt.error",
                value,
                {"error": "Escuta indisponivel"},
            )

    def listen(self, value, seconds):

        def notify(state):

            if self.cancelled.is_set():

                raise STTCancelled(
                    "Escuta cancelada"
                )

            self.state(value, state)

        try:

            result = self.manager.listen(
                seconds=seconds,
                notify=notify,
                request_id=value,
            )

            recognition = result.recognition

            if self.cancelled.is_set():

                raise STTCancelled(
                    "Escuta cancelada"
                )

            if not recognition.text.strip():

                self.emit(
                    "lumi.stt.error",
                    value,
                    {"error": "Transcricao vazia"},
                )

                return

            self.emit(
                "lumi.stt.completed",
                value,
                {
                    "text": recognition.text,
                    "confidence": recognition.confidence,
                    "audio_seconds": recognition.audio_seconds,
                    "decode_seconds": recognition.decode_seconds,
                    "elapsed": result.elapsed,
                },
            )

            self.emit(
                "recognizer_loop:utterance",
                value,
                {
                    "utterances": [recognition.text],
                    "lang": "pt-br",
                },
            )

        except STTCancelled:

            self.state(value, "cancelled")

        except Exception as exc:

            logger.exception("Listening failed")

            self.emit(
                "lumi.stt.error",
                value,
                {"error": str(exc)},
            )

        finally:

            with self.lock:
                self.active = None

            self.state(value, "idle")

    def on_stop(self, message):

        value = request_id(message)

        with self.lock:

            if value is not None and value == self.active:

                self.cancelled.set()
                self.manager.cancel()

    def close(self):

        with self.lock:

            self.closed = True
            self.cancelled.set()
            self.manager.cancel()
            worker = self.worker

        if worker is not None:

            worker.join(timeout=10)

            return not worker.is_alive()

        return True
