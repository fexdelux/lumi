import json
import os
import tempfile
import math
import re
from pathlib import Path

from .providers.base import SpeechError
from .providers.espeak import EspeakEngine
from .providers.piper import PiperEngine


ROOT = Path(__file__).resolve().parents[1]


class SpeechConfig:

    def __init__(self, path=None):

        self.path = Path(
            path or ROOT / "config/speech.json"
        )

    @staticmethod
    def validate(data):

        def require(condition, field):

            if not condition:
                raise SpeechError(
                    f"Configuracao invalida: {field}"
                )

        def number(value, minimum, maximum):

            return (
                type(value) in (int, float)
                and math.isfinite(value)
                and minimum <= value <= maximum
            )

        require(isinstance(data, dict), "root")
        require(type(data.get("version")) is int
                and data["version"] == 1, "version")

        require(type(data.get("enabled")) is bool,
                "enabled")

        require(data.get("engine") in ("piper", "espeak"),
                "engine")

        require(data.get("fallback") in ("espeak", None),
                "fallback")

        require(data.get("language") == "pt-BR",
                "language")

        for key in ("piper", "espeak", "cache"):
            require(isinstance(data.get(key), dict), key)

        piper = data["piper"]
        espeak = data["espeak"]
        cache = data["cache"]

        model = piper.get("model")

        require(
            isinstance(model, str)
            and re.fullmatch(r"[a-zA-Z0-9_-]+", model),
            "piper.model"
        )

        require(
            number(piper.get("length_scale"), 0.5, 2.0),
            "piper.length_scale"
        )

        require(number(piper.get("timeout"), 5, 180),
                "piper.timeout")

        voice = espeak.get("voice")

        require(
            isinstance(voice, str)
            and re.fullmatch(r"[a-zA-Z0-9_+-]+", voice),
            "espeak.voice"
        )

        for key, low, high in (
            ("speed", 80, 300),
            ("pitch", 0, 99),
            ("amplitude", 0, 200)
        ):
            require(
                type(espeak.get(key)) is int
                and low <= espeak[key] <= high,
                f"espeak.{key}"
            )

        require(number(espeak.get("timeout"), 1, 60),
                "espeak.timeout")

        require(type(cache.get("enabled")) is bool,
                "cache.enabled")

        require(
            type(cache.get("max_size_mb")) is int
            and 1 <= cache["max_size_mb"] <= 500,
            "cache.max_size_mb"
        )

        return data

    def load(self):

        try:

            with self.path.open(encoding="utf-8") as file:
                data = json.load(file)

        except (OSError, ValueError) as exc:

            raise SpeechError(
                f"Falha na configuracao TTS: {exc}"
            ) from exc

        return self.validate(data)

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
                prefix=".speech-",
                delete=False
            ) as file:

                temporary = Path(file.name)

                json.dump(
                    data,
                    file,
                    ensure_ascii=False,
                    indent=2
                )

                file.write("\n")
                file.flush()
                os.fsync(file.fileno())

            temporary.chmod(0o600)

            temporary.replace(self.path)

        finally:

            if temporary is not None:
                temporary.unlink(missing_ok=True)

        return data

    def engines(self, data=None):

        data = self.load() if data is None else self.validate(data)

        p = data["piper"]
        e = data["espeak"]

        return {
            "piper": PiperEngine(
                model=p["model"],
                length_scale=p["length_scale"],
                timeout=p["timeout"]
            ),
            "espeak": EspeakEngine(
                voice=e["voice"],
                speed=e["speed"],
                pitch=e["pitch"],
                amplitude=e["amplitude"],
                timeout=e["timeout"]
            )
        }
