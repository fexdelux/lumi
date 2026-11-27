from .audio_selector import AudioSelector
from .audio_mixer import AudioMixer


class AudioProvider:

    def __init__(self):

        self.selector = AudioSelector()
        self.mixer = AudioMixer()

    def selected_card(self, direction):

        device = self.selector.resolve(direction)

        return device["id"] if device else None

    @property
    def INPUT_CARD(self):
        return self.selected_card("input")

    @property
    def OUTPUT_CARD(self):
        return self.selected_card("output")

    @staticmethod
    def unavailable():

        return {
            "available": False,
            "percent": None,
            "enabled": None,
            "db": None
        }

    def read_direction(self, direction):

        card = self.selected_card(direction)

        if not card:
            return self.unavailable()

        controls = self.mixer.discover(card)

        output = direction == "output"

        volume = self.mixer.find(
            controls,
            "pvolume" if output else "cvolume"
        )

        switch = self.mixer.find(
            controls,
            "pswitch" if output else "cswitch"
        )

        channel = "Playback" if output else "Capture"

        volume_state = self.mixer.state(
            volume, channel
        )

        switch_state = self.mixer.state(
            switch, channel
        )

        return {
            "available": True,
            "percent": volume_state["percent"],
            "enabled": switch_state["enabled"],
            "db": volume_state["db"]
        }

    def output(self):
        return self.read_direction("output")

    def microphone(self):
        return self.read_direction("input")

    def agc(self):

        card = self.INPUT_CARD

        if not card:
            return self.unavailable()

        controls = self.mixer.discover(card)

        control = self.mixer.find_agc(controls)

        if not control:
            return self.unavailable()

        return {
            "available": True,
            **self.mixer.state(control)
        }

    def write_direction(
        self, direction, capability, *args
    ):

        card = self.selected_card(direction)

        if not card:
            raise OSError("Dispositivo indisponivel")

        controls = self.mixer.discover(card)

        control = self.mixer.find(
            controls, capability
        )

        self.mixer.write(
            card, control, *args
        )

        return self.read_direction(direction)

    def set_volume(self, value):

        value = max(0, min(100, int(value)))

        return self.write_direction(
            "output", "pvolume",
            "playback", f"{value}%"
        )

    def set_output_enabled(self, enabled):

        return self.write_direction(
            "output", "pswitch",
            "playback",
            "unmute" if enabled else "mute"
        )

    def set_gain(self, value):

        value = max(0, min(100, int(value)))

        return self.write_direction(
            "input", "cvolume",
            "capture", f"{value}%"
        )

    def set_microphone_enabled(self, enabled):

        return self.write_direction(
            "input", "cswitch",
            "capture",
            "cap" if enabled else "nocap"
        )

    def set_agc(self, enabled):

        card = self.INPUT_CARD

        if not card:
            raise OSError("Microfone indisponivel")

        controls = self.mixer.discover(card)

        control = self.mixer.find_agc(controls)

        self.mixer.write(
            card, control,
            "on" if enabled else "off"
        )

        return self.agc()

    def snapshot(self):

        return {
            "output": self.output(),
            "microphone": self.microphone(),
            "agc": self.agc()
        }
