from pathlib import Path
import json
import os
import re
import tempfile
from copy import deepcopy


class AudioConfig:

    DEFAULT = {
        "version": 1,
        "input": {
            "backend": "alsa",
            "mode": "auto",
            "card": None,
            "device": None
        },
        "output": {
            "backend": "alsa",
            "mode": "manual",
            "card": "Headphones",
            "device": 0
        },
        "bluetooth": {
            "enabled": False
        }
    }

    def __init__(self, path=None):

        self.path = Path(path) if path else (
            Path(__file__).resolve().parents[2]
            / "config/audio.json"
        )

    def load(self):

        if not self.path.exists():
            return deepcopy(self.DEFAULT)

        with self.path.open(encoding="utf-8") as file:
            data = json.load(file)

        self.validate(data)

        return data

    def validate(self, data):

        if not isinstance(data, dict):
            raise ValueError("Configuracao invalida")

        if data.get("version") != 1:
            raise ValueError("Versao invalida")

        for direction in ("input", "output"):

            item = data.get(direction)

            if not isinstance(item, dict):
                raise ValueError("Direcao invalida")

            if item.get("backend") != "alsa":
                raise ValueError("Backend invalido")

            mode = item.get("mode")

            if mode not in ("auto", "manual"):
                raise ValueError("Modo invalido")

            card = item.get("card")
            device = item.get("device")

            if mode == "manual":

                if not isinstance(card, str) or not card:
                    raise ValueError("Card invalido")

                if type(device) is not int or device < 0:
                    raise ValueError("Device invalido")

            elif card is not None or device is not None:
                raise ValueError("Modo automatico invalido")

        bluetooth = data.get("bluetooth")

        if not isinstance(bluetooth, dict):
            raise ValueError("Bluetooth invalido")

        if type(bluetooth.get("enabled")) is not bool:
            raise ValueError("Estado Bluetooth invalido")

        if bluetooth["enabled"]:
            pcm = bluetooth.get("pcm")
            address = bluetooth.get("address")
            if not isinstance(pcm, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", pcm):
                raise ValueError("Nome do PCM Bluetooth invalido")
            if pcm == "default":
                raise ValueError("Informe um PCM Bluetooth dedicado")
            if not isinstance(address, str) or not re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", address):
                raise ValueError("Endereco Bluetooth invalido")

        attempts = bluetooth.get("reconnect_attempts", 2)
        if type(attempts) is not int or not 0 <= attempts <= 3:
            raise ValueError("Informe de 0 a 3 tentativas Bluetooth")
        if type(bluetooth.get("fallback_to_alsa", False)) is not bool:
            raise ValueError("Fallback ALSA invalido")
        tail_ms = bluetooth.get("tail_ms", 300)
        if type(tail_ms) is not int or not 0 <= tail_ms <= 1000:
            raise ValueError("Informe de 0 a 1000 ms para o final do audio Bluetooth")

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
                delete=False
            ) as file:

                temporary = file.name

                json.dump(
                    data, file,
                    indent=2,
                    ensure_ascii=False
                )

                file.write("\n")
                file.flush()

                os.fsync(file.fileno())

            os.replace(temporary, self.path)

        finally:

            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    def get(self, direction):

        if direction not in ("input", "output"):
            raise ValueError("Direcao invalida")

        return self.load()[direction]

    def select(self, direction, card=None, device=None):

        if direction not in ("input", "output"):
            raise ValueError("Direcao invalida")

        data = self.load()

        data[direction] = {
            "backend": "alsa",
            "mode": "auto" if card is None else "manual",
            "card": card,
            "device": device
        }

        self.save(data)

        return data[direction]
