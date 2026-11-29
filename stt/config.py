import json
import re

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class STTConfig:

    def __init__(self, path=None):

        self.path = (
            Path(path) if path
            else ROOT / "config/stt.json"
        )

    def load(self):

        path = self.path

        if not path.exists():
            path = ROOT / "config/stt.example.json"

        with path.open(encoding="utf-8") as file:
            data = json.load(file)

        self.validate(data)

        return data

    @staticmethod
    def validate(data):

        if not isinstance(data, dict):
            raise ValueError("Configuracao STT invalida")

        if type(data.get("version")) is not int \
                or data["version"] != 1:
            raise ValueError("Versao STT invalida")

        if type(data.get("enabled")) is not bool:
            raise ValueError("Estado STT invalido")

        if data.get("engine") != "vosk":
            raise ValueError("Motor STT invalido")

        if data.get("language") != "pt-BR":
            raise ValueError("Idioma STT invalido")

        model = data.get("model")

        if not isinstance(model, str) or not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", model
        ):
            raise ValueError("Modelo STT invalido")

        for name, minimum, maximum in (
            ("capture_seconds", 1, 30),
            ("max_decode_seconds", 5, 180),
        ):
            value = data.get(name)

            if type(value) is not int \
                    or not minimum <= value <= maximum:
                raise ValueError(f"Parametro invalido: {name}")

        if data.get("sample_rate") != 16000:
            raise ValueError("Sample rate invalido")
