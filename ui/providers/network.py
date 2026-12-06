import subprocess
import re

from pathlib import Path


class NetworkProvider:

    def command(self, *args):

        try:
            return subprocess.check_output(
                ["/usr/bin/nmcli", "-t", *args],
                text=True,
                timeout=2,
                stderr=subprocess.DEVNULL,
                env={
                    "LANG": "C",
                    "LC_ALL": "C"
                }
            ).strip()

        except (OSError, subprocess.SubprocessError):
            return None

    def wifi_enabled(self):
        return {"enabled": True, "disabled": False}.get(
            self.command("radio", "wifi")
        )

    def set_wifi_enabled(self, enabled):
        action = "on" if enabled else "off"
        return self.command("--wait", "2", "radio", "wifi", action) is not None

    def read_sysfs(self, interface, field):

        try:
            return Path(
                f"/sys/class/net/{interface}/{field}"
            ).read_text().strip()

        except OSError:
            return None

    def snapshot(self):

        wifi_enabled = self.wifi_enabled()
        result = self.command(
            "--escape", "no",
            "-f",
            "GENERAL.STATE,IP4.ADDRESS,"
            "IP4.GATEWAY,IP4.DNS",
            "device", "show", "wlan0"
        )

        fields = {}

        for line in (result or "").splitlines():

            key, separator, value = line.partition(":")

            if separator:
                fields[key] = value.strip()

        state = fields.get("GENERAL.STATE", "")

        connected = state.split(" ", 1)[0] == "100"

        ssid = None
        signal = None

        if connected:

            wifi = self.command(
                "--escape", "no",
                "-f", "IN-USE,SSID,SIGNAL",
                "device", "wifi", "list",
                "--rescan", "no",
                "ifname", "wlan0"
            )

            for line in (wifi or "").splitlines():

                if not line.startswith("*:"):
                    continue

                try:

                    ssid, raw_signal = (
                        line[2:].rsplit(":", 1)
                    )

                    signal = max(
                        0, min(100, int(raw_signal))
                    )

                except ValueError:
                    pass

                break

        dns = []

        for key, value in fields.items():

            if re.fullmatch(r"IP4\.DNS\[\d+\]", key):
                dns.append(value)

        ethernet = self.read_sysfs(
            "eth0", "operstate"
        )

        return {
            "interface": "wlan0",
            "available": result is not None,
            "wifi_enabled": wifi_enabled,
            "connected": connected,
            "ssid": ssid,
            "signal": signal,
            "ipv4": fields.get("IP4.ADDRESS[1]"),
            "gateway": fields.get("IP4.GATEWAY"),
            "dns": dns,
            "mac": self.read_sysfs(
                "wlan0", "address"
            ),
            "ethernet": ethernet
        }
