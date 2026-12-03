#!/usr/bin/env python3

import logging
import signal
import sys

from pathlib import Path
from threading import Event
from concurrent.futures import CancelledError

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message

from common.correlation import request_id
from common.feedback import feedback_text

from speech.manager import SpeechManager
from speech.process import SpeechCancelled
from speech.providers.base import SpeechError


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

logger = logging.getLogger("lumi.tts")


class SpeechService:

    def __init__(self):

        self.bus = MessageBusClient()
        self.shutdown = Event()
        self.playing = False

        self.manager = SpeechManager(
            notify=self.on_state
        )

    def emit(self, event, data=None, value=None):

        self.bus.emit(
            Message(
                event,
                data or {},
                {
                    "source": "lumi-tts",
                    **({"lumi_request_id": value} if value else {}),
                }
            )
        )

    def on_state(self, state):

        self.emit(
            "lumi.tts.state",
            {"state": state}
        )

        if state == "speaking":

            self.playing = True

            self.emit(
                "recognizer_loop:audio_output_start"
            )

        elif state == "idle" and self.playing:

            self.playing = False

            self.emit(
                "recognizer_loop:audio_output_end"
            )

    def on_speak(self, message):

        text = message.data.get("utterance")

        if not isinstance(text, str):
            return

        if not text.strip():
            return

        try:

            future = self.manager.speak(text)

            value = request_id(message)

            future.add_done_callback(
                lambda completed: self.on_completed(
                    completed, value
                )
            )

            logger.info("TTS request queued")

        except SpeechError as exc:

            logger.error("TTS request rejected: %s", exc)

            value = request_id(message)

            self.emit("lumi.tts.error", value=value)
            self.emit("lumi.display.error", value=value)

    def on_feedback(self, message):

        code = message.data.get("code")
        value = request_id(message)

        if not isinstance(code, str):
            return

        text = feedback_text(code)

        if not text:
            return

        try:

            future = self.manager.speak(text)

            future.add_done_callback(
                lambda completed: self.on_feedback_completed(
                    completed, value
                )
            )

            logger.info("TTS feedback queued: %s", code)

        except SpeechError as exc:

            logger.warning(
                "TTS feedback unavailable: %s", exc
            )

            self.emit(
                "lumi.tts.feedback.error",
                value=value,
            )

    def on_feedback_completed(self, future, value):

        try:

            result = future.result()

            self.emit(
                "lumi.tts.feedback.completed",
                result,
                value,
            )

            logger.info("TTS feedback completed: %s", result)

        except Exception:

            logger.warning("TTS feedback interrupted")

            self.emit(
                "lumi.tts.feedback.error",
                value=value,
            )

    def on_test(self, message):

        self.on_speak(
            Message(
                "speak",
                {
                    "utterance":
                        "Olá! Eu sou a Lumi. "
                        "Esta é a minha voz."
                }
            )
        )

    def on_completed(self, future, value=None):

        try:

            result = future.result()

            logger.info(
                "TTS completed: %s",
                result
            )

            self.emit(
                "lumi.tts.completed",
                result,
                value
            )

        except (SpeechCancelled, CancelledError):

            logger.info("TTS cancelled")

            self.emit(
                "lumi.tts.cancelled",
                value=value,
            )

        except Exception:

            logger.exception("TTS failed")

            self.emit("lumi.tts.error", value=value)
            self.emit("lumi.display.error", value=value)

    def on_stop(self, message):

        logger.info("TTS stop requested")

        self.manager.cancel()

    def stop(self, *args):

        self.shutdown.set()

    def run(self):

        signal.signal(signal.SIGTERM, self.stop)
        signal.signal(signal.SIGINT, self.stop)

        self.bus.on("speak", self.on_speak)
        self.bus.on("lumi.tts.feedback", self.on_feedback)
        self.bus.on("lumi.tts.test", self.on_test)

        self.bus.on(
            "mycroft.stop",
            self.on_stop
        )

        self.bus.on(
            "lumi.tts.stop",
            self.on_stop
        )

        try:

            self.bus.run_in_thread()

            if not self.bus.connected_event.wait(10):

                logger.error("MessageBus unavailable")

                return 1

            logger.info("LUMI Speech Service ready")

            self.shutdown.wait()

            return 0

        finally:

            closed = self.manager.close()

            self.bus.close()

            logger.info(
                "Speech Manager closed: %s",
                closed
            )


if __name__ == "__main__":

    sys.exit(SpeechService().run())
