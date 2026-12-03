import subprocess
from .audio_test_controller import AudioTestController
from .screens.audio_test import (
    TEST_INPUT, TEST_OUTPUT,
    TEST_ACTION, TEST_BACK
)

from .providers.audio import AudioProvider
from .components import contains
from .navigation import BACK
from .audio_selection_controller import (
    AudioSelectionController, SELECT_DEVICE
)


OUTPUT = (12, 72, 468, 126)
MICROPHONE = (12, 132, 468, 186)
VOICE = (12, 192, 468, 246)
STT = (12, 252, 468, 306)

MINUS = (20, 122, 90, 182)
PLUS = (390, 122, 460, 182)
TOGGLE = (12, 194, 468, 240)
AGC = (340, 250, 468, 294)


class AudioController:

    PAGES = (
        "audio",
        "audio_output",
        "audio_microphone",
        "audio_voice",
        "audio_select_input",
        "audio_select_output",
        "audio_test_input",
        "audio_test_output"
    )

    def __init__(self, navigation):

        self.navigation = navigation
        self.provider = AudioProvider()
        self.audio_test = AudioTestController()
        self.selection = AudioSelectionController(self)
        self.message = ""

    @property
    def page(self):
        return self.navigation.page

    def open(self, page):

        self.navigation.page = page
        self.message = ""

        return True

    def handle_touch(self, x, y):

        try:

            self.message = ""

            return self._handle_touch(x, y)

        except (
            OSError,
            ValueError,
            TypeError,
            subprocess.SubprocessError
        ) as exc:

            self.message = "Falha no controle ALSA"

            print(
                f"AUDIO: erro {exc}",
                flush=True
            )

            return True

    def _handle_touch(self, x, y):

        if self.page in (
            "audio_test_input",
            "audio_test_output"
        ):

            direction = (
                "input"
                if self.page == "audio_test_input"
                else "output"
            )

            if self.audio_test.busy:

                if (
                    contains(TEST_ACTION, x, y)
                    or contains(BACK, x, y)
                ):

                    self.audio_test.cancel()
                    return True

                return False

            if (
                contains(BACK, x, y)
                or contains(TEST_BACK, x, y)
            ):

                return self.open(
                    "audio_microphone"
                    if direction == "input"
                    else "audio_output"
                )

            if contains(TEST_ACTION, x, y):

                return self.audio_test.start(direction)

            return False

        if (
            self.page == "audio_output"
            and contains(TEST_OUTPUT, x, y)
        ):

            if self.audio_test.start("output"):
                return self.open("audio_test_output")

        if (
            self.page == "audio_microphone"
            and contains(TEST_INPUT, x, y)
        ):

            if self.audio_test.start("input"):
                return self.open("audio_test_input")


        if self.page in self.selection.PAGES:
            return self.selection.handle_touch(x, y)

        if self.page in ("audio_output", "audio_microphone"):
            if contains(SELECT_DEVICE, x, y):
                return self.selection.open(
                    "input" if self.page == "audio_microphone"
                    else "output"
                )


        if contains(BACK, x, y):

            return self.open(
                "settings"
                if self.page == "audio"
                else "audio"
            )

        if self.page == "audio":

            if contains(OUTPUT, x, y):
                return self.open("audio_output")

            if contains(MICROPHONE, x, y):
                return self.open("audio_microphone")

            if contains(VOICE, x, y):
                return self.open("audio_voice")

            if contains(STT, x, y):
                return self.open("audio_stt")

            return False

        if self.page == "audio_voice":
            return False

        output = self.page == "audio_output"

        data = (
            self.provider.output()
            if output
            else self.provider.microphone()
        )

        if not data["available"]:

            self.message = "Dispositivo indisponível"
            return True

        if (
            contains(MINUS, x, y)
            or contains(PLUS, x, y)
        ):

            if data["percent"] is None:
                return False

            delta = (
                -10 if contains(MINUS, x, y)
                else 10
            )

            value = max(
                0,
                min(100, data["percent"] + delta)
            )

            result = (
                self.provider.set_volume(value)
                if output
                else self.provider.set_gain(value)
            )

            print(
                f"AUDIO: {self.page} "
                f"{result['percent']}%",
                flush=True
            )

            return True

        if contains(TOGGLE, x, y):

            if data["enabled"] is None:
                return False

            enabled = not data["enabled"]

            result = (
                self.provider.set_output_enabled(
                    enabled
                )
                if output
                else self.provider.set_microphone_enabled(
                    enabled
                )
            )

            print(
                f"AUDIO: {self.page} "
                f"enabled={result['enabled']}",
                flush=True
            )

            return True

        if not output and contains(AGC, x, y):

            agc = self.provider.agc()

            if (
                not agc["available"]
                or agc["enabled"] is None
            ):
                return False

            result = self.provider.set_agc(
                not agc["enabled"]
            )

            print(
                f"AUDIO: AGC={result['enabled']}",
                flush=True
            )

            return True

        return False
