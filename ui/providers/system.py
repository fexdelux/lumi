import subprocess

from pathlib import Path


class SystemProvider:

    def __init__(self):
        self.previous_cpu = None

    def cpu(self):

        values = list(map(
            int,
            Path("/proc/stat").read_text()
            .splitlines()[0].split()[1:9]
        ))

        idle = values[3] + values[4]
        total = sum(values)

        previous = self.previous_cpu
        self.previous_cpu = (total, idle)

        if previous is None:
            return None

        total_delta = total - previous[0]
        idle_delta = idle - previous[1]

        if total_delta <= 0:
            return None

        usage = 100 * (
            1 - idle_delta / total_delta
        )

        return round(max(0, min(100, usage)))

    def memory(self):

        values = {}

        for line in Path(
            "/proc/meminfo"
        ).read_text().splitlines():

            key, value = line.split(":", 1)

            values[key] = int(
                value.strip().split()[0]
            )

        total = values["MemTotal"]
        available = values["MemAvailable"]
        used = total - available

        return {
            "total": round(total / 1024),
            "used": round(used / 1024),
            "available": round(available / 1024),
            "percent": round(100 * used / total)
        }

    def temperature(self):

        try:

            value = Path(
                "/sys/class/thermal/thermal_zone0/temp"
            ).read_text()

            return int(value) / 1000

        except (OSError, ValueError):
            return None

    def uptime(self):

        seconds = int(float(
            Path("/proc/uptime")
            .read_text().split()[0]
        ))

        days, seconds = divmod(seconds, 86400)
        hours, seconds = divmod(seconds, 3600)
        minutes = seconds // 60

        if days:
            return f"{days}d {hours}h {minutes}min"

        return f"{hours}h {minutes:02d}min"

    def power(self):

        try:

            result = subprocess.check_output(
                ["/usr/bin/vcgencmd", "get_throttled"],
                text=True,
                timeout=1
            )

            flags = int(
                result.strip().split("=")[1],
                16
            )

            return {
                "raw": hex(flags),
                "undervoltage": bool(flags & 0x1),
                "throttled": bool(flags & 0x4),
                "undervoltage_history": bool(
                    flags & 0x10000
                ),
                "throttled_history": bool(
                    flags & 0x40000
                )
            }

        except (
            OSError, ValueError, IndexError,
            subprocess.SubprocessError
        ):
            return None

    def snapshot(self):

        return {
            "cpu": self.cpu(),
            "memory": self.memory(),
            "temperature": self.temperature(),
            "uptime": self.uptime(),
            "power": self.power()
        }
