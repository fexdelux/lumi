import unittest

from types import SimpleNamespace
from unittest.mock import Mock

from ui.controller import UIController
from ui.providers.network import NetworkProvider
from ui.screens.network import WIFI_BUTTON, render_network


class NetworkTests(unittest.TestCase):
    def test_radio_state_is_distinct_from_connection_state(self):
        provider = NetworkProvider()
        provider.command = Mock(return_value="disabled")
        self.assertIs(provider.wifi_enabled(), False)
        provider.command.return_value = "enabled"
        self.assertIs(provider.wifi_enabled(), True)
        provider.command.return_value = None
        self.assertIsNone(provider.wifi_enabled())

    def test_radio_commands_are_bounded_and_accept_empty_success_output(self):
        provider = NetworkProvider()
        provider.command = Mock(return_value="")
        self.assertTrue(provider.set_wifi_enabled(False))
        provider.command.assert_called_once_with("--wait", "2", "radio", "wifi", "off")
        provider.command.return_value = None
        self.assertFalse(provider.set_wifi_enabled(True))
        provider.command.assert_called_with("--wait", "2", "radio", "wifi", "on")

    def test_touch_can_reenable_radio_and_reports_errors(self):
        controller = UIController.__new__(UIController)
        controller.navigation = SimpleNamespace(page="network")
        controller.pending_power = None
        for name in ("skills", "stt", "voice", "audio", "weather"):
            setattr(controller, name, SimpleNamespace(PAGES=()))
        controller.network = Mock()
        controller.network.wifi_enabled.side_effect = [False, True, None]
        controller.network.set_wifi_enabled.side_effect = [True, False]
        controller.revision = 0
        for expected in ("", "Não foi possível alterar o Wi-Fi", "Wi-Fi indisponível"):
            self.assertTrue(controller.handle_touch(WIFI_BUTTON[0] + 10, 290, "aguardando"))
            self.assertEqual(controller.network_message, expected)
        self.assertEqual(
            [args.args[0] for args in controller.network.set_wifi_enabled.call_args_list],
            [True, False],
        )
        self.assertEqual(controller.network_message, "Wi-Fi indisponível")
        self.assertEqual(controller.revision, 3)

    def test_network_screen_renders_in_both_radio_states(self):
        provider = Mock()
        data = dict(
            available=True, connected=False, ssid=None, signal=None, ipv4=None,
            gateway=None, ethernet="down",
        )
        images = {}
        for enabled in (True, False, None):
            provider.snapshot.return_value = dict(data, wifi_enabled=enabled)
            images[enabled] = render_network(provider)
            self.assertEqual(images[enabled].size, (480, 320))
        self.assertNotEqual(images[True].tobytes(), images[False].tobytes())
