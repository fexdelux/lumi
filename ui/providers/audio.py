import subprocess
import re
import os
from .audio_selector import AudioSelector


class AudioProvider:

    def __init__(self):
        self.selector = AudioSelector()

    def selected_card(self, direction):
        device = self.selector.resolve(direction)
        return device["id"] if device else None

    @property
    def INPUT_CARD(self):
        return self.selected_card("input")

    @property
    def OUTPUT_CARD(self):
        return self.selected_card("output")

    OUTPUT_CONTROL = "PCM"
    INPUT_CONTROL = "Mic"
    AGC_CONTROL = "Auto Gain Control"

    def command(self, card, *args):

        if not card:
            raise OSError(
                "Dispositivo ALSA indisponivel"
            )


        return subprocess.check_output(
            [
                "/usr/bin/amixer",
                "-c", card,
                *args
            ],
            text=True,
            timeout=2,
            stderr=subprocess.PIPE,
            env={
                **os.environ,
                "LANG": "C",
                "LC_ALL": "C"
            }
        ).strip()

    def read_control(self, card, control):

        try:

            result = self.command(
                card, "sget", control
            )

            percent = re.search(
                r"\[(\d+)%\]", result
            )

            switch = re.search(
                r"\[(on|off)\]", result
            )

            decibels = re.search(
                r"\[(-?\d+(?:\.\d+)?)dB\]",
                result
            )

            return {
                "available": True,
                "percent": (
                    int(percent.group(1))
                    if percent else None
                ),
                "enabled": (
                    switch.group(1) == "on"
                    if switch else None
                ),
                "db": (
                    float(decibels.group(1))
                    if decibels else None
                )
            }

        except (
            OSError,
            subprocess.SubprocessError
        ):

            return {
                "available": False,
                "percent": None,
                "enabled": None,
                "db": None
            }

    def output(self):

        return self.read_control(
            self.OUTPUT_CARD,
            self.OUTPUT_CONTROL
        )

    def microphone(self):

        return self.read_control(
            self.INPUT_CARD,
            self.INPUT_CONTROL
        )

    def agc(self):

        return self.read_control(
            self.INPUT_CARD,
            self.AGC_CONTROL
        )

    def set_volume(self, value):

        value = max(0, min(100, int(value)))

        self.command(
            self.OUTPUT_CARD,
            "sset",
            self.OUTPUT_CONTROL,
            f"{value}%"
        )

        return self.output()

    def set_output_enabled(self, enabled):

        self.command(
            self.OUTPUT_CARD,
            "sset",
            self.OUTPUT_CONTROL,
            "unmute" if enabled else "mute"
        )

        return self.output()

    def set_gain(self, value):

        value = max(0, min(100, int(value)))

        self.command(
            self.INPUT_CARD,
            "sset",
            self.INPUT_CONTROL,
            f"{value}%"
        )

        return self.microphone()

    def set_microphone_enabled(self, enabled):

        self.command(
            self.INPUT_CARD,
            "sset",
            self.INPUT_CONTROL,
            "cap" if enabled else "nocap"
        )

        return self.microphone()

    def set_agc(self, enabled):

        self.command(
            self.INPUT_CARD,
            "sset",
            self.AGC_CONTROL,
            "on" if enabled else "off"
        )

        return self.agc()

    def snapshot(self):

        return {
            "output": self.output(),
            "microphone": self.microphone(),
            "agc": self.agc()
        }
