import unittest

from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock, patch
from threading import Event

from ovos_bus_client.message import Message

from common.correlation import (
    new_request_id,
    request_context,
    request_id,
)

from stt.service import ListeningService


class ListeningServiceTests(unittest.TestCase):

    def setUp(self):

        self.bus = Mock()
        self.manager = Mock()
        self.service = ListeningService(
            self.bus, self.manager
        )

        self.addCleanup(self.service.close)

        self.service.config = Mock()

        self.config = {
            "enabled": True,
            "model": "vosk-model-small-pt-0.3",
            "capture_seconds": 14,
            "diagnostic_log": False,
        }

        self.service.config.load.return_value = self.config

        self.value = new_request_id()

        self.manager.listen.return_value = SimpleNamespace(
            recognition=SimpleNamespace(
                text="quem e voce",
                confidence=0.95,
                audio_seconds=4.2,
                decode_seconds=8.0,
            ),
            elapsed=12.0,
        )

    def message(self, event="lumi.stt.start",
                value=None, data=None):

        return Message(
            event,
            data or {},
            request_context(
                value or self.value,
                "test",
            ),
        )

    def emitted(self, event):

        return [
            call.args[0]
            for call in self.bus.emit.call_args_list
            if call.args[0].msg_type == event
        ]

    def wait_worker(self):

        self.assertIsNotNone(self.service.worker)
        self.service.worker.join(timeout=3)
        self.assertFalse(self.service.worker.is_alive())

    def test_configured_duration(self):

        self.service.on_start(self.message())
        self.wait_worker()

        self.assertEqual(
            self.manager.listen.call_args.kwargs["seconds"],
            14,
        )

    def test_success_and_correlation(self):

        self.service.on_start(self.message())
        self.wait_worker()

        completed = self.emitted("lumi.stt.completed")
        utterances = self.emitted("recognizer_loop:utterance")

        self.assertEqual(len(completed), 1)
        self.assertEqual(len(utterances), 1)

        self.assertEqual(
            request_id(completed[0]), self.value
        )

        self.assertEqual(
            request_id(utterances[0]), self.value
        )

        self.assertEqual(
            utterances[0].data["utterances"],
            ["quem e voce"],
        )

    def test_disabled(self):

        self.config["enabled"] = False
        self.service.on_start(self.message())

        self.manager.listen.assert_not_called()

        self.assertEqual(
            self.emitted("lumi.stt.error")[0].data["error"],
            "Reconhecimento desativado",
        )

    def test_invalid_duration(self):

        self.service.on_start(
            self.message(data={"seconds": 31})
        )

        self.manager.listen.assert_not_called()

        self.assertEqual(
            len(self.emitted("lumi.stt.error")), 1
        )

    def test_empty_transcription(self):

        self.manager.listen.return_value.recognition.text = ""

        self.service.on_start(self.message())
        self.wait_worker()

        self.assertEqual(
            self.emitted("lumi.stt.error")[0].data["error"],
            "Transcricao vazia",
        )

        self.assertFalse(
            self.emitted("recognizer_loop:utterance")
        )

    def test_private_logging(self):

        with self.assertLogs("lumi.stt", level="INFO") as logs:

            self.service.emit(
                "lumi.stt.completed",
                self.value,
                {"text": "frase_privada"},
            )

        self.assertNotIn(
            "frase_privada", " ".join(logs.output)
        )

        self.assertEqual(
            self.emitted("lumi.stt.completed")[0].data["text"],
            "frase_privada",
        )

    def test_diagnostic_logging(self):

        self.config["diagnostic_log"] = True

        with self.assertLogs("lumi.stt", level="INFO") as logs:

            self.service.emit(
                "lumi.stt.completed",
                self.value,
                {"text": "frase_diagnostico"},
            )

        self.assertIn(
            "frase_diagnostico", " ".join(logs.output)
        )

    def test_busy_and_cancel(self):

        entered = Event()
        release = Event()

        self.addCleanup(release.set)

        def listen(**kwargs):
            entered.set()
            release.wait(3)
            return self.manager.listen.return_value

        self.manager.listen.side_effect = listen

        self.service.on_start(self.message())
        self.assertTrue(entered.wait(2))

        other = new_request_id()

        self.service.on_start(
            self.message(value=other)
        )

        errors = self.emitted("lumi.stt.error")

        self.assertEqual(len(errors), 1)
        self.assertEqual(request_id(errors[0]), other)

        self.service.on_stop(
            self.message("lumi.stt.stop", value=other)
        )

        self.manager.cancel.assert_not_called()

        self.service.on_stop(
            self.message("lumi.stt.stop")
        )

        self.manager.cancel.assert_called_once()

        release.set()
        self.wait_worker()

        self.assertFalse(
            self.emitted("recognizer_loop:utterance")
        )

        self.assertTrue(
            any(
                msg.data.get("state") == "cancelled"
                for msg in self.emitted("lumi.stt.state")
            )
        )


    def wake_fakes(self):
        provider = self.enterContext(patch("stt.service.VoskModelProvider"))
        detector = self.enterContext(patch("stt.service.WakeWordDetector"))
        stream = self.enterContext(patch("stt.service.AudioStream"))
        locks = []

        @contextmanager
        def resource_lock(name, **options):
            locks.append(name)
            try:
                yield
            finally:
                self.assertEqual(locks.pop(), name)

        self.enterContext(patch("stt.service.resource_lock", resource_lock))
        stream.return_value.frames.return_value = (frame for frame in [bytes(640)])
        return provider.return_value, detector.return_value, stream.return_value, locks

    def test_wake_releases_capture_and_reuses_model_for_correlated_stt(self):
        provider, detector, stream, locks = self.wake_fakes()
        closed = Event()

        def frames():
            try:
                yield bytes(640)
            finally:
                closed.set()

        stream.frames.return_value = frames()
        detector.detect.return_value = (alias for alias in ["lume"])

        def listen(**kwargs):
            self.assertFalse(locks)
            self.assertTrue(closed.is_set())
            self.assertIs(kwargs["model_provider"], provider)
            self.assertEqual(kwargs["seconds"], 14)
            return self.manager.listen.return_value

        self.manager.listen.side_effect = listen
        self.service.on_wake_start(self.message("lumi.wake.start", data={"seconds": 6}))
        self.wait_worker()

        stream.frames.assert_called_once_with(6, self.service.cancelled.is_set)
        events = [call.args[0] for call in self.bus.emit.call_args_list]
        self.assertEqual(
            [event.msg_type for event in events],
            ["lumi.wake.state", "lumi.wake.detected", "lumi.stt.completed",
             "recognizer_loop:utterance", "lumi.stt.state"],
        )
        self.assertTrue(all(request_id(event) == self.value for event in events))

    def test_wake_timeout_releases_worker_without_stt(self):
        _, detector, _, locks = self.wake_fakes()
        detector.detect.return_value = (alias for alias in ())
        self.service.on_wake_start(self.message("lumi.wake.start"))
        self.wait_worker()

        self.assertEqual(self.emitted("lumi.wake.state")[-1].data["state"], "timeout")
        self.manager.listen.assert_not_called()
        self.assertIsNone(self.service.active)
        self.assertFalse(locks)

    def test_wake_busy_and_matching_stop(self):
        _, detector, _, locks = self.wake_fakes()
        entered = Event()
        release = Event()
        self.addCleanup(release.set)

        def detect(frames, cancelled):
            entered.set()
            release.wait(3)
            yield "lume"

        detector.detect.side_effect = detect
        self.service.on_wake_start(self.message("lumi.wake.start"))
        self.assertTrue(entered.wait(2))

        other = new_request_id()
        self.service.on_start(self.message(value=other))
        self.assertEqual(request_id(self.emitted("lumi.stt.error")[0]), other)
        self.service.on_stop(self.message("lumi.stt.stop", value=other))
        self.assertFalse(self.service.cancelled.is_set())
        self.service.on_stop(self.message("lumi.stt.stop"))
        release.set()
        self.wait_worker()

        self.assertEqual(self.emitted("lumi.wake.state")[-1].data["state"], "cancelled")
        self.assertFalse(self.emitted("lumi.wake.detected"))
        self.manager.listen.assert_not_called()
        self.assertFalse(locks)

    def test_wake_capture_failure_does_not_start_stt(self):
        _, _, stream, locks = self.wake_fakes()

        def frames():
            raise OSError("capture failed")
            yield

        stream.frames.return_value = frames()
        with self.assertLogs("lumi.stt", level="ERROR"):
            self.service.on_wake_start(self.message("lumi.wake.start"))
            self.wait_worker()

        self.assertEqual(self.emitted("lumi.wake.error")[0].data["error"], "capture failed")
        self.manager.listen.assert_not_called()
        self.assertFalse(locks)


if __name__ == "__main__":
    unittest.main()
