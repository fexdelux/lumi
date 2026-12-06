from pathlib import Path

from .config import STTConfig
from .providers.base import STTError
from .providers.vosk import VoskEngine


ROOT = Path(__file__).resolve().parents[1]


def create_engine(config=None, *, model_provider=None):

    data = (
        STTConfig().load()
        if config is None
        else config
    )

    STTConfig.validate(data)

    if not data["enabled"]:
        raise STTError("STT desabilitado")

    return VoskEngine(
        model_path=ROOT / "models/stt" / data["model"],
        sample_rate=data["sample_rate"],
        timeout=data["max_decode_seconds"],
        model_provider=model_provider,
    )
