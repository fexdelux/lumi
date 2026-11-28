from speech.config import SpeechConfig
from speech.cache_admin import CacheAdmin
from speech.providers.base import SpeechError

from .components import contains
from .navigation import BACK


ENABLED = (12, 74, 468, 116)
ENGINE = (12, 122, 468, 164)
MINUS = (12, 172, 78, 216)
PLUS = (402, 172, 468, 216)
FALLBACK = (12, 224, 468, 264)

TOOLS = (12, 272, 468, 310)

TEST_VOICE = (12, 74, 468, 128)
CACHE_TOGGLE = (12, 138, 468, 180)
CACHE_CLEAR = (12, 248, 468, 288)

PIPER = (12, 82, 468, 170)
ESPEAK = (12, 182, 468, 270)


class VoiceController:

    PAGES = (
        "audio_voice",
        "audio_voice_engine",
        "audio_voice_tools"
    )

    def __init__(self, navigation, config=None):

        self.navigation = navigation
        self.config = config or SpeechConfig()
        self.message = ""
        self.cache = CacheAdmin()
        self.request_test = None
        self.confirm_clear = False

    @property
    def page(self):
        return self.navigation.page

    def snapshot(self):
        return self.config.load()

    def open(self, page):

        self.navigation.page = page
        self.message = ""
        self.confirm_clear = False

        return True

    def handle_touch(self, x, y):

        self.message = ""

        if contains(BACK, x, y):

            return self.open(
                "audio_voice"
                if self.page in ("audio_voice_engine", "audio_voice_tools")
                else "audio"
            )

        try:

            data = self.snapshot()

            if self.page == "audio_voice_tools":

                if contains(TEST_VOICE, x, y):

                    self.confirm_clear = False

                    if not data["enabled"]:
                        self.message = "Ative a síntese de voz"
                        return True

                    if self.request_test is None:
                        self.message = "Serviço TTS indisponível"
                        return True

                    self.request_test()
                    self.message = "Teste solicitado"
                    return True

                if contains(CACHE_TOGGLE, x, y):

                    self.confirm_clear = False

                    data["cache"]["enabled"] = (
                        not data["cache"]["enabled"]
                    )

                    self.config.save(data)
                    self.message = "Preferência salva"
                    return True

                if contains(CACHE_CLEAR, x, y):

                    if not self.confirm_clear:

                        self.confirm_clear = True
                        self.message = "Toque novamente para confirmar"
                        return True

                    self.confirm_clear = False

                    removed = self.cache.clear()

                    self.message = f"{removed} áudios removidos"
                    return True

                self.confirm_clear = False
                return False

            if (
                self.page == "audio_voice"
                and contains(TOOLS, x, y)
            ):
                return self.open("audio_voice_tools")

            if self.page == "audio_voice_engine":

                selected = None

                if contains(PIPER, x, y):
                    selected = "piper"

                elif contains(ESPEAK, x, y):
                    selected = "espeak"

                if selected is None:
                    return False

                engine = self.config.engines(data)[selected]

                if not engine.available():

                    self.message = "Motor indisponível"

                    return True

                data["engine"] = selected

                self.config.save(data)

                return self.open("audio_voice")

            if contains(ENABLED, x, y):

                data["enabled"] = not data["enabled"]

            elif contains(ENGINE, x, y):

                return self.open("audio_voice_engine")

            elif contains(FALLBACK, x, y):

                if data["engine"] != "piper":
                    return False

                data["fallback"] = (
                    None if data["fallback"] else "espeak"
                )

            elif (
                contains(MINUS, x, y)
                or contains(PLUS, x, y)
            ):

                delta = (
                    -1 if contains(MINUS, x, y) else 1
                )

                if data["engine"] == "piper":

                    current = data["piper"]["length_scale"]

                    data["piper"]["length_scale"] = round(
                        max(0.8, min(1.2, current - delta * 0.1)),
                        2
                    )

                else:

                    current = data["espeak"]["speed"]

                    data["espeak"]["speed"] = max(
                        80, min(300, current + delta * 10)
                    )

            else:
                return False

            self.config.save(data)

            self.message = "Preferência salva"

            return True

        except (OSError, ValueError, SpeechError) as exc:

            self.message = (
                "TTS ocupado, tente novamente"
                if str(exc) == "TTS ocupado"
                else "Falha na configuração"
            )

            print(f"TTS CONFIG: {exc}", flush=True)

            return True
