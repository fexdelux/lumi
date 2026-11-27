import json
import os
import tempfile

from pathlib import Path
from datetime import datetime


BASE = Path.home() / "lumi"

CONFIG = BASE / "config/weather.json"
CACHE = BASE / "cache/weather.json"
REQUEST = BASE / "cache/weather.request"


class WeatherProvider:

    INTERVALS = (15, 30, 60)

    def load(self):

        data = json.loads(
            CONFIG.read_text(encoding="utf-8")
        )

        if not isinstance(data, dict):
            raise ValueError("Configuracao invalida")

        return data

    def save(self, data):

        temporary = None

        try:

            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=CONFIG.parent,
                delete=False
            ) as file:

                temporary = Path(file.name)

                json.dump(
                    data,
                    file,
                    indent=4,
                    ensure_ascii=False,
                    allow_nan=False
                )

                file.write("\n")

            os.replace(temporary, CONFIG)

        finally:

            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def set_enabled(self, enabled):

        data = self.load()
        enabled = bool(enabled)

        if data.get("enabled") == enabled:
            return False

        data["enabled"] = enabled

        self.save(data)

        if enabled:
            self.request_update()

        return True

    def toggle(self):

        data = self.load()

        return self.set_enabled(
            not data.get("enabled", True)
        )

    def set_interval(self, minutes):

        minutes = int(minutes)

        if minutes not in self.INTERVALS:
            raise ValueError("Intervalo invalido")

        data = self.load()

        if data.get("interval_minutes") == minutes:
            return False

        data["interval_minutes"] = minutes

        self.save(data)

        return True

    def set_city(self, city):

        data = self.load()

        if all((
            data.get("codigo_ibge") == city["codigo_ibge"],
            data.get("city") == city["nome"],
            data.get("uf") == city["uf"],
            data.get("latitude") == city["latitude"],
            data.get("longitude") == city["longitude"],
            data.get("timezone") == city["timezone"]
        )):
            return False

        data.update({
            "codigo_ibge": city["codigo_ibge"],
            "city": city["nome"],
            "uf": city["uf"],
            "latitude": city["latitude"],
            "longitude": city["longitude"],
            "timezone": city["timezone"]
        })

        self.save(data)

        if data.get("enabled", True):
            self.request_update()

        return True

    def request_update(self):

        if not self.load().get("enabled", True):
            return False

        REQUEST.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        REQUEST.touch()

        print(
            "WEATHER: atualizacao solicitada",
            flush=True
        )

        return True

    def snapshot(self):

        data = self.load()

        data["last_update"] = None

        try:

            cache = json.loads(
                CACHE.read_text(encoding="utf-8")
            )

            if (
                cache.get("city") == data["city"]
                and cache.get("timezone") ==
                    data["timezone"]
                and cache.get("latitude") ==
                    data["latitude"]
                and cache.get("longitude") ==
                    data["longitude"]
                and cache.get("codigo_ibge") ==
                    data.get("codigo_ibge")
            ):

                updated = datetime.fromisoformat(
                    cache["updated_at"]
                )

                data["last_update"] = (
                    updated.strftime("%d/%m %H:%M")
                )

        except (
            OSError, ValueError,
            KeyError, TypeError
        ):
            pass

        return data
