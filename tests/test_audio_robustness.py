import unittest

from threading import Event
from unittest.mock import patch

from ui.audio_test_controller import (
    AudioTestController,
    CancellableAudioTest
)


class AudioRobustnessTests(unittest.TestCase):

    def test_provider_initialization_failure(self):

        controller = AudioTestController()

        self.addCleanup(controller.close)

        with patch(
            "ui.audio_test_controller.CancellableAudioTest",
            side_effect=OSError("Initialization failed")
        ):

            self.assertTrue(controller.start("output"))

            controller.thread.join(timeout=3)

            self.assertFalse(controller.busy)

            self.assertEqual(
                controller.snapshot()["state"],
                "error"
            )

    def test_prevent_simultaneous_tests(self):

        controller = AudioTestController()

        entered = Event()
        release = Event()

        def simulated_test(provider):

            entered.set()

            if not release.wait(timeout=5):
                raise TimeoutError("Test timeout")

            return {"success": True}

        with patch.object(
            CancellableAudioTest,
            "test_output",
            simulated_test
        ):

            try:

                self.assertTrue(
                    controller.start("output")
                )

                self.assertTrue(
                    entered.wait(timeout=2)
                )

                self.assertFalse(
                    controller.start("input")
                )

                self.assertTrue(controller.busy)

            finally:

                release.set()
                controller.close()

        self.assertFalse(controller.busy)

    def test_restart_after_failure(self):

        controller = AudioTestController()

        self.addCleanup(controller.close)

        with patch.object(
            CancellableAudioTest,
            "test_output",
            side_effect=[
                OSError("Simulated failure"),
                {"success": True}
            ]
        ):

            controller.start("output")
            controller.thread.join(timeout=3)

            self.assertEqual(
                controller.snapshot()["state"],
                "error"
            )

            self.assertTrue(
                controller.start("output")
            )

            controller.thread.join(timeout=3)

            self.assertEqual(
                controller.snapshot()["state"],
                "completed"
            )


if __name__ == "__main__":
    unittest.main()
