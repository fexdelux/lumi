from .audio_devices import AudioDevices
from .audio_config import AudioConfig


class AudioSelector:

    def __init__(self, devices=None, config=None):

        self.devices = devices or AudioDevices()
        self.config = config or AudioConfig()

    def available(self, direction):

        if direction == "input":
            return self.devices.inputs()

        if direction == "output":
            return self.devices.outputs()

        raise ValueError("Direcao invalida")

    def resolve(self, direction):

        preference = self.config.get(direction)
        devices = self.available(direction)

        if preference["mode"] == "manual":

            for item in devices:

                if (
                    item["id"] == preference["card"]
                    and item["device"] == preference["device"]
                ):
                    return item

            # Nao substituir o dispositivo escolhido.
            return None

        if len(devices) == 1:
            return devices[0]

        # Mais de um dispositivo exige selecao.
        return None

    def select(self, direction, card=None, device=None):

        devices = self.available(direction)

        if card is not None:

            if not any(
                item["id"] == card
                and item["device"] == device
                for item in devices
            ):
                raise ValueError(
                    "Dispositivo nao encontrado"
                )

        return self.config.select(
            direction, card, device
        )

    def snapshot(self):

        return {
            direction: {
                "preference": self.config.get(direction),
                "selected": self.resolve(direction),
                "available": self.available(direction)
            }
            for direction in ("input", "output")
        }
