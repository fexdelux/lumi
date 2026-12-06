import json

from .providers.base import STTCancelled, STTError
from .vad import VoiceActivityDetector


class WakeWordDetector:
    """Detect an exact wake alias in a stream of 20 ms PCM frames."""

    def __init__(self, provider, model_path, alias="lume"):
        if not isinstance(alias, str) or not alias.strip() or "[unk]" in alias.split():
            raise STTError("Alias de ativacao invalido")

        self.provider = provider
        self.model_path = model_path
        self.alias = " ".join(alias.split())

    def detect(self, frames, cancelled):
        """Yield one alias per matching VAD segment without retaining audio."""
        self._check_cancelled(cancelled)
        model = self.provider.load(self.model_path)
        vad = VoiceActivityDetector(silence_frames=15)
        max_frames = 3000 // vad.FRAME_MS
        count = 0
        parts = []

        with self.provider.recognizer(
            model, vad.RATE, grammar=[self.alias, "[unk]"]
        ) as decoder:
            for frame in frames:
                self._check_cancelled(cancelled)
                blocks = vad.feed(frame)
                count += len(blocks)

                # Wait for the silence boundary after an overlong segment.
                if count <= max_frames:
                    for block in blocks:
                        if decoder.AcceptWaveform(block):
                            parts.append(self._text(decoder.Result()))

                if vad.finished:
                    detected = count <= max_frames and self._matches(decoder, parts)
                    decoder.Reset()
                    vad = VoiceActivityDetector(silence_frames=15)
                    count = 0
                    parts.clear()
                    self._check_cancelled(cancelled)
                    if detected:
                        yield self.alias

            self._check_cancelled(cancelled)
            if vad.started and count <= max_frames and self._matches(decoder, parts):
                self._check_cancelled(cancelled)
                yield self.alias

    def _matches(self, decoder, parts):
        parts.append(self._text(decoder.FinalResult()))
        return " ".join(filter(None, parts)) == self.alias

    @staticmethod
    def _text(raw):
        return json.loads(raw).get("text", "").strip()

    @staticmethod
    def _check_cancelled(cancelled):
        if cancelled():
            raise STTCancelled("Deteccao cancelada")
