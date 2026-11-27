from pathlib import Path
import re


class AudioDevices:

    def __init__(self, root="/proc/asound"):
        self.root = Path(root)

    def discover(self, direction):

        if direction not in ("capture", "playback"):
            raise ValueError("Invalid audio direction")

        devices = []

        try:
            lines = (self.root / "pcm").read_text().splitlines()
        except OSError:
            return devices

        for line in lines:

            match = re.match(r"^(\d+)-(\d+):", line)

            if not match:
                continue

            if not re.search(
                rf"\b{direction}\s+[1-9]\d*\b", line
            ):
                continue

            card = int(match.group(1))
            device = int(match.group(2))

            try:
                card_id = (
                    self.root / f"card{card}" / "id"
                ).read_text().strip()
            except OSError:
                continue

            devices.append({
                "card": card,
                "device": device,
                "id": card_id,
                "pcm": (
                    f"plughw:CARD={card_id},DEV={device}"
                ),
                "direction": direction
            })

        return devices

    def inputs(self):
        return self.discover("capture")

    def outputs(self):
        return self.discover("playback")

    def default_input(self):

        cards = sorted({
            item["id"] for item in self.inputs()
        })

        # Não escolher arbitrariamente quando
        # houver múltiplos microfones.
        return cards[0] if len(cards) == 1 else None
