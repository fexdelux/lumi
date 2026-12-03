from abc import ABC, abstractmethod
from dataclasses import dataclass


class STTError(RuntimeError):
    pass


class STTCancelled(STTError):
    pass


@dataclass(frozen=True)
class RecognitionResult:

    text: str
    engine: str
    confidence: float
    audio_seconds: float
    decode_seconds: float


class STTEngine(ABC):

    name = "unknown"

    @abstractmethod
    def available(self):
        pass

    @abstractmethod
    def load(self):
        pass

    @abstractmethod
    def recognize(self, pcm, cancel=None):
        pass

    @abstractmethod
    def close(self):
        pass
