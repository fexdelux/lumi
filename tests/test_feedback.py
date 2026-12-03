import unittest

from common.feedback import (
    feedback_text,
    stt_feedback,
)


class FeedbackTests(unittest.TestCase):

    def test_empty_transcription(self):

        self.assertEqual(
            stt_feedback("Transcricao vazia"),
            "not_understood",
        )

    def test_disabled(self):

        self.assertEqual(
            stt_feedback("Reconhecimento desativado"),
            "stt_disabled",
        )

    def test_busy(self):

        self.assertEqual(
            stt_feedback("Escuta indisponivel"),
            "stt_busy",
        )

    def test_microphone_error(self):

        self.assertEqual(
            stt_feedback("Microfone indisponivel"),
            "microphone_error",
        )

    def test_unknown_error(self):

        self.assertEqual(
            stt_feedback("Erro inesperado"),
            "processing_error",
        )

    def test_unknown_code(self):

        self.assertIsNone(feedback_text("invalid"))

    def test_feedback_phrase(self):

        self.assertEqual(
            feedback_text("not_understood"),
            "Desculpe, não entendi. Pode repetir?",
        )


if __name__ == "__main__":
    unittest.main()
