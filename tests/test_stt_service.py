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

from speech.process import SpeechCancelled
from speech.providers.base import SpeechError
from stt.service import ListeningService


class ListeningServiceTests(unittest.TestCase):

    def setUp(self):

        self.bus = Mock()
        self.manager = Mock()
        self.service = ListeningService(
            self.bus, self.manager
        )

        self.beep = self.enterContext(patch("stt.service.play_activation_beep"))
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

    def test_manual_stt_does_not_play_activation_beep(self):
        self.service.on_start(self.message())
        self.wait_worker()
        self.beep.assert_not_called()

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
        detector = self.enterContext(patch("stt.wake_capture.WakeWordDetector"))
        stream = self.enterContext(patch("stt.wake_capture.AudioStream"))
        locks = []

        @contextmanager
        def resource_lock(name, **options):
            locks.append(name)
            try:
                yield
            finally:
                self.assertEqual(locks.pop(), name)

        self.enterContext(patch("stt.wake_capture.resource_lock", resource_lock))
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
            self.beep.assert_called_once_with(self.service.cancelled)
            self.assertIs(kwargs["model_provider"], provider)
            self.assertEqual(kwargs["seconds"], 14)
            return self.manager.listen.return_value

        def play_beep(cancel):
            self.assertFalse(locks)
            self.assertTrue(closed.is_set())

        self.beep.side_effect = play_beep
        self.manager.listen.side_effect = listen
        self.service.on_wake_start(self.message("lumi.wake.start", data={"seconds": 6}))
        self.wait_worker()

        stream.frames.assert_called_once()
        seconds, cancelled = stream.frames.call_args.args
        self.assertEqual(seconds, 6)
        self.assertFalse(cancelled())
        self.service.cancelled.set()
        self.assertTrue(cancelled())
        events = [call.args[0] for call in self.bus.emit.call_args_list]
        self.assertEqual(
            [event.msg_type for event in events],
            ["lumi.wake.state", "lumi.wake.detected", "lumi.stt.completed",
             "recognizer_loop:utterance", "lumi.stt.state"],
        )
        self.assertTrue(all(request_id(event) == self.value for event in events))

    def test_activation_beep_failure_preserves_stt(self):
        _, detector, _, _ = self.wake_fakes()
        detector.detect.return_value = (alias for alias in ["lume"])
        self.beep.side_effect = SpeechError("Saida indisponivel")
        with self.assertLogs("lumi.stt", level="WARNING"):
            self.service.on_wake_start(self.message("lumi.wake.start"))
            self.wait_worker()
        self.assertEqual(len(self.emitted("lumi.stt.completed")), 1)
        self.assertFalse(self.emitted("lumi.stt.error"))

    def test_cancelled_beep_does_not_start_stt(self):
        _, detector, _, _ = self.wake_fakes()
        detector.detect.return_value = (alias for alias in ["lume"])
        self.beep.side_effect = SpeechCancelled("Operacao cancelada")
        self.service.on_wake_start(self.message("lumi.wake.start"))
        self.wait_worker()
        self.manager.listen.assert_not_called()
        self.assertEqual(
            [event.data["state"] for event in self.emitted("lumi.stt.state")],
            ["cancelled", "idle"],
        )
        self.assertIsNone(self.service.active)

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


    def test_continuous_wake_rearms_after_correlated_reply(self):
        detect = self.enterContext(patch("stt.service.detect_wake"))
        first = Event()
        again = Event()

        def scan(provider, config, seconds, stopped, *, ready, paused):
            self.assertFalse(paused())
            if not first.is_set():
                first.set()
                return "lume"
            again.set()
            stopped.wait(2)
            return None

        detect.side_effect = scan
        self.service.on_wake_enable(self.message("lumi.wake.enable"))
        self.assertTrue(first.wait(2))
        worker = self.service.wake_worker
        self.service.on_wake_enable(self.message("lumi.wake.enable"))
        self.assertIs(self.service.wake_worker, worker)
        detected = []
        for _ in range(100):
            detected = self.emitted("lumi.wake.detected")
            if detected and self.emitted("recognizer_loop:utterance"):
                break
            Event().wait(0.01)
        self.assertTrue(detected)
        value = request_id(detected[0])
        self.assertNotEqual(value, self.value)
        self.assertTrue(detected[0].data["continuous"])
        self.service.on_reply_finished(self.message("lumi.tts.completed"))
        self.assertFalse(again.wait(0.15))
        self.service.on_reply_finished(self.message("lumi.tts.completed", value=value))
        self.assertTrue(again.wait(2))
        self.service.on_wake_disable(self.message("lumi.wake.disable"))
        worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(self.manager.listen.call_count, 1)
        self.beep.assert_called_once_with(self.service.cancelled)
        self.assertIs(detect.call_args.args[0], self.manager.listen.call_args.kwargs["model_provider"])

    def test_push_to_talk_preempts_continuous_capture(self):
        detect = self.enterContext(patch("stt.service.detect_wake"))
        entered = Event()
        released = Event()

        def scan(provider, config, seconds, stopped, *, ready, paused):
            entered.set()
            while not paused() and not stopped.wait(0.01):
                pass
            released.set()
            return None

        def listen(**kwargs):
            self.assertTrue(released.wait(2))
            return self.manager.listen.return_value

        detect.side_effect = scan
        self.manager.listen.side_effect = listen
        self.service.on_wake_enable(self.message("lumi.wake.enable"))
        self.assertTrue(entered.wait(2))
        self.service.on_start(self.message())
        self.wait_worker()
        self.assertFalse(self.emitted("lumi.stt.error"))
        self.assertTrue(released.is_set())
        self.assertEqual(self.manager.listen.call_args.kwargs["request_id"], self.value)

    def test_tts_blocks_continuous_capture_until_idle(self):
        detect = self.enterContext(patch("stt.service.detect_wake"))
        resumed = Event()

        def scan(provider, config, seconds, stopped, *, ready, paused):
            resumed.set()
            stopped.wait(2)
            return None

        detect.side_effect = scan
        self.service.on_tts_state(self.message("lumi.tts.state", data={"state": "processing"}))
        self.service.on_wake_enable(self.message("lumi.wake.enable"))
        self.assertFalse(resumed.wait(0.15))
        self.service.on_tts_state(self.message("lumi.tts.state", data={"state": "idle"}))
        self.assertTrue(resumed.wait(2))


    def test_saved_wake_preference_starts_and_reload_switches_alias(self):
        detect = self.enterContext(patch("stt.service.detect_wake"))
        original_entered = Event()
        new_entered = Event()

        def scan(provider, config, seconds, stopped, *, ready, paused):
            ready()
            if config["wake_alias"] == "lume":
                original_entered.set()
            else:
                new_entered.set()
            stopped.wait(2)
            return None

        detect.side_effect = scan
        self.config.update(wake_enabled=True, wake_alias="lume")
        self.service.load_wake_preferences()
        self.assertTrue(original_entered.wait(2))
        worker = self.service.wake_worker

        self.service.config.load.return_value = dict(self.config, wake_alias="luna")
        self.service.on_wake_reload(self.message("lumi.wake.reload"))
        self.assertTrue(new_entered.wait(2))
        self.assertIs(self.service.wake_worker, worker)
        self.assertEqual(
            [event.data["alias"] for event in self.emitted("lumi.wake.ready")],
            ["lume", "luna"],
        )
        self.assertEqual(len(self.emitted("lumi.wake.paused")), 1)

        self.service.config.load.return_value = dict(self.config, enabled=False)
        self.service.on_wake_reload(self.message("lumi.wake.reload"))
        worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertFalse(self.emitted("lumi.wake.mode")[-1].data["enabled"])

    def test_local_dispatch_blocks_public_events_for_private_turn(self):
        dispatch = Mock(return_value=False)
        self.service.utterance_dispatch = dispatch
        self.service.listen(self.value, 14)
        dispatch.assert_called_once_with(
            self.value, self.manager.listen.return_value.recognition, self.service.cancelled
        )
        self.assertEqual(self.emitted("lumi.stt.completed"), [])
        self.assertEqual(self.emitted("recognizer_loop:utterance"), [])

    def test_local_dispatch_can_release_guest_turn(self):
        self.service.utterance_dispatch = Mock(return_value=True)
        self.service.listen(self.value, 14)
        guest, = self.emitted("recognizer_loop:utterance")
        self.assertEqual(request_id(guest), self.value)
        self.assertEqual(guest.data["utterances"], ["quem e voce"])

    def test_local_dispatch_error_is_redacted(self):
        self.service.utterance_dispatch = Mock(side_effect=RuntimeError("private test fixture"))
        with self.assertLogs("lumi.stt", level="WARNING") as logs:
            self.service.listen(self.value, 14)
        self.assertNotIn("private test fixture", "\n".join(logs.output))
        self.assertEqual(self.emitted("recognizer_loop:utterance"), [])
        error, = self.emitted("lumi.stt.error")
        self.assertNotIn("private test fixture", str(error.data))


if __name__ == "__main__":
    unittest.main()
