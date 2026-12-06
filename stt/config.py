import json
import os
import tempfile
import re

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WAKE_ALIAS = "lume"
WAKE_ALIASES = {"lume": "Lumi", "luna": "Luna"}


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
        data.setdefault("diagnostic_log", False)
        data.setdefault("wake_enabled", False)
        data.setdefault("wake_alias", DEFAULT_WAKE_ALIAS)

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

        if type(data.get("diagnostic_log", False)) is not bool:
            raise ValueError("Diagnostico STT invalido")

        if type(data.get("wake_enabled", False)) is not bool:
            raise ValueError("Estado de ativacao por voz invalido")

        alias = data.get("wake_alias", DEFAULT_WAKE_ALIAS)
        if not isinstance(alias, str) or alias not in WAKE_ALIASES:
            raise ValueError("Palavra de ativacao invalida")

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


    def save(self, data):

        self.validate(data)

        self.path.parent.mkdir(
            parents=True, exist_ok=True
        )

        temporary = None

        try:

            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=".stt-",
                delete=False,
            ) as file:

                temporary = Path(file.name)

                json.dump(
                    data, file,
                    ensure_ascii=False,
                    indent=2,
                )

                file.write("\n")
                file.flush()
                os.fsync(file.fileno())

            temporary.chmod(0o600)
            os.replace(temporary, self.path)

        finally:

            if temporary is not None:
                temporary.unlink(missing_ok=True)
