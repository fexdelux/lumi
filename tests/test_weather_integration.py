import importlib.util
import io
import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from ui.providers import weather as provider_module
from ui.weather_guard import WeatherGuard


ROOT = Path(__file__).resolve().parents[1]

SPEC = importlib.util.spec_from_file_location(
    "lumi_weather",
    ROOT / "scripts/lumi-weather.py"
)

weather = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(weather)


class WeatherIntegrationTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.directory = Path(self.temp.name)

        self.config = self.directory / "config.json"
        self.cache = self.directory / "weather.json"
        self.request = self.directory / "weather.request"

        self.settings = {
            "enabled": True,
            "codigo_ibge": 5300108,
            "city": "Brasilia",
            "uf": "DF",
            "latitude": -15.7795,
            "longitude": -47.9297,
            "timezone": "America/Sao_Paulo",
            "interval_minutes": 30,
            "timeout": 10
        }

        self.config.write_text(
            json.dumps(self.settings)
        )

        self.request.touch()

        for module in (weather, provider_module):

            for name, path in (
                ("CONFIG", self.config),
                ("CACHE", self.cache),
                ("REQUEST", self.request)
            ):

                patcher = patch.object(
                    module, name, path
                )

                patcher.start()
                self.addCleanup(patcher.stop)

        self.response = {
            "current": {
                "temperature_2m": 25.0,
                "weather_code": 0,
                "is_day": 1,
                "time": "2026-11-27T12:00"
            },
            "daily": {
                "temperature_2m_max": [29.0],
                "temperature_2m_min": [19.0],
                "precipitation_probability_max": [20],
                "time": ["2026-11-27"]
            }
        }

    def http_response(self):

        return io.BytesIO(
            json.dumps(self.response).encode()
        )

    def successful_update(self):

        with patch.object(
            weather,
            "urlopen",
            return_value=self.http_response()
        ) as http:

            weather.update()
            http.assert_called_once()

    def expire_cooldown(self):

        guard = WeatherGuard(self.directory)

        with patch(
            "ui.weather_guard.monotonic",
            return_value=-1000
        ):
            guard.record_attempt()

    def test_successful_update(self):

        self.successful_update()

        data = json.loads(self.cache.read_text())

        self.assertEqual(data["temperature"], 25.0)
        self.assertEqual(data["city"], "Brasilia")
        self.assertEqual(data["rain_probability"], 20)

    def test_fresh_cache(self):

        self.successful_update()
        self.expire_cooldown()

        with patch.object(weather, "urlopen") as http:

            weather.update()
            http.assert_not_called()

    def test_disabled_weather(self):

        self.settings["enabled"] = False

        self.config.write_text(
            json.dumps(self.settings)
        )

        with patch.object(weather, "urlopen") as http:

            weather.update()
            http.assert_not_called()

        self.assertFalse(self.cache.exists())

    def test_global_cooldown(self):

        self.successful_update()

        with patch.object(
            weather,
            "request_token",
            return_value=-1
        ), patch.object(weather, "urlopen") as http:

            weather.update()
            http.assert_not_called()

    def test_concurrent_execution(self):

        guard = WeatherGuard(self.directory)

        with guard.acquire() as acquired:

            self.assertTrue(acquired)

            with patch.object(
                weather, "urlopen"
            ) as http:

                weather.update()
                http.assert_not_called()

    def test_failure_preserves_cache(self):

        self.successful_update()

        previous = self.cache.read_bytes()

        self.expire_cooldown()

        with patch.object(
            weather,
            "request_token",
            return_value=-1
        ), patch.object(
            weather,
            "urlopen",
            side_effect=URLError("Offline")
        ):

            with self.assertRaises(URLError):
                weather.update()

        self.assertEqual(
            self.cache.read_bytes(),
            previous
        )

    def test_failed_attempt_respects_cooldown(self):

        with patch.object(
            weather,
            "urlopen",
            side_effect=URLError("Offline")
        ) as http:

            with self.assertRaises(URLError):
                weather.update()

            weather.update()

            http.assert_called_once()

    def test_pending_request_after_cooldown(self):

        self.successful_update()

        with patch.object(
            weather,
            "request_token",
            return_value=-1
        ):

            with patch.object(
                weather, "urlopen"
            ) as http:

                weather.update()
                http.assert_not_called()

            self.expire_cooldown()
            self.successful_update()

        data = json.loads(self.cache.read_text())

        self.assertEqual(data["request_token"], -1)

    def test_invalid_response_preserves_cache(self):

        self.successful_update()

        previous = self.cache.read_bytes()

        self.expire_cooldown()

        with patch.object(
            weather,
            "request_token",
            return_value=-1
        ), patch.object(
            weather,
            "urlopen",
            return_value=io.BytesIO(b"invalid json")
        ):

            with self.assertRaises(ValueError):
                weather.update()

        self.assertEqual(
            self.cache.read_bytes(),
            previous
        )

    def test_city_change_during_request(self):

        self.successful_update()

        previous = self.cache.read_bytes()

        self.expire_cooldown()

        def changed_config(*args, **kwargs):

            self.settings.update({
                "codigo_ibge": 3550308,
                "city": "Sao Paulo",
                "uf": "SP",
                "latitude": -23.55,
                "longitude": -46.63
            })

            self.config.write_text(
                json.dumps(self.settings)
            )

            return self.http_response()

        with patch.object(
            weather,
            "request_token",
            return_value=-1
        ), patch.object(
            weather,
            "urlopen",
            side_effect=changed_config
        ):

            weather.update()

        self.assertEqual(
            self.cache.read_bytes(),
            previous
        )

    def test_duplicate_city(self):

        provider = provider_module.WeatherProvider()

        previous = self.request.stat().st_mtime_ns

        city = {
            "codigo_ibge": 5300108,
            "nome": "Brasilia",
            "uf": "DF",
            "latitude": -15.7795,
            "longitude": -47.9297,
            "timezone": "America/Sao_Paulo"
        }

        self.assertFalse(provider.set_city(city))

        self.assertEqual(
            self.request.stat().st_mtime_ns,
            previous
        )


if __name__ == "__main__":
    unittest.main()
