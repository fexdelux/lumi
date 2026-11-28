import unittest

from unittest.mock import patch

from ui.navigation import Navigation, GEAR, BACK, MENUS
from ui.controller import UIController
from ui.providers.power import PowerProvider
from ui.screens.system import REBOOT_BUTTON, SHUTDOWN_BUTTON
from ui.screens.power import CANCEL_BUTTON, CONFIRM_BUTTON


def center(bounds):
    x1, y1, x2, y2 = bounds
    return ((x1 + x2) // 2, (y1 + y2) // 2)


class NavigationTests(unittest.TestCase):

    def setUp(self):
        self.nav = Navigation()

    def test_initial_page(self):
        self.assertEqual(self.nav.page, "home")

    def test_settings(self):
        self.assertTrue(
            self.nav.handle_touch(*center(GEAR))
        )
        self.assertEqual(self.nav.page, "settings")

    def test_all_menus(self):
        for page, label, bounds in MENUS:
            with self.subTest(page=page):
                self.nav.page = "settings"
                self.assertTrue(
                    self.nav.handle_touch(*center(bounds))
                )
                self.assertEqual(self.nav.page, page)

    def test_return_from_all_menus(self):
        for page, label, bounds in MENUS:
            with self.subTest(page=page):
                self.nav.page = page
                self.nav.handle_touch(*center(BACK))
                self.assertEqual(self.nav.page, "settings")

    def test_return_home(self):
        self.nav.page = "settings"
        self.nav.handle_touch(*center(BACK))
        self.assertEqual(self.nav.page, "home")

    def test_invalid_touch(self):
        self.assertFalse(self.nav.handle_touch(200, 100))
        self.assertEqual(self.nav.page, "home")


class PowerProviderTests(unittest.TestCase):

    def test_disabled_by_default(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertFalse(PowerProvider().enabled)

    def test_simulation(self):
        provider = PowerProvider()
        provider.enabled = False

        with patch("ui.providers.power.subprocess.run") as run:
            for action in ("reboot", "shutdown"):
                self.assertEqual(
                    provider.execute(action), "simulated"
                )
            run.assert_not_called()

    def test_invalid_action(self):
        with self.assertRaises(ValueError):
            PowerProvider().execute("invalid")

    def test_reboot_command(self):
        self.check_command("reboot", "Reboot")

    def test_shutdown_command(self):
        self.check_command("shutdown", "PowerOff")

    def check_command(self, action, method):
        provider = PowerProvider()
        provider.enabled = True

        with patch("ui.providers.power.subprocess.run") as run:
            self.assertEqual(
                provider.execute(action), "requested"
            )
            run.assert_called_once()
            args, kwargs = run.call_args
            self.assertEqual(
                args[0][-3:], [method, "b", "false"]
            )
            self.assertEqual(kwargs["timeout"], 7)
            self.assertTrue(kwargs["check"])


class PowerControllerTests(unittest.TestCase):

    def setUp(self):
        self.controller = UIController()
        self.controller.navigation.page = "system"
        self.controller.power.enabled = False
        self.addCleanup(self.controller.skills.cache.close)

    def touch(self, bounds, state="aguardando"):
        return self.controller.handle_touch(
            *center(bounds), state
        )

    def test_reboot_confirmation(self):
        self.touch(REBOOT_BUTTON)
        self.assertEqual(
            self.controller.pending_power, "reboot"
        )

    def test_shutdown_confirmation(self):
        self.touch(SHUTDOWN_BUTTON)
        self.assertEqual(
            self.controller.pending_power, "shutdown"
        )

    def test_cancel(self):
        with patch.object(self.controller.power, "execute") as run:
            self.touch(REBOOT_BUTTON)
            self.touch(CANCEL_BUTTON)
            self.assertIsNone(self.controller.pending_power)
            run.assert_not_called()

    def test_confirm(self):
        with patch.object(self.controller.power, "execute") as run:
            self.touch(REBOOT_BUTTON)
            self.touch(CONFIRM_BUTTON)
            self.assertIsNone(self.controller.pending_power)
            run.assert_called_once_with("reboot")

    def test_busy_state(self):
        self.assertFalse(
            self.touch(REBOOT_BUTTON, "processando")
        )
        self.assertIsNone(self.controller.pending_power)

    def test_execution_failure(self):
        with patch.object(
            self.controller.power,
            "execute",
            side_effect=OSError("Simulated failure")
        ):
            self.touch(SHUTDOWN_BUTTON)
            self.assertTrue(self.touch(CONFIRM_BUTTON))
            self.assertIsNone(self.controller.pending_power)

    def test_pending_action_interrupted(self):
        self.touch(REBOOT_BUTTON)
        with patch("ui.controller.render"):
            self.controller.render("escutando")
        self.assertIsNone(self.controller.pending_power)


if __name__ == "__main__":
    unittest.main()
