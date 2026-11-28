from abc import ABC, abstractmethod
from pathlib import Path


class SpeechError(RuntimeError):
    pass


class SpeechEngine(ABC):

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def command(
        self,
        output: Path
    ) -> list[str]:
        pass

    @abstractmethod
    def available(self) -> bool:
        pass
