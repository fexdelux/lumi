import json
import time

from pathlib import Path
from threading import Event

from .base import (
    STTEngine,
    STTError,
    STTCancelled,
    RecognitionResult,
)


class VoskEngine(STTEngine):

    name = "vosk"

    def __init__(
        self,
        model_path,
        sample_rate=16000,
        timeout=60,
    ):

        self.model_path = Path(model_path)
        self.sample_rate = sample_rate
        self.timeout = timeout
        self._model = None

    def available(self):

        if not self.model_path.is_dir():
            return False

        try:
            import vosk
            return True
        except (ImportError, OSError):
            return False

    def load(self):

        if self._model is not None:
            return

        if not self.available():
            raise STTError("Vosk ou modelo indisponivel")

        try:
            from vosk import Model, SetLogLevel

            SetLogLevel(-1)

            self._model = Model(str(self.model_path))

        except Exception as exc:
            raise STTError(
                f"Falha ao carregar Vosk: {exc}"
            ) from exc

    def recognize(self, pcm, cancel=None):

        cancel = cancel if cancel is not None else Event()

        if cancel.is_set():
            raise STTCancelled("Reconhecimento cancelado")

        if not isinstance(pcm, bytes) \
                or not pcm or len(pcm) % 2:
            raise STTError("Audio PCM invalido")

        if len(pcm) > self.sample_rate * 2 * 30:
            raise STTError("Audio excede limite de 30 segundos")

        return self.recognize_stream(
            (
                pcm[offset:offset + 4000]
                for offset in range(0, len(pcm), 4000)
            ),
            cancel=cancel,
        )

    def recognize_stream(self, blocks, cancel=None):

        cancel = cancel if cancel is not None else Event()

        if self._model is None:
            raise STTError("Modelo STT nao carregado")

        total_bytes = 0

        from vosk import KaldiRecognizer

        start = time.monotonic()

        segments = []
        words = []

        def check():

            if cancel.is_set():
                raise STTCancelled(
                    "Reconhecimento cancelado"
                )

            if time.monotonic() - start > self.timeout:
                raise STTError(
                    "Tempo limite de reconhecimento excedido"
                )

        def collect(raw):

            result = json.loads(raw)

            segments.append(result.get("text", ""))
            words.extend(result.get("result", []))

        try:

            recognizer = KaldiRecognizer(
                self._model,
                self.sample_rate,
            )

            recognizer.SetWords(True)

            for block in blocks:

                check()

                if not isinstance(block, bytes) \
                        or not block or len(block) % 2:
                    raise STTError("Bloco PCM invalido")

                total_bytes += len(block)

                if total_bytes > self.sample_rate * 2 * 30:
                    raise STTError("Limite PCM excedido")

                if recognizer.AcceptWaveform(block):
                    collect(recognizer.Result())

            check()

            collect(recognizer.FinalResult())

            check()

        except STTError:
            raise

        except Exception as exc:
            raise STTError(
                f"Falha no reconhecimento: {exc}"
            ) from exc

        confidence = (
            sum(w.get("conf", 0) for w in words) / len(words)
            if words else 0.0
        )

        return RecognitionResult(
            text=" ".join(s for s in segments if s).strip(),
            engine=self.name,
            confidence=confidence,
            audio_seconds=total_bytes / (2 * self.sample_rate),
            decode_seconds=time.monotonic() - start,
        )

    def close(self):

        self._model = None
