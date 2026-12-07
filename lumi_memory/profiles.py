"""Locally authenticated profiles and revocable, channel-bound sessions."""
from dataclasses import dataclass
from hashlib import scrypt, sha256
from hmac import compare_digest
import os
from secrets import randbelow, token_bytes, token_hex
from time import time
from uuid import uuid4


SESSION_SECONDS = 300
ENROLLMENT_SECONDS = 600
CHANNELS = {"lcd", "terminal"}


@dataclass(frozen=True)
class Session:
    token: str
    channel: str


def _derive(password, salt):
    return scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)


def _session_key(session):
    return sha256(session.token.encode()).hexdigest()


def _valid_password(password):
    return isinstance(password, str) and 8 <= len(password) <= 128


class Profiles:
    def __init__(self, storage, clock=time, *, authorize_admin=None):
        self.storage = storage
        self.clock = clock
        self.authorize_admin = authorize_admin

    def _require_administrator(self):
        # A root caller can perform OS-authorized management. Private memory
        # queries deliberately use a different authorization entry point.
        if self.authorize_admin is not None:
            if self.authorize_admin():
                return
            raise PermissionError("local OS authorization failed")
        if os.getuid() != 0 or os.geteuid() != 0:
            raise PermissionError("profile management requires local OS administrator")

    def create(self, name, password):
        self._require_administrator()
        name = self._validate_name(name)
        if not _valid_password(password):
            raise ValueError("password must contain 8 to 128 characters")
        profile = str(uuid4())
        salt = token_bytes(16)
        credential = salt + _derive(password, salt)
        with self.storage.transaction(write=True) as db:
            db.execute(
                "INSERT INTO profiles(id, name, credential, created_at) VALUES (?, ?, ?, ?)",
                (profile, name, credential, int(self.clock())),
            )
        return profile

    def authenticate(self, profile, password, channel):
        if channel not in CHANNELS or not _valid_password(password):
            return None
        with self.storage.transaction() as db:
            row = db.execute(
                "SELECT credential, generation FROM profiles WHERE id=?", (profile,)
            ).fetchone()
        credential = row["credential"] if row else bytes(48)
        matches = compare_digest(_derive(password, credential[:16]), credential[16:])
        if row is None or not matches:
            return None
        session = Session(token_hex(32), channel)
        with self.storage.transaction(write=True) as db:
            active = db.execute(
                "SELECT 1 FROM profiles WHERE id=? AND generation=?",
                (profile, row["generation"]),
            ).fetchone()
            if not active:
                return None
            db.execute("DELETE FROM sessions WHERE channel=?", (channel,))
            db.execute(
                """INSERT INTO sessions(id, profile_id, channel, generation, expires_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (_session_key(session), profile, channel, row["generation"],
                 int(self.clock()) + SESSION_SECONDS),
            )
        return session

    def principal(self, db, session, *, channel):
        if not isinstance(session, Session) or session.channel != channel:
            return None
        row = db.execute(
            """SELECT p.id FROM sessions s JOIN profiles p ON p.id=s.profile_id
               WHERE s.id=? AND s.channel=? AND s.generation=p.generation AND s.expires_at>?""",
            (_session_key(session), channel, int(self.clock())),
        ).fetchone()
        return row["id"] if row else None

    def sign_out(self, session):
        if isinstance(session, Session):
            with self.storage.transaction(write=True) as db:
                db.execute("DELETE FROM sessions WHERE id=? AND channel=?",
                           (_session_key(session), session.channel))

    def revoke(self, profile):
        self._require_administrator()
        with self.storage.transaction(write=True) as db:
            db.execute("UPDATE profiles SET generation=generation+1 WHERE id=?", (profile,))
            db.execute("DELETE FROM sessions WHERE profile_id=?", (profile,))

    @staticmethod
    def _validate_name(name):
        name = name.strip()
        if not 1 <= len(name) <= 48 or not name.isprintable():
            raise ValueError("invalid profile name")
        return name

    def list_for_administration(self):
        self._require_administrator()
        with self.storage.transaction() as db:
            return [tuple(row) for row in db.execute("SELECT id, name FROM profiles ORDER BY name, id")]

    def rename(self, profile, name):
        self._require_administrator()
        with self.storage.transaction(write=True) as db:
            return db.execute("UPDATE profiles SET name=? WHERE id=?",
                              (self._validate_name(name), profile)).rowcount == 1

    def delete(self, profile, *, confirmation):
        self._require_administrator()
        if not profile or confirmation != profile:
            raise ValueError("profile deletion requires explicit confirmation")
        with self.storage.transaction(write=True) as db:
            return db.execute("DELETE FROM profiles WHERE id=?", (profile,)).rowcount == 1

    def issue_enrollment(self, name):
        self._require_administrator()
        name = self._validate_name(name)
        code = f"{randbelow(10**12):012d}"
        with self.storage.transaction(write=True) as db:
            db.execute("DELETE FROM enrollment")
            db.execute(
                "INSERT INTO enrollment(singleton, digest, name, expires_at) VALUES (1, ?, ?, ?)",
                (sha256(code.encode()).digest(), name, int(self.clock()) + ENROLLMENT_SECONDS),
            )
        return code

    def _valid_enrollment(self, db, code, now):
        if not (len(code) == 12 and code.isascii() and code.isdigit()):
            return None
        ticket = db.execute("SELECT * FROM enrollment").fetchone()
        if ticket is None:
            return None
        if not (now < ticket["expires_at"] <= now + ENROLLMENT_SECONDS) or ticket["attempts"] >= 5:
            db.execute("DELETE FROM enrollment")
            return None
        if not compare_digest(ticket["digest"], sha256(code.encode()).digest()):
            db.execute("UPDATE enrollment SET attempts=attempts+1")
            return None
        return ticket

    def validate_enrollment(self, code):
        with self.storage.transaction(write=True) as db:
            ticket = self._valid_enrollment(db, code, int(self.clock()))
            return ticket["name"] if ticket else None

    def redeem_enrollment(self, code, password):
        if not _valid_password(password):
            return None
        with self.storage.transaction(write=True) as db:
            now = int(self.clock())
            ticket = self._valid_enrollment(db, code, now)
            if ticket is None:
                return None
            salt = token_bytes(16)
            profile = str(uuid4())
            db.execute(
                "INSERT INTO profiles(id, name, credential, created_at) VALUES (?, ?, ?, ?)",
                (profile, ticket["name"], salt + _derive(password, salt), now),
            )
            db.execute("DELETE FROM enrollment")
            return profile

    def local_profile_choices(self):
        with self.storage.transaction() as db:
            return [tuple(row) for row in db.execute(
                "SELECT id, name FROM profiles ORDER BY name, id LIMIT 100"
            )]

    def is_verified(self, session, *, channel):
        with self.storage.transaction() as db:
            return self.principal(db, session, channel=channel) is not None
