import sqlite3

from PIL import ImageDraw

from .renderer import render
from .processing import ProcessingStatus
from .navigation import Navigation, BACK
from .weather_controller import WeatherController
from .audio_controller import AudioController
from .voice_controller import VoiceController
from .stt_controller import STTController
from .screens.stt import render_stt
from .screens.voice import render_voice
from .skills_controller import SkillsController
from .screens.skills import render_skills
from .screens.audio import render_audio
from .screens.weather import render_weather
from .icons import draw_gear
from .theme import font
from .memory_controller import ENTRY as MEMORY_ENTRY, MemoryController
from .screens.memory import render_memory

MIC_BUTTON = (342, 4, 394, 58)
from .components import button, contains

from .screens.settings import render_settings

from .screens.system import (
    render_system,
    REBOOT_BUTTON,
    SHUTDOWN_BUTTON
)

from .screens.power import (
    render_power,
    CANCEL_BUTTON,
    CONFIRM_BUTTON
)

from .providers.power import PowerProvider
from .providers.display import DisplayProvider
from .providers.network import NetworkProvider

from .screens.network import (
    render_network,
    DETAILS_BUTTON, WIFI_BUTTON
)

from .screens.display import (
    render_display,
    MINUS_BUTTON,
    PLUS_BUTTON,
    RESET_BUTTON
)


class UIController:
    memory = None

    def __init__(self, memory_profiles=None):

        self.navigation = Navigation()
        self.weather = WeatherController(self.navigation)
        self.audio = AudioController(self.navigation)
        self.voice = VoiceController(self.navigation)
        self.stt = STTController(self.navigation)
        self.skills = SkillsController(self.navigation)
        self.power = PowerProvider()
        self.display = DisplayProvider()
        self.network = NetworkProvider()
        self.network_message = ""

        self.processing = ProcessingStatus()
        self.pending_power = None
        self.revision = 0
        self.wake_label = None
        self.memory = MemoryController(memory_profiles) if memory_profiles else None

    @property
    def page(self):
        return self.navigation.page

    def handle_touch(self, x, y, state):

        if state != "aguardando":
            return False

        if self.memory and (
            self.page == "memory"
            or (self.page == "settings" and contains(MEMORY_ENTRY, x, y))
        ):
            try:
                if self.page == "settings":
                    self.memory.open()
                    self.navigation.page = "memory"
                elif contains(BACK, x, y):
                    if not self.memory.back():
                        self.navigation.page = "settings"
                else:
                    self.memory.touch(x, y)
            except (OSError, sqlite3.Error):
                self._disable_memory()
            self.revision += 1
            return True

        if self.pending_power:

            if contains(CANCEL_BUTTON, x, y):

                self.pending_power = None
                self.revision += 1

                print(
                    "POWER: cancelado",
                    flush=True
                )

                return True

            if contains(CONFIRM_BUTTON, x, y):

                action = self.pending_power
                self.pending_power = None
                self.revision += 1

                try:

                    result = self.power.execute(action)

                    print(
                        f"POWER: {action} {result}",
                        flush=True
                    )

                except Exception as exc:

                    print(
                        f"POWER: erro {exc}",
                        flush=True
                    )

                return True

            return False

        if self.page == "system":

            if contains(REBOOT_BUTTON, x, y):

                self.pending_power = "reboot"
                self.revision += 1
                return True

            if contains(SHUTDOWN_BUTTON, x, y):

                self.pending_power = "shutdown"
                self.revision += 1
                return True

        if self.page in self.skills.PAGES:

            changed = self.skills.handle_touch(x, y)

            if changed:
                self.revision += 1

            return changed

        if self.page in self.stt.PAGES:
            changed = self.stt.handle_touch(x, y)
            if changed:
                self.revision += 1
            return changed

        if self.page in self.voice.PAGES:

            changed = self.voice.handle_touch(x, y)

            if changed:
                self.revision += 1

            return changed

        if self.page in self.audio.PAGES:

            changed = self.audio.handle_touch(x, y)

            if changed:
                self.revision += 1

            return changed

        if self.page in self.weather.PAGES:

            changed = self.weather.handle_touch(x, y)

            if changed:
                self.revision += 1

            return changed

        if self.page == "network_details":

            if contains(BACK, x, y):
                self.navigation.page = "network"
                return True

            return False

        if self.page == "network":

            if contains(WIFI_BUTTON, x, y):
                enabled = self.network.wifi_enabled()
                if enabled is None:
                    self.network_message = "Wi-Fi indisponível"
                elif self.network.set_wifi_enabled(not enabled):
                    self.network_message = ""
                else:
                    self.network_message = "Não foi possível alterar o Wi-Fi"
                self.revision += 1
                return True

            if contains(DETAILS_BUTTON, x, y):
                self.navigation.page = "network_details"
                return True

        if self.page == "display":

            try:

                changed = False

                if contains(MINUS_BUTTON, x, y):
                    changed = self.display.decrease()

                elif contains(PLUS_BUTTON, x, y):
                    changed = self.display.increase()

                elif contains(RESET_BUTTON, x, y):
                    changed = self.display.reset()

                if changed:
                    self.revision += 1
                    return True

            except OSError as exc:

                print(
                    f"DISPLAY: erro ao salvar {exc}",
                    flush=True
                )

                return False

        return self.navigation.handle_touch(x, y)

    def stt_enabled(self):

        try:
            return self.stt.snapshot()["enabled"]
        except (OSError, ValueError):
            return False

    def render(self, state):

        if state != "aguardando":

            if self.memory and self.page == "memory":
                try:
                    self.memory.reset()
                except (OSError, sqlite3.Error):
                    self._disable_memory()
                self.navigation.page = "settings"

            if self.pending_power:
                self.pending_power = None
                self.revision += 1

            return render(
                state,
                processing=self.processing.snapshot()
            )

        if self.pending_power:

            return render_power(
                self.pending_power
            )

        if self.page == "home":

            image = render("aguardando")

            canvas = ImageDraw.Draw(image)

            canvas.rectangle(
                (400, 0, 479, 65),
                fill="#101e30"
            )

            draw_gear(
                canvas, 444, 30, "#e2e8f0"
            )

            enabled = self.stt_enabled()

            canvas.rounded_rectangle(
                MIC_BUTTON,
                radius=12,
                fill="#136c40" if enabled else "#475569"
            )

            mic_x = (MIC_BUTTON[0] + MIC_BUTTON[2]) // 2
            canvas.rounded_rectangle(
                (mic_x - 7, 12, mic_x + 7, 33),
                radius=7,
                outline="#ffffff",
                width=2
            )

            canvas.arc(
                (mic_x - 12, 20, mic_x + 12, 41),
                0, 180,
                fill="#ffffff",
                width=2
            )

            canvas.line(
                (mic_x, 41, mic_x, 47),
                fill="#ffffff",
                width=2
            )

            canvas.line(
                (mic_x - 8, 47, mic_x + 8, 47),
                fill="#ffffff",
                width=2
            )

            if self.wake_label and enabled:
                canvas.text(
                    (24, 51), f"Diga {self.wake_label}",
                    font=font(14, True), fill="#61e0bd", anchor="lm"
                )

            return image

        if self.page in self.skills.PAGES:
            return render_skills(self.skills)

        if self.page in self.stt.PAGES:
            return render_stt(self.stt)

        if self.page in self.voice.PAGES:
            return render_voice(self.voice)

        if self.page in self.audio.PAGES:
            return render_audio(self.audio)

        if self.page in self.weather.PAGES:
            return render_weather(self.weather)

        if self.page == "network":
            return render_network(self.network, message=self.network_message)

        if self.page == "network_details":
            return render_network(self.network, details=True)

        if self.page == "display":
            return render_display(self.display)

        if self.page == "system":
            return render_system()

        if self.memory and self.page == "memory":
            try:
                self.memory.refresh()
                return render_memory(self.memory)
            except (OSError, sqlite3.Error):
                self._disable_memory()

        image = render_settings(self.page)
        if self.memory and self.page == "settings":
            button(ImageDraw.Draw(image), MEMORY_ENTRY, "Perfis e memória", size=15)
        return image

    def _disable_memory(self):
        self.memory = None
        self.navigation.page = "settings"
        print("LCD: memória local indisponível", flush=True)

    def draw(self, fb, state):

        image = self.render(state)
        image = self.display.apply(image)
        fb.draw(image)
