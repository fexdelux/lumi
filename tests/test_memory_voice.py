from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from lumi_memory.context import ShortContext, Turn
from lumi_memory.profiles import Profiles
from lumi_memory.storage import Storage
from lumi_memory.voice import Route, VoiceGate


class VoiceGateTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now = 100
        storage = Storage(Path(folder.name) / "private" / "memory.db")
        self.profiles = Profiles(storage, lambda: self.now, authorize_admin=lambda: True)
        self.first = self.profiles.create("First", "fixture-password")
        self.second = self.profiles.create("Second", "fixture-password")
        self.session = self.profiles.authenticate(self.first, "fixture-password", "lcd")
        self.context = ShortContext(self.profiles)
        self.gate = VoiceGate(self.profiles, self.context, clock=lambda: self.now)

    def begin(self):
        request = str(uuid4())
        self.assertTrue(self.gate.begin(request))
        return request

    def test_recognition_without_matching_login_requires_confirmation(self):
        request = self.begin()
        turn = self.gate.classify(request, self.second, self.session)
        self.assertIs(turn.route, Route.CONFIRM)
        self.assertIsNone(self.gate.private_session(turn))
        self.assertIsNone(self.gate.confirm(turn, self.session))
        matching = self.profiles.authenticate(self.second, "fixture-password", "lcd")
        verified = self.gate.confirm(turn, matching)
        self.assertIs(self.gate.private_session(verified), matching)
        self.assertIsNone(self.gate.confirm(turn, matching))

    def test_unknown_speaker_clears_previous_private_context(self):
        active = self.gate.classify(self.begin(), self.first, self.session)
        self.assertIs(active.route, Route.PRIVATE)
        self.context.record(self.session, channel="lcd", turn=Turn("user", "fixture"))
        next_request = self.begin()
        self.assertIsNone(self.gate.private_session(active))
        guest = self.gate.classify(next_request, None, self.session)
        self.assertIs(guest.route, Route.GUEST)
        self.assertIsNone(self.gate.private_session(guest))
        self.assertEqual(self.context.recent(self.session, channel="lcd"), ())

    def test_replay_revision_and_revocation(self):
        request = self.begin()
        active = self.gate.classify(request, self.first, self.session)
        self.assertIsNone(self.gate.classify(request, self.second, self.session))
        self.assertFalse(self.gate.begin(request))
        self.profiles.revoke(self.first)
        self.assertIsNone(self.gate.private_session(active))
        new_session = self.profiles.authenticate(self.first, "fixture-password", "lcd")
        self.assertIsNone(self.gate.classify(request, self.first, new_session))

    def test_request_expires_before_display(self):
        active = self.gate.classify(self.begin(), self.first, self.session)
        self.now += 120
        self.assertIsNone(self.gate.private_session(active))
