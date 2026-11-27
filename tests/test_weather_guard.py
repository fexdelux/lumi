import json
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from ui.weather_guard import WeatherGuard


class WeatherGuardTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.guard = WeatherGuard(self.directory)

    def tearDown(self):
        self.temp.cleanup()

    def test_initial_state(self):
        self.assertEqual(self.guard.remaining(), 0)

    def test_acquire(self):
        with self.guard.acquire() as acquired:
            self.assertTrue(acquired)

    def test_concurrent_lock(self):
        other = WeatherGuard(self.directory)

        with self.guard.acquire() as acquired:
            self.assertTrue(acquired)

            with other.acquire() as second:
                self.assertFalse(second)

    def test_cross_process_lock(self):
        source = """
import sys
from ui.weather_guard import WeatherGuard

with WeatherGuard(sys.argv[1]).acquire() as acquired:
    sys.exit(0 if acquired else 2)
"""
        with self.guard.acquire() as acquired:
            self.assertTrue(acquired)

            result = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    source,
                    str(self.directory)
                ],
                timeout=5
            )

            self.assertEqual(result.returncode, 2)

    def test_lock_release(self):
        with self.guard.acquire() as acquired:
            self.assertTrue(acquired)

        with self.guard.acquire() as acquired:
            self.assertTrue(acquired)

    def test_lock_release_after_exception(self):
        with self.assertRaises(RuntimeError):
            with self.guard.acquire():
                raise RuntimeError("Simulated failure")

        with self.guard.acquire() as acquired:
            self.assertTrue(acquired)

    def test_cooldown(self):
        with patch(
            "ui.weather_guard.monotonic",
            return_value=100
        ):
            self.guard.record_attempt()
            self.assertEqual(self.guard.remaining(), 60)

    def test_partial_cooldown(self):
        with patch(
            "ui.weather_guard.monotonic",
            return_value=100
        ):
            self.guard.record_attempt()

        with patch(
            "ui.weather_guard.monotonic",
            return_value=125
        ):
            self.assertEqual(self.guard.remaining(), 35)

    def test_expired_cooldown(self):
        with patch(
            "ui.weather_guard.monotonic",
            return_value=100
        ):
            self.guard.record_attempt()

        with patch(
            "ui.weather_guard.monotonic",
            return_value=161
        ):
            self.assertEqual(self.guard.remaining(), 0)

    def test_persistent_state(self):
        with patch(
            "ui.weather_guard.monotonic",
            return_value=100
        ):
            self.guard.record_attempt()

            other = WeatherGuard(self.directory)

            self.assertEqual(other.remaining(), 60)

    def test_corrupted_state(self):
        self.guard.state.write_text("{invalid")
        self.assertEqual(self.guard.remaining(), 0)

    def test_missing_attempt(self):
        self.guard.state.write_text(json.dumps({
            "boot_id": self.guard.boot_id()
        }))
        self.assertEqual(self.guard.remaining(), 0)

    def test_future_attempt(self):
        self.guard.state.write_text(json.dumps({
            "boot_id": self.guard.boot_id(),
            "attempt": 200
        }))

        with patch(
            "ui.weather_guard.monotonic",
            return_value=100
        ):
            self.assertEqual(self.guard.remaining(), 0)

    def test_nonfinite_attempt(self):
        self.guard.state.write_text(json.dumps({
            "boot_id": self.guard.boot_id(),
            "attempt": "NaN"
        }))
        self.assertEqual(self.guard.remaining(), 0)

    def test_previous_boot(self):
        self.guard.state.write_text(json.dumps({
            "boot_id": "previous-boot",
            "attempt": 100
        }))

        self.assertEqual(self.guard.remaining(), 0)


if __name__ == "__main__":
    unittest.main()
