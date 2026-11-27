import unittest

from queue import Queue
from unittest.mock import Mock, patch

from ui.touch import TouchReader


class TouchReaderTests(unittest.TestCase):

    def setUp(self):

        self.events = Queue()
        self.reader = TouchReader(self.events)

        self.device = Mock()
        self.device.name = "ADS7846 Touchscreen"
        self.device.fd = 10

        self.touch = Mock()

        self.touch.identity = {
            "name": "ADS7846 Touchscreen",
            "phys": "spi0.1/input0",
            "limits": [[0, 4095], [0, 4095]]
        }

    def test_initial_state(self):

        self.assertFalse(
            self.reader.stop_event.is_set()
        )

    def test_stop(self):

        self.reader.stop()

        self.assertTrue(
            self.reader.stop_event.is_set()
        )

    def test_reconnect_after_open_failure(self):

        with patch(
            "ui.touch.open_touch",
            side_effect=[
                OSError("Device unavailable"),
                self.device
            ]
        ) as opener, patch(
            "ui.touch.Touch",
            return_value=self.touch
        ), patch(
            "ui.touch.load_calibration"
        ), patch.object(
            self.reader.stop_event, "wait"
        ) as wait, patch.object(
            self.reader,
            "read_events",
            side_effect=lambda *args: self.reader.stop()
        ):

            self.reader.run()

        self.assertEqual(opener.call_count, 2)
        wait.assert_called_once_with(3)
        self.device.close.assert_called_once()

    def test_reconnect_after_read_failure(self):

        second = Mock()
        second.name = "ADS7846 Touchscreen"
        second.fd = 11

        def read(device, *args):

            if device is self.device:
                raise OSError("Disconnected")

            self.reader.stop()

        with patch(
            "ui.touch.open_touch",
            side_effect=[self.device, second]
        ) as opener, patch(
            "ui.touch.Touch",
            return_value=self.touch
        ), patch(
            "ui.touch.load_calibration"
        ) as calibration, patch.object(
            self.reader.stop_event, "wait"
        ) as wait, patch.object(
            self.reader,
            "read_events",
            side_effect=read
        ):

            self.reader.run()

        self.assertEqual(opener.call_count, 2)
        self.assertEqual(calibration.call_count, 2)

        wait.assert_called_once_with(3)

        self.device.close.assert_called_once()
        second.close.assert_called_once()

    def test_invalid_calibration(self):

        with patch(
            "ui.touch.open_touch",
            return_value=self.device
        ), patch(
            "ui.touch.Touch",
            return_value=self.touch
        ), patch(
            "ui.touch.load_calibration",
            side_effect=ValueError("Invalid calibration")
        ), patch.object(
            self.reader.stop_event,
            "wait",
            side_effect=lambda *args: self.reader.stop()
        ), patch.object(
            self.reader, "read_events"
        ) as read:

            self.reader.run()

        read.assert_not_called()

        self.device.close.assert_called_once()

        self.assertTrue(self.events.empty())

    def test_touch_coordinates(self):

        self.touch.taps.return_value = [
            (2048, 2048)
        ]

        def ready(*args):

            if not self.events.empty():
                self.reader.stop()
                return [], [], []

            return [10], [], []

        with patch(
            "ui.touch.select",
            side_effect=ready
        ), patch(
            "ui.touch.apply_affine",
            return_value=(0.5, 0.5)
        ):

            self.reader.read_events(
                self.device,
                self.touch,
                None
            )

        self.assertEqual(
            self.events.get_nowait(),
            ("touch", 240, 160)
        )


if __name__ == "__main__":
    unittest.main()
