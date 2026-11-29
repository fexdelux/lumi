from stt.config import STTConfig

from .components import contains
from .navigation import BACK


ENABLED = (12, 74, 468, 120)
MINUS = (12, 184, 82, 236)
PLUS = (398, 184, 468, 236)
DIAGNOSTIC = (12, 246, 468, 290)


class STTController:

    PAGES = ("audio_stt",)

    def __init__(self, navigation, config=None):

        self.navigation = navigation
        self.config = config or STTConfig()
        self.message = ""

    def snapshot(self):
        return self.config.load()

    def handle_touch(self, x, y):

        if contains(BACK, x, y):

            self.navigation.page = "audio"
            self.message = ""
            return True

        try:

            data = self.snapshot()

            if contains(ENABLED, x, y):
                data["enabled"] = not data["enabled"]

            elif contains(DIAGNOSTIC, x, y):
                data["diagnostic_log"] = (
                    not data["diagnostic_log"]
                )

            elif contains(MINUS, x, y):

                data["capture_seconds"] = max(
                    6, data["capture_seconds"] - 2
                )

            elif contains(PLUS, x, y):

                data["capture_seconds"] = min(
                    30, data["capture_seconds"] + 2
                )

            else:
                return False

            self.config.save(data)
            self.message = "Preferencia salva"

            return True

        except (ValueError, OSError) as exc:

            self.message = "Falha na configuracao"
            print(f"STT CONFIG: {exc}", flush=True)

            return True
