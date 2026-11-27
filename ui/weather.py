from .weather_identity import same_location

import json
import math

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo


BASE = Path.home() / "lumi"

CACHE = BASE / "cache/weather.json"
CONFIG = BASE / "config/weather.json"


CONDITIONS = {
    0: ("Céu limpo", "clear"),
    1: ("Poucas nuvens", "partly"),
    2: ("Parc. nublado", "partly"),
    3: ("Nublado", "cloud"),
    45: ("Neblina", "fog"),
    48: ("Neblina gelada", "fog"),
    51: ("Garoa leve", "rain"),
    53: ("Garoa", "rain"),
    55: ("Garoa intensa", "rain"),
    56: ("Garoa gelada", "rain"),
    57: ("Garoa gelada", "rain"),
    61: ("Chuva leve", "rain"),
    63: ("Chuva moderada", "rain"),
    65: ("Chuva forte", "rain"),
    66: ("Chuva gelada", "rain"),
    67: ("Chuva gelada", "rain"),
    71: ("Neve leve", "snow"),
    73: ("Neve", "snow"),
    75: ("Neve intensa", "snow"),
    77: ("Grãos de neve", "snow"),
    80: ("Pancadas leves", "rain"),
    81: ("Pancadas", "rain"),
    82: ("Chuva intensa", "rain"),
    85: ("Pancadas de neve", "snow"),
    86: ("Pancadas de neve", "snow"),
    95: ("Tempestade", "storm"),
    96: ("Granizo", "storm"),
    99: ("Granizo forte", "storm")
}


def load_weather():

    try:

        config = json.loads(CONFIG.read_text())

        if not config.get("enabled", True):
            return None

        data = json.loads(CACHE.read_text())

        if not same_location(config, data):
            return None

        updated = datetime.fromisoformat(
            data["updated_at"]
        )

        timezone = ZoneInfo(config["timezone"])

        now = datetime.now(timezone)

        age = (now - updated).total_seconds()

        for key in (
            "temperature",
            "maximum",
            "minimum",
            "rain_probability"
        ):
            if not math.isfinite(float(data[key])):
                return None

        if not 0 <= data["rain_probability"] <= 100:
            return None

        data["stale"] = (
            age < 0 or
            age > config.get(
                "max_cache_age_hours", 2
            ) * 3600
        )

        data["daily_valid"] = (
            data["forecast_date"] ==
            now.date().isoformat()
        )

        condition, icon = CONDITIONS.get(
            data["weather_code"],
            ("Desconhecido", "unknown")
        )

        data["condition"] = condition
        data["icon"] = icon

        data["display_time"] = (
            datetime.fromisoformat(
                data["weather_time"]
            ).strftime("%H:%M")
        )

        return data

    except (
        OSError, ValueError, KeyError,
        TypeError, OverflowError
    ):
        return None
