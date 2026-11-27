import unittest
import subprocess
import sys

from queue import Queue
from threading import Event
from unittest.mock import patch

from ui.providers.audio_monitor import AudioMonitor

from ui.audio_test_controller import (
    CancellableAudioTest
)


class AudioSubprocessTests(unittest.TestCase):

    def setUp(self):

        self.cancelled = Event()

        self.provider = CancellableAudioTest(
            self.cancelled
        )

    def test_successful_command(self):

        result = self.provider.command(
            sys.executable,
            "-c",
            "print('LUMI')"
        )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "LUMI")

    def test_failed_command(self):

        with self.assertRaises(
            subprocess.CalledProcessError
        ):

            self.provider.command(
                sys.executable,
                "-c",
                "raise SystemExit(3)"
            )

    def test_command_timeout(self):

        with self.assertRaises(TimeoutError):

            self.provider.command(
                "/usr/bin/sleep",
                "10",
                timeout=0.2
            )

    def test_monitor_recovery(self):

        monitor = AudioMonitor(Queue())

        attempts = []

        def simulated_monitor():

            attempts.append(1)

            if len(attempts) == 1:
                raise OSError("Simulated UDEV failure")

            monitor.stop()

        with patch.object(
            monitor,
            "monitor",
            simulated_monitor
        ):

            with patch.object(
                monitor.stopped,
                "wait",
                return_value=False
            ):

                monitor.run()

        self.assertEqual(len(attempts), 2)
        self.assertTrue(monitor.stopped.is_set())


if __name__ == "__main__":
    unittest.main()
