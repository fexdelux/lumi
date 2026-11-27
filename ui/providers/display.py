import json
import os

from pathlib import Path
from PIL import ImageEnhance


CONFIG = Path.home() / "lumi/config/display.json"


class DisplayProvider:

    MIN_BRIGHTNESS = 20
    MAX_BRIGHTNESS = 100
    DEFAULT_BRIGHTNESS = 100

    def __init__(self):

        self.brightness = self.DEFAULT_BRIGHTNESS
        self.load()

    def load(self):

        try:

            data = json.loads(
                CONFIG.read_text(encoding="utf-8")
            )

            value = int(
                data.get("brightness", 100)
            )

            self.brightness = max(
                self.MIN_BRIGHTNESS,
                min(self.MAX_BRIGHTNESS, value)
            )

        except (OSError, ValueError, TypeError):

            self.brightness = (
                self.DEFAULT_BRIGHTNESS
            )

    def save(self):

        temporary = CONFIG.with_suffix(".tmp")

        temporary.write_text(
            json.dumps(
                {"brightness": self.brightness},
                indent=4
            ) + "\n",
            encoding="utf-8"
        )

        os.replace(temporary, CONFIG)

    def set_brightness(self, value):

        value = max(
            self.MIN_BRIGHTNESS,
            min(self.MAX_BRIGHTNESS, int(value))
        )

        if value == self.brightness:
            return False

        previous = self.brightness
        self.brightness = value

        try:
            self.save()

        except OSError:

            self.brightness = previous
            raise

        print(
            f"DISPLAY: luminosidade {value}%",
            flush=True
        )

        return True

    def increase(self):
        return self.set_brightness(
            self.brightness + 10
        )

    def decrease(self):
        return self.set_brightness(
            self.brightness - 10
        )

    def reset(self):
        return self.set_brightness(100)

    def apply(self, image):

        if self.brightness == 100:
            return image

        return ImageEnhance.Brightness(
            image
        ).enhance(
            self.brightness / 100
        )
