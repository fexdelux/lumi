"""Versioned, private SQLite storage for local profiles and conversations."""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
import stat


MIGRATIONS = (
    (
        """CREATE TABLE profiles (
            id TEXT PRIMARY KEY NOT NULL,
            name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 48),
            credential BLOB NOT NULL,
            history_days INTEGER NOT NULL DEFAULT 0 CHECK(history_days BETWEEN 0 AND 365),
            generation INTEGER NOT NULL DEFAULT 0,
            created_at INTEGER NOT NULL
        )""",
        """CREATE TABLE sessions (
            id TEXT PRIMARY KEY NOT NULL,
            profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            channel TEXT NOT NULL CHECK(channel IN ('lcd', 'terminal')),
            generation INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            UNIQUE(channel)
        )""",
        """CREATE TABLE conversations (
            id TEXT PRIMARY KEY NOT NULL,
            profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            channel TEXT NOT NULL CHECK(channel IN ('lcd', 'terminal')),
            session_key TEXT NOT NULL,
            started_at INTEGER NOT NULL
        )""",
        """CREATE TABLE messages (
            conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            request_id TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
            content TEXT NOT NULL CHECK(length(content) BETWEEN 1 AND 4096),
            created_at INTEGER NOT NULL,
            PRIMARY KEY(conversation_id, request_id, role)
        )""",
        "CREATE INDEX conversations_owner ON conversations(profile_id, channel, started_at)",
        "CREATE INDEX messages_recent ON messages(conversation_id, created_at)",
        """CREATE TABLE household_members (
            profile_id TEXT PRIMARY KEY NOT NULL REFERENCES profiles(id) ON DELETE CASCADE
        )""",
        """CREATE TABLE memories (
            id TEXT PRIMARY KEY NOT NULL,
            owner TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            category TEXT NOT NULL CHECK(category IN ('fact', 'preference')),
            name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 80),
            value TEXT NOT NULL CHECK(length(value) BETWEEN 1 AND 1024),
            source TEXT NOT NULL CHECK(length(source) BETWEEN 1 AND 256),
            priority INTEGER NOT NULL CHECK(priority BETWEEN 0 AND 5),
            updated_at INTEGER NOT NULL,
            UNIQUE(owner, category, name)
        )""",
        "CREATE INDEX memories_owner ON memories(owner, updated_at DESC)",
        """CREATE TABLE memory_grants (
            memory_id TEXT NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
            member_id TEXT NOT NULL REFERENCES household_members(profile_id) ON DELETE CASCADE,
            PRIMARY KEY(memory_id, member_id)
        )""",
        "CREATE INDEX grants_member ON memory_grants(member_id, memory_id)",
    ),
    (
        """CREATE TABLE enrollment (
            singleton INTEGER PRIMARY KEY CHECK(singleton=1),
            digest BLOB NOT NULL,
            name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 48),
            expires_at INTEGER NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 5)
        )""",
    ),
)


class Storage:
    """Own the database connection lifecycle and transaction boundaries."""

    def __init__(self, path):
        self.path = Path(path).absolute()
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._require_private(self.path.parent.lstat(), stat.S_ISDIR)
        flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
        descriptor = os.open(self.path, flags, 0o600)
        try:
            info = os.fstat(descriptor)
            info_after_open = self.path.lstat()
            self._require_private(info, stat.S_ISREG)
            if info.st_nlink != 1 or not os.path.samestat(info, info_after_open):
                raise PermissionError("memory database must be a private regular file")
        finally:
            os.close(descriptor)
        self._migrate()

    @staticmethod
    def _require_private(info, is_expected_type):
        if (
            info.st_uid != os.geteuid()
            or info.st_mode & 0o077
            or not is_expected_type(info.st_mode)
        ):
            raise PermissionError("memory storage must be private and owned by this account")

    @contextmanager
    def transaction(self, *, write=False):
        db = sqlite3.connect(self.path, timeout=2, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA secure_delete=ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _migrate(self):
        with self.transaction(write=True) as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > len(MIGRATIONS):
                raise RuntimeError("memory schema is newer than this application")
            for next_version, migration in enumerate(MIGRATIONS[version:], version + 1):
                for statement in migration:
                    db.execute(statement)
                db.execute(f"PRAGMA user_version={next_version}")
