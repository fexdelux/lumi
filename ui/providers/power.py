import os
import subprocess


class PowerProvider:

    METHODS = {
        "reboot": "Reboot",
        "shutdown": "PowerOff"
    }

    def __init__(self):

        self.enabled = (
            os.environ.get(
                "LUMI_POWER_ENABLED", "0"
            ) == "1"
        )

    def execute(self, action):

        if action not in self.METHODS:
            raise ValueError("Acao invalida")

        if not self.enabled:

            print(
                f"POWER: SIMULACAO {action}",
                flush=True
            )

            return "simulated"

        method = self.METHODS[action]

        subprocess.run(
            [
                "/usr/bin/busctl",
                "--system",
                "--timeout=5s",
                "call",
                "org.freedesktop.login1",
                "/org/freedesktop/login1",
                "org.freedesktop.login1.Manager",
                method,
                "b",
                "false"
            ],
            check=True,
            timeout=7,
            capture_output=True,
            text=True
        )

        return "requested"
