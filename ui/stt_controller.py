from stt.config import STTConfig, WAKE_ALIASES

from .components import contains
from .navigation import BACK


ENABLED = (12, 66, 468, 101)
WAKE_ENABLED = (12, 105, 468, 142)
WAKE_ALIAS = (12, 148, 468, 185)
MINUS = (12, 192, 82, 237)
PLUS = (398, 192, 468, 237)
DIAGNOSTIC = (12, 244, 468, 282)


class STTController:

    PAGES = ("audio_stt",)

    def __init__(self, navigation, config=None, apply_wake=None):

        self.navigation = navigation
        self.config = config or STTConfig()
        self.message = ""
        self.apply_wake = apply_wake

    def snapshot(self):
        return self.config.load()

    def handle_touch(self, x, y):

        if contains(BACK, x, y):

            self.navigation.page = "audio"
            self.message = ""
            return True

        try:

            data = self.snapshot()
            update_wake = True

            if contains(ENABLED, x, y):
                data["enabled"] = not data["enabled"]

            elif contains(WAKE_ENABLED, x, y):
                data["wake_enabled"] = not data["wake_enabled"]

            elif contains(WAKE_ALIAS, x, y):
                aliases = tuple(WAKE_ALIASES)
                index = aliases.index(data["wake_alias"])
                data["wake_alias"] = aliases[(index + 1) % len(aliases)]

            elif contains(DIAGNOSTIC, x, y):
                update_wake = False
                data["diagnostic_log"] = (
                    not data["diagnostic_log"]
                )

            elif contains(MINUS, x, y):
                update_wake = False

                data["capture_seconds"] = max(
                    6, data["capture_seconds"] - 2
                )

            elif contains(PLUS, x, y):
                update_wake = False

                data["capture_seconds"] = min(
                    30, data["capture_seconds"] + 2
                )

            else:
                return False

            self.config.save(data)
            self.message = "Preferencia salva"
            if update_wake and self.apply_wake is not None:
                if not self.apply_wake():
                    self.message = "Salvo. Aplicacao no proximo inicio"

            return True

        except (ValueError, OSError) as exc:

            self.message = "Falha na configuracao"
            print(f"STT CONFIG: {exc}", flush=True)

            return True
