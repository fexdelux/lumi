#!/usr/bin/env python3

import json
import os
import sys

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlencode
from urllib.request import urlopen


BASE = Path.home() / "lumi"

CONFIG = BASE / "config/weather.json"
CACHE = BASE / "cache/weather.json"

REQUEST = BASE / "cache/weather.request"

sys.path.insert(0, str(BASE))

from ui.weather_identity import same_location
from ui.weather_guard import WeatherGuard

API = "https://api.open-meteo.com/v1/forecast"


def request_token():

    try:
        return REQUEST.stat().st_mtime_ns

    except FileNotFoundError:
        return None


def needs_update(config, token):

    try:

        cache = json.loads(CACHE.read_text())

        if not same_location(config, cache):
            return True

        if token is not None:
            if cache.get("request_token") != token:
                return True

        updated = datetime.fromisoformat(
            cache["updated_at"]
        )

        now = datetime.now(
            ZoneInfo(config["timezone"])
        )

        age = (now - updated).total_seconds()

        interval = config.get(
            "interval_minutes", 30
        )

        if interval not in (15, 30, 60):
            interval = 30

        return age < 0 or age >= interval * 60

    except (
        OSError, ValueError, TypeError,
        KeyError, AttributeError
    ):
        return True


def update():

    guard = WeatherGuard(CACHE.parent)

    with guard.acquire() as acquired:

        if not acquired:
            print("LUMI Weather: outra execucao ativa.")
            return

        update_locked(guard)


def update_locked(guard):

    token = request_token()

    config = json.loads(CONFIG.read_text())

    if not config.get("enabled", True):
        print("LUMI Weather desabilitado.")
        return

    if not needs_update(config, token):

        print(
            "LUMI Weather: cache dentro do intervalo.",
            flush=True
        )

        return

    remaining = guard.remaining()

    if remaining > 0:

        print(
            f"LUMI Weather: cooldown global "
            f"{remaining:.1f}s.",
            flush=True
        )

        return

    params = {
        "latitude": config["latitude"],
        "longitude": config["longitude"],
        "timezone": config["timezone"],
        "current": (
            "temperature_2m,weather_code,is_day"
        ),
        "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_probability_max"
        ),
        "forecast_days": 1
    }

    url = f"{API}?{urlencode(params)}"

    guard.record_attempt()

    with urlopen(
        url,
        timeout=config.get("timeout", 10)
    ) as response:

        data = json.load(response)

    current = data["current"]
    daily = data["daily"]

    timezone = ZoneInfo(config["timezone"])

    weather = {
        "provider": "Open-Meteo",
        "codigo_ibge": config["codigo_ibge"],
        "uf": config["uf"],
        "latitude": config["latitude"],
        "longitude": config["longitude"],
        "request_token": token,
        "city": config["city"],
        "timezone": config["timezone"],
        "temperature": float(
            current["temperature_2m"]
        ),
        "weather_code": int(
            current["weather_code"]
        ),
        "is_day": bool(current["is_day"]),
        "maximum": float(
            daily["temperature_2m_max"][0]
        ),
        "minimum": float(
            daily["temperature_2m_min"][0]
        ),
        "rain_probability": int(
            daily["precipitation_probability_max"][0]
        ),
        "forecast_date": daily["time"][0],
        "weather_time": current["time"],
        "updated_at": datetime.now(timezone).isoformat()
    }

    CACHE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary = CACHE.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            weather,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    latest = json.loads(CONFIG.read_text())

    if (
        not latest.get("enabled", True)
        or not same_location(config, latest)
    ):

        temporary.unlink(missing_ok=True)

        print(
            "LUMI Weather: configuracao alterada.",
            flush=True
        )

        return

    # Substituicao atomica do cache.
    os.replace(temporary, CACHE)

    print(
        f"LUMI Weather: {weather['city']} | "
        f"{weather['temperature']} C | "
        f"WMO {weather['weather_code']}",
        flush=True
    )


if __name__ == "__main__":

    try:
        update()

    except Exception as exc:
        print(
            f"LUMI Weather: {exc}",
            file=sys.stderr
        )

        print(
            "Ultimo cache preservado.",
            file=sys.stderr
        )

        sys.exit(1)
