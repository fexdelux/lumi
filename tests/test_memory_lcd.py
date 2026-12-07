from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lumi_memory.memory import Memories
from lumi_memory.profiles import Profiles, SESSION_SECONDS
from lumi_memory.storage import Storage
from ui.controller import UIController
from ui.memory_controller import ACTION, ENTRY, key_bounds, row_bounds


def center(bounds):
    x1, y1, x2, y2 = bounds
    return (x1 + x2) // 2, (y1 + y2) // 2


class LCDMemoryTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "private" / "memory.db"
        self.now = 200
        self.profiles = Profiles(Storage(path), lambda: self.now,
                                 authorize_admin=lambda: True)
        self.ui = UIController(memory_profiles=self.profiles)
        self.touch((400, 0, 479, 65))
        self.touch(ENTRY)
        self.ui.memory.clock = lambda: self.now

    def touch(self, bounds):
        self.ui.handle_touch(*center(bounds), "aguardando")

    def enter(self, text):
        for key in text:
            self.touch(key_bounds(self.ui.memory.keys.index(key)))
        self.touch(ACTION)

    def test_ticket_enrollment_login_and_expiry(self):
        ticket = self.profiles.issue_enrollment("Fixture")
        self.touch(ACTION)
        from unittest.mock import patch
        from ui.screens import memory as screen

        with patch.object(screen, "_line", wraps=screen._line) as lines:
            self.ui.render("aguardando")
        self.assertIn("Gere a chave no terminal do Raspberry Pi.",
                      [call.args[3] for call in lines.call_args_list])
        self.enter(ticket)
        self.assertEqual(self.ui.memory.mode, "new")
        self.assertEqual(self.ui.memory.enrollment_name, "Fixture")
        self.enter("pass")
        self.assertEqual(self.ui.memory.mode, "new")
        with patch.object(screen, "_line", wraps=screen._line) as lines:
            self.ui.render("aguardando")
        self.assertIn("pass", [call.args[3] for call in lines.call_args_list])
        self.enter("1234")
        self.assertEqual(self.ui.memory.mode, "profiles")
        self.assertEqual(self.ui.memory.ticket, "")
        self.assertEqual(self.ui.memory.enrollment_name, "")
        self.now += 2
        self.touch(row_bounds(0))
        self.enter("pass1234")
        self.assertEqual(self.ui.memory.mode, "records")
        self.assertEqual(self.ui.render("aguardando").size, (480, 320))
        self.now += SESSION_SECONDS
        self.ui.render("aguardando")
        self.assertEqual(self.ui.memory.mode, "profiles")
        self.assertIsNone(self.ui.memory.session)

    def test_record_delete_and_voice_transition_clears_session(self):
        profile = self.profiles.create("Fixture", "pass1234")
        session = self.profiles.authenticate(profile, "pass1234", "terminal")
        memories = Memories(self.profiles)
        memories.save(session, channel="terminal", name="Fixture", value="synthetic",
                      category="fact", source="fixture")
        self.ui.memory.open()
        self.touch(row_bounds(0))
        self.enter("pass1234")
        self.touch(row_bounds(0))
        self.assertEqual(self.ui.memory.mode, "detail")
        self.touch(ACTION)
        self.assertEqual(self.ui.memory.mode, "delete")
        self.assertEqual(len(memories.retrieve(session, channel="terminal")), 1)
        self.touch(ACTION)
        self.assertEqual(memories.retrieve(session, channel="terminal"), [])
        lcd_session = self.ui.memory.session
        self.ui.render("escutando")
        self.assertEqual(self.ui.page, "settings")
        self.assertFalse(self.profiles.is_verified(lcd_session, channel="lcd"))


    def test_invalid_code_does_not_open_password_screen(self):
        ticket = self.profiles.issue_enrollment("Fixture")
        self.touch(ACTION)
        wrong = "1" + ticket[1:] if ticket[0] == "0" else "0" + ticket[1:]
        self.enter(wrong)
        self.assertEqual(self.ui.memory.mode, "code")
        self.assertEqual(self.ui.memory.enrollment_name, "")
        self.assertIn("inválido", self.ui.memory.message)
