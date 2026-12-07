from contextlib import closing
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from lumi_memory.history import History

from lumi_memory.profiles import ENROLLMENT_SECONDS, Profiles, SESSION_SECONDS, Session
from lumi_memory.storage import Storage


class StorageTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "private" / "memory.db"
        self.storage = Storage(self.path)
        self.now = 1000
        self.profiles = Profiles(self.storage, lambda: self.now)

    def create(self, name, password="fixture-password"):
        with patch.object(self.profiles, "_require_administrator"):
            return self.profiles.create(name, password)

    def test_migration_reopens_and_enforces_foreign_keys(self):
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.path.parent.stat().st_mode & 0o777, 0o700)
        reopened = Storage(self.path)
        with reopened.transaction(write=True) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO household_members VALUES ('missing')")

    def test_unsafe_parent_and_symlink_rejected(self):
        self.path.parent.chmod(0o755)
        with self.assertRaises(PermissionError):
            Storage(self.path)
        self.path.parent.chmod(0o700)
        alias = self.path.parent / "alias.db"
        alias.symlink_to(self.path)
        with self.assertRaises(OSError):
            Storage(alias)

    def test_future_version_refused_and_failed_migration_rolls_back(self):
        with self.storage.transaction(write=True) as db:
            db.execute("PRAGMA user_version=3")
        with self.assertRaises(RuntimeError):
            Storage(self.path)
        with patch("lumi_memory.storage.MIGRATIONS", (("CREATE TABLE a(x)", "INVALID"),)):
            other = self.path.with_name("failure.db")
            with self.assertRaises(sqlite3.OperationalError):
                Storage(other)
        with closing(sqlite3.connect(other)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 0)
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='a'").fetchone())

    def test_unprivileged_enrollment_rejected(self):
        with patch.object(os, "getuid", return_value=1000):
            with self.assertRaises(PermissionError):
                self.profiles.create("Example", "fixture-password")

    def test_profile_authentication_guest_switch_and_expiry(self):
        first = self.create("Example")
        second = self.create("Example")
        self.assertNotEqual(first, second)
        self.assertIsNone(self.profiles.authenticate(first, "wrong-password", "lcd"))
        authorized = self.profiles.authenticate(first, "fixture-password", "lcd")
        with self.storage.transaction() as db:
            self.assertEqual(self.profiles.principal(db, authorized, channel="lcd"), first)
            self.assertIsNone(self.profiles.principal(db, authorized, channel="terminal"))
            self.assertIsNone(self.profiles.principal(db, Session(first, "lcd"), channel="lcd"))
            self.assertIsNone(self.profiles.principal(db, None, channel="lcd"))
        replacement = self.profiles.authenticate(second, "fixture-password", "lcd")
        with self.storage.transaction() as db:
            self.assertIsNone(self.profiles.principal(db, authorized, channel="lcd"))
            self.assertEqual(self.profiles.principal(db, replacement, channel="lcd"), second)
        self.now += SESSION_SECONDS
        with self.storage.transaction() as db:
            self.assertIsNone(self.profiles.principal(db, replacement, channel="lcd"))

    def test_revocation_and_sign_out(self):
        profile = self.create("Example")
        lcd = self.profiles.authenticate(profile, "fixture-password", "lcd")
        terminal = self.profiles.authenticate(profile, "fixture-password", "terminal")
        self.profiles.sign_out(lcd)
        with self.storage.transaction() as db:
            self.assertIsNone(self.profiles.principal(db, lcd, channel="lcd"))
            self.assertEqual(self.profiles.principal(db, terminal, channel="terminal"), profile)
        with patch.object(self.profiles, "_require_administrator"):
            self.profiles.revoke(profile)
        with self.storage.transaction() as db:
            self.assertIsNone(self.profiles.principal(db, terminal, channel="terminal"))

    def test_opt_in_history_deduplicates_and_disallows_cross_profile_access(self):
        first = self.create("First")
        second = self.create("Second")
        first_session = self.profiles.authenticate(first, "fixture-password", "lcd")
        history = History(self.profiles)
        self.assertIsNone(history.begin(None, channel="lcd"))
        self.assertIsNone(history.begin(first_session, channel="lcd"))
        history.consent(first_session, channel="lcd", days=7)
        conversation = history.begin(first_session, channel="lcd")
        message = dict(channel="lcd", conversation=conversation, request_id=str(uuid4()),
                       role="user", content="synthetic message")
        self.assertTrue(history.append(first_session, **message))
        self.assertFalse(history.append(first_session, **message))
        self.assertEqual(history.recent(first_session, channel="lcd", conversation=conversation),
                         [("user", "synthetic message")])
        second_session = self.profiles.authenticate(second, "fixture-password", "lcd")
        history.consent(second_session, channel="lcd", days=7)
        self.assertFalse(history.append(second_session, **message))
        self.assertEqual(history.recent(second_session, channel="lcd", conversation=conversation), [])
        new_session = self.profiles.authenticate(first, "fixture-password", "lcd")
        self.assertFalse(history.append(new_session, **message))
        self.assertEqual(history.recent(new_session, channel="lcd", conversation=conversation), [])
        history.consent(new_session, channel="lcd", days=0)
        with self.storage.transaction() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM messages").fetchone()[0], 0)

    def test_profile_delete_requires_confirmation_and_cascades(self):
        profile = self.create("First")
        session = self.profiles.authenticate(profile, "fixture-password", "lcd")
        history = History(self.profiles)
        history.consent(session, channel="lcd", days=7)
        conversation = history.begin(session, channel="lcd")
        history.append(session, channel="lcd", conversation=conversation,
                       request_id=str(uuid4()), role="user", content="fixture")
        with patch.object(self.profiles, "_require_administrator"):
            self.assertTrue(self.profiles.rename(profile, "Renamed"))
            self.assertEqual(self.profiles.list_for_administration(), [(profile, "Renamed")])
            with self.assertRaises(ValueError):
                self.profiles.delete(profile, confirmation="")
            self.assertTrue(self.profiles.delete(profile, confirmation=profile))
        with self.storage.transaction() as db:
            for table in ("profiles", "sessions", "conversations", "messages"):
                self.assertEqual(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)

    def test_concurrent_duplicate_and_retention(self):
        from concurrent.futures import ThreadPoolExecutor

        profile = self.create("Fixture")
        session = self.profiles.authenticate(profile, "fixture-password", "lcd")
        history = History(self.profiles)
        history.consent(session, channel="lcd", days=1)
        conversation = history.begin(session, channel="lcd")
        message = dict(channel="lcd", conversation=conversation, request_id=str(uuid4()),
                       role="assistant", content="fixture")
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: history.append(session, **message), range(2)))
        self.assertEqual(sorted(results), [False, True])
        self.assertEqual(history.list_conversations(session, channel="lcd"), [(conversation, 1000)])
        self.now += 86401
        session = self.profiles.authenticate(profile, "fixture-password", "lcd")
        self.assertEqual(history.list_conversations(session, channel="lcd"), [])
        history.begin(session, channel="lcd")
        with self.storage.transaction() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM messages").fetchone()[0], 0)

    def test_os_issued_enrollment_is_single_use_and_expires(self):
        with patch.object(self.profiles, "_require_administrator"):
            ticket = self.profiles.issue_enrollment("First")
        wrong = "000000000000" if ticket != "000000000000" else "111111111111"
        self.assertIsNone(self.profiles.redeem_enrollment(wrong, "fixture-password"))
        self.now += ENROLLMENT_SECONDS - 1
        self.assertEqual(self.profiles.validate_enrollment(ticket), "First")
        profile = self.profiles.redeem_enrollment(ticket, "fixture-password")
        self.assertIsNotNone(profile)
        self.assertIsNotNone(self.profiles.authenticate(profile, "fixture-password", "lcd"))
        self.assertIsNone(self.profiles.redeem_enrollment(ticket, "fixture-password"))
        with patch.object(self.profiles, "_require_administrator"):
            ticket = self.profiles.issue_enrollment("Expired")
        self.now += ENROLLMENT_SECONDS
        self.assertIsNone(self.profiles.validate_enrollment(ticket))
        self.assertIsNone(self.profiles.redeem_enrollment(ticket, "fixture-password"))

    def test_enrollment_rejects_exhausted_ticket(self):
        with patch.object(self.profiles, "_require_administrator"):
            ticket = self.profiles.issue_enrollment("First")
        wrong = "000000000000" if ticket != "000000000000" else "111111111111"
        for _ in range(5):
            self.assertIsNone(self.profiles.redeem_enrollment(wrong, "fixture-password"))
        self.assertIsNone(self.profiles.redeem_enrollment(ticket, "fixture-password"))

    def test_second_migration_preserves_existing_profile(self):
        from lumi_memory.storage import MIGRATIONS

        old_path = self.path.with_name("old.db")
        with patch("lumi_memory.storage.MIGRATIONS", MIGRATIONS[:1]):
            old = Profiles(Storage(old_path), authorize_admin=lambda: True)
            profile = old.create("Fixture", "fixture-password")
        upgraded = Profiles(Storage(old_path))
        self.assertIsNotNone(upgraded.authenticate(profile, "fixture-password", "terminal"))
        with upgraded.storage.transaction() as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
