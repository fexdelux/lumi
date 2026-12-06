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

MIC_BUTTON = (160, 4, 320, 58)
from .components import contains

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

from .screens.network import (
    render_network,
    DETAILS_BUTTON
)

from .screens.display import (
    render_display,
    MINUS_BUTTON,
    PLUS_BUTTON,
    RESET_BUTTON
)


class UIController:

    def __init__(self):

        self.navigation = Navigation()
        self.weather = WeatherController(self.navigation)
        self.audio = AudioController(self.navigation)
        self.voice = VoiceController(self.navigation)
        self.stt = STTController(self.navigation)
        self.skills = SkillsController(self.navigation)
        self.power = PowerProvider()
        self.display = DisplayProvider()

        self.processing = ProcessingStatus()
        self.pending_power = None
        self.revision = 0
        self.wake_label = None

    @property
    def page(self):
        return self.navigation.page

    def handle_touch(self, x, y, state):

        if state != "aguardando":
            return False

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

            canvas.rounded_rectangle(
                (178, 12, 192, 33),
                radius=7,
                outline="#ffffff",
                width=2
            )

            canvas.arc(
                (173, 20, 197, 41),
                0, 180,
                fill="#ffffff",
                width=2
            )

            canvas.line(
                (185, 41, 185, 47),
                fill="#ffffff",
                width=2
            )

            canvas.line(
                (177, 47, 193, 47),
                fill="#ffffff",
                width=2
            )

            canvas.text(
                (250, 31),
                "Falar" if enabled else "Inativo",
                font=font(22, True),
                fill="#ffffff",
                anchor="mm"
            )

            if self.wake_label and enabled:
                canvas.text(
                    (360, 31), f"Diga {self.wake_label}",
                    font=font(13, True), fill="#61e0bd", anchor="mm"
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
            return render_network()

        if self.page == "network_details":
            return render_network(details=True)

        if self.page == "display":
            return render_display(self.display)

        if self.page == "system":
            return render_system()

        return render_settings(self.page)

    def draw(self, fb, state):

        image = self.render(state)
        image = self.display.apply(image)
        fb.draw(image)
