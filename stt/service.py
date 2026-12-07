import logging

from threading import Event, Lock, Thread
from time import monotonic

from ovos_bus_client.message import Message

from common.correlation import (
    new_request_id,
    request_id,
    request_context,
)

from speech.cue import play_activation_beep
from speech.resources import ResourceBusy
from speech.process import SpeechCancelled

from .manager import ListeningManager
from .config import DEFAULT_WAKE_ALIAS, STTConfig
from .providers.base import STTCancelled
from .providers.vosk_model import VoskModelProvider
from .wake_capture import detect_wake


logger = logging.getLogger("lumi.stt")


class ListeningService:

    def __init__(self, bus, manager=None, *, utterance_dispatch=None):

        self.bus = bus
        self.utterance_dispatch = utterance_dispatch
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
        self.wake_session = None
        self.wake_worker = None
        self.tts_busy = False
        self.pending_replies = {}

    def register(self):

        self.bus.on("lumi.wake.start", self.on_wake_start)
        self.bus.on("lumi.wake.enable", self.on_wake_enable)
        self.bus.on("lumi.wake.disable", self.on_wake_disable)
        self.bus.on("lumi.wake.reload", self.on_wake_reload)
        self.bus.on("lumi.tts.state", self.on_tts_state)
        for event in (
            "lumi.tts.completed", "lumi.tts.error", "lumi.tts.cancelled",
            "complete_intent_failure",
        ):
            self.bus.on(event, self.on_reply_finished)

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

        self._start(message, wake=False)

    def on_wake_start(self, message):

        self._start(message, wake=True)

    def _start(self, message, *, wake):

        error_event = "lumi.wake.error" if wake else "lumi.stt.error"

        value = request_id(message)

        if value is None:

            logger.warning("Request ID invalido")
            return

        try:
            config = self.config.load()

        except (OSError, ValueError):

            self.emit(
                error_event,
                value,
                {"error": "Configuracao STT invalida"},
            )
            return

        if not config["enabled"]:

            self.emit(
                error_event,
                value,
                {"error": "Reconhecimento desativado"},
            )
            return

        seconds = message.data.get(
            "seconds", 20 if wake else config["capture_seconds"]
        )

        if type(seconds) is not int or not 1 <= seconds <= 30:

            self.emit(
                error_event,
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
                    target=self.listen_for_wake if wake else self.listen,
                    args=(value, seconds, config) if wake else (value, seconds),
                    name="lumi-listening",
                )

                self.worker.start()

        if rejected:

            self.emit(
                error_event,
                value,
                {"error": "Escuta indisponivel"},
            )

    def on_wake_enable(self, message):
        value = request_id(message)
        if value is not None:
            self._set_wake_mode(value, True)

    def on_wake_disable(self, message):
        value = request_id(message)
        if value is not None:
            self._set_wake_mode(value, False)

    def on_wake_reload(self, message):
        value = request_id(message)
        if value is not None:
            self.load_wake_preferences(value)

    def load_wake_preferences(self, value=None):
        try:
            config = self.config.load()
        except (OSError, ValueError):
            logger.warning("Invalid wake preferences", exc_info=True)
            enabled = False
        else:
            enabled = config["enabled"] and config.get("wake_enabled", False)

        self._set_wake_mode(value or new_request_id(), enabled, reload=True)

    def _set_wake_mode(self, value, enabled, *, reload=False):
        with self.lock:
            enabled = enabled and not self.closed
            if self.wake_session is not None and (reload or not enabled):
                self.wake_session[1].set()
                self.wake_session = None
            if enabled:
                if self.wake_session is None:
                    self.wake_session = (value, Event())
                if self.wake_worker is None or not self.wake_worker.is_alive():
                    self.wake_worker = Thread(
                        target=self.monitor_wake, name="lumi-wake", daemon=True
                    )
                    self.wake_worker.start()

        self.emit("lumi.wake.mode", value, {"enabled": enabled})

    def on_tts_state(self, message):
        with self.lock:
            self.tts_busy = message.data.get("state") in ("processing", "speaking")

    def on_reply_finished(self, message):
        with self.lock:
            self.pending_replies.pop(request_id(message), None)

    def _wake_paused(self):
        with self.lock:
            return self._wake_paused_locked()

    def _expire_replies(self, now):
        for value, deadline in list(self.pending_replies.items()):
            if deadline <= now:
                del self.pending_replies[value]

    def _wake_paused_locked(self):
        if self.pending_replies:
            self._expire_replies(monotonic())
        return (
            self.closed or self.active is not None
            or self.tts_busy or bool(self.pending_replies)
        )

    def monitor_wake(self):
        provider = VoskModelProvider()
        while True:
            with self.lock:
                if self.wake_session is None:
                    self.wake_worker = None
                    return
                mode_id, stop = self.wake_session
            self._monitor_wake_session(provider, mode_id, stop)

    def _monitor_wake_session(self, provider, mode_id, stop):
        announced = False

        def ready():
            nonlocal announced
            if not stop.is_set() and not self._wake_paused():
                self.bus.emit(Message(
                    "lumi.wake.ready",
                    {"alias": config.get("wake_alias", DEFAULT_WAKE_ALIAS)},
                    request_context(mode_id, "lumi-stt")
                ))
                announced = True

        def paused():
            nonlocal announced
            if announced:
                announced = False
                try:
                    self.bus.emit(Message(
                        "lumi.wake.paused", {}, request_context(mode_id, "lumi-stt")
                    ))
                except Exception:
                    logger.warning("Wake pause notification failed", exc_info=True)

        while not stop.is_set():
            if self._wake_paused():
                paused()
                stop.wait(0.1)
                continue

            try:
                config = self.config.load()
                if not config["enabled"]:
                    paused()
                    stop.wait(1)
                    continue

                alias = detect_wake(
                    provider, config, 20, stop,
                    ready=ready, paused=self._wake_paused,
                )
                if alias is None:
                    continue
            except (ResourceBusy, SpeechCancelled, STTCancelled):
                paused()
                stop.wait(0.1)
                continue
            except Exception:
                paused()
                logger.exception("Continuous wake detection failed")
                stop.wait(5)
                continue

            paused()
            with self.lock:
                if stop.is_set() or self._wake_paused_locked():
                    continue
                value = new_request_id()
                self.active = value
                self.cancelled.clear()

            try:
                self.emit("lumi.wake.detected", value, {"alias": alias, "continuous": True})
            except Exception:
                with self.lock:
                    self.active = None
                logger.exception("Wake notification failed")
                stop.wait(1)
                continue

            self._listen_after_wake(value, config["capture_seconds"], provider)

        paused()

    def listen_for_wake(self, value, seconds, config):
        provider = VoskModelProvider()
        handoff = False

        try:
            alias = detect_wake(
                provider, config, seconds, self.cancelled,
                ready=lambda: self.emit(
                    "lumi.wake.state", value,
                    {"state": "listening", "alias": config.get("wake_alias", DEFAULT_WAKE_ALIAS)},
                ),
            )

            if self.cancelled.is_set():
                raise STTCancelled("Escuta cancelada")

            if alias is None:
                self.emit("lumi.wake.state", value, {"state": "timeout"})
            else:
                self.emit("lumi.wake.detected", value, {"alias": alias})
                handoff = True
        except (SpeechCancelled, STTCancelled):
            self.emit("lumi.wake.state", value, {"state": "cancelled"})
        except Exception as exc:
            logger.exception("Wake detection failed")
            self.emit("lumi.wake.error", value, {"error": str(exc)})
        finally:
            if not handoff:
                with self.lock:
                    self.active = None

        if handoff:
            self._listen_after_wake(value, config["capture_seconds"], provider)

    def _listen_after_wake(self, value, seconds, provider):
        try:
            play_activation_beep(self.cancelled)
        except SpeechCancelled:
            self.cancelled.set()
        except Exception:
            logger.warning("Activation beep failed for request=%s", value, exc_info=True)
        else:
            logger.info("Activation beep played for request=%s", value)

        self.listen(value, seconds, model_provider=provider)

    def listen(self, value, seconds, *, model_provider=None):

        def notify(state):

            if self.cancelled.is_set():

                raise STTCancelled(
                    "Escuta cancelada"
                )

            self.state(value, state)

        try:

            if self.cancelled.is_set():
                raise STTCancelled("Escuta cancelada")

            engine_options = {}
            if model_provider is not None:
                engine_options["model_provider"] = model_provider

            result = self.manager.listen(
                seconds=seconds,
                notify=notify,
                request_id=value,
                **engine_options,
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

            if self.utterance_dispatch is not None:
                # The in-process dispatcher may explicitly release a guest turn.
                # All other outcomes keep potentially private text off the bus.
                release_to_ovos = self.utterance_dispatch(value, recognition, self.cancelled)
                if self.cancelled.is_set():
                    raise STTCancelled("Escuta cancelada")
                if release_to_ovos is not True:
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

            with self.lock:
                now = monotonic()
                self._expire_replies(now)
                self.pending_replies[value] = now + 300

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

            with self.lock:
                self.pending_replies.pop(value, None)

            if self.utterance_dispatch is None:
                logger.exception("Listening failed")
                error = str(exc)
            else:
                logger.warning("Listening or local dispatch failed")
                error = "Não foi possível concluir a escuta"

            self.emit("lumi.stt.error", value, {"error": error})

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
            if self.wake_session is not None:
                self.wake_session[1].set()
                self.wake_session = None
            self.cancelled.set()
            self.manager.cancel()
            workers = (self.worker, self.wake_worker)

        for worker in workers:
            if worker is not None:
                worker.join(timeout=10)

        return all(worker is None or not worker.is_alive() for worker in workers)
