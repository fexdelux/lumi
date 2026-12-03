import unittest

from types import SimpleNamespace
from unittest.mock import Mock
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


if __name__ == "__main__":
    unittest.main()
