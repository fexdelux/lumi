import os
import re
import subprocess


class AudioMixer:

    AGC_NAMES = (
        "auto gain control",
        "automatic gain control",
        "agc"
    )

    PREFERRED = {
        "pvolume": (
            "pcm", "master", "speaker", "headphone"
        ),
        "pswitch": (
            "pcm", "master", "speaker", "headphone"
        ),
        "cvolume": (
            "mic", "capture", "internal mic", "digital"
        ),
        "cswitch": (
            "mic", "capture", "internal mic"
        )
    }

    @staticmethod
    def command(card, *args):

        if not card:
            raise OSError("Dispositivo ALSA indisponivel")

        return subprocess.check_output(
            ["/usr/bin/amixer", "-c", card, *args],
            text=True,
            timeout=2,
            stderr=subprocess.PIPE,
            env={
                **os.environ,
                "LANG": "C",
                "LC_ALL": "C"
            }
        ).strip()

    @staticmethod
    def parse(content):

        controls = []
        current = None

        for line in content.splitlines():

            match = re.match(
                r"^Simple mixer control '(.*)',(\d+)$",
                line
            )

            if match:

                current = {
                    "name": match.group(1),
                    "index": int(match.group(2)),
                    "capabilities": [],
                    "content": []
                }

                controls.append(current)

            elif current is not None:

                line = line.strip()

                if line.startswith("Capabilities:"):
                    current["capabilities"] = (
                        line.split(":", 1)[1].split()
                    )

                current["content"].append(line)

        return controls

    def discover(self, card):

        try:
            return self.parse(
                self.command(card, "scontents")
            )

        except (OSError, subprocess.SubprocessError):
            return []

    def find(self, controls, capability):

        candidates = [
            item for item in controls
            if capability in item["capabilities"]
            and item["name"].lower() not in self.AGC_NAMES
        ]

        preferred = self.PREFERRED.get(capability, ())

        for name in preferred:

            for item in candidates:

                if item["name"].lower() == name:
                    return item

        # Evita selecionar controles ambiguos.
        return (
            candidates[0]
            if len(candidates) == 1
            else None
        )

    def find_agc(self, controls):

        for item in controls:

            if (
                item["name"].lower() in self.AGC_NAMES
                and (
                    "pswitch" in item["capabilities"]
                    or "cswitch" in item["capabilities"]
                )
            ):
                return item

        return None

    @staticmethod
    def state(control, direction=None):

        result = {
            "percent": None,
            "enabled": None,
            "db": None
        }

        if not control:
            return result

        for line in control["content"]:

            if direction and not re.search(
                rf":\s*{direction}\b", line
            ):
                continue

            percent = re.search(r"\[(\d+)%\]", line)
            switch = re.search(r"\[(on|off)\]", line)
            db = re.search(
                r"\[(-?\d+(?:\.\d+)?)dB\]", line
            )

            if percent and result["percent"] is None:
                result["percent"] = int(percent.group(1))

            if switch and result["enabled"] is None:
                result["enabled"] = switch.group(1) == "on"

            if db and result["db"] is None:
                result["db"] = float(db.group(1))

        return result

    def write(self, card, control, *args):

        if not control:
            raise OSError("Controle ALSA indisponivel")

        identifier = (
            f"{control['name']},{control['index']}"
        )

        return self.command(
            card, "sset", identifier, *args
        )
