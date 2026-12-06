import json

from contextlib import contextmanager
from pathlib import Path
from threading import Lock

from .base import STTError


class VoskModelProvider:
    """Keep one cached model for explicit sharing within a process."""

    def __init__(self):
        self._lock = Lock()
        self._path = None
        self._model = None

    @staticmethod
    def available(path):
        if not Path(path).is_dir():
            return False

        try:
            import vosk
            return True
        except (ImportError, OSError):
            return False

    def load(self, path):
        path = Path(path).resolve()
        with self._lock:
            if self._model is not None and self._path == path:
                return self._model

            if not self.available(path):
                raise STTError("Vosk ou modelo indisponivel")

            try:
                from vosk import Model, SetLogLevel

                SetLogLevel(-1)
                model = Model(str(path))
            except Exception as exc:
                raise STTError(f"Falha ao carregar Vosk: {exc}") from exc

            self._path = path
            self._model = model
            return model

    @staticmethod
    @contextmanager
    def recognizer(model, sample_rate, *, grammar=None):
        """Create a decoder and keep its acoustic model alive until exit."""
        try:
            from vosk import KaldiRecognizer

            if grammar is None:
                decoder = KaldiRecognizer(model, sample_rate)
            else:
                if (
                    not isinstance(grammar, (list, tuple))
                    or not grammar
                    or any(
                        not isinstance(phrase, str) or not phrase.strip()
                        for phrase in grammar
                    )
                ):
                    raise STTError("Gramatica Vosk invalida")

                phrases = [" ".join(phrase.split()) for phrase in grammar]
                for phrase in phrases:
                    for word in phrase.split():
                        if model.vosk_model_find_word(word) < 0:
                            raise STTError(f"Palavra fora do vocabulario Vosk: {word}")

                decoder = KaldiRecognizer(
                    model, sample_rate, json.dumps(phrases, ensure_ascii=False)
                )
        except STTError:
            raise
        except Exception as exc:
            raise STTError(f"Falha no reconhecimento: {exc}") from exc

        yield decoder
