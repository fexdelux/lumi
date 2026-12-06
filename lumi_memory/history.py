"""Transactional opt-in conversation history for verified local interactions."""
from uuid import UUID, uuid4

from .profiles import _session_key


class History:
    def __init__(self, profiles):
        self.profiles = profiles
        self.storage = profiles.storage

    def begin(self, session, *, channel):
        with self.storage.transaction(write=True) as db:
            owner = self.profiles.principal(db, session, channel=channel)
            days = self._retention(db, owner)
            if not days:
                return None
            now = int(self.profiles.clock())
            self._prune(db, owner, now - days * 86400)
            conversation = str(uuid4())
            db.execute(
                """INSERT INTO conversations(id, profile_id, channel, session_key, started_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (conversation, owner, channel, _session_key(session), now),
            )
            return conversation

    def consent(self, session, *, channel, days):
        if type(days) is not int or not 0 <= days <= 365:
            raise ValueError("history retention must be 0 to 365 days")
        with self.storage.transaction(write=True) as db:
            owner = self.profiles.principal(db, session, channel=channel)
            if owner is None:
                raise PermissionError("history settings require a verified profile")
            db.execute("UPDATE profiles SET history_days=? WHERE id=?", (days, owner))
            if days == 0:
                db.execute("DELETE FROM conversations WHERE profile_id=?", (owner,))
            else:
                self._prune(db, owner, int(self.profiles.clock()) - days * 86400)

    def append(self, session, *, channel, conversation, request_id, role, content):
        if role not in {"user", "assistant"} or not 1 <= len(content) <= 4096:
            raise ValueError("invalid history message")
        request = str(UUID(request_id))
        with self.storage.transaction(write=True) as db:
            owner = self.profiles.principal(db, session, channel=channel)
            days = self._retention(db, owner)
            if not days:
                return False
            now = int(self.profiles.clock())
            self._prune(db, owner, now - days * 86400)
            cursor = db.execute(
                """INSERT INTO messages(conversation_id, request_id, role, content, created_at)
                   SELECT id, ?, ?, ?, ? FROM conversations
                   WHERE id=? AND profile_id=? AND channel=? AND session_key=?
                   ON CONFLICT(conversation_id, request_id, role) DO NOTHING""",
                (request, role, content, now, conversation, owner, channel, _session_key(session)),
            )
            return cursor.rowcount == 1

    def recent(self, session, *, channel, conversation, limit=8):
        if not 1 <= limit <= 32:
            raise ValueError("history limit must be 1 to 32")
        with self.storage.transaction() as db:
            owner = self.profiles.principal(db, session, channel=channel)
            days = self._retention(db, owner)
            if not days:
                return []
            return [tuple(row) for row in reversed(db.execute(
                """SELECT m.role, m.content FROM messages m
                   JOIN conversations c ON c.id=m.conversation_id
                   WHERE c.id=? AND c.profile_id=? AND c.channel=? AND c.session_key=? AND m.created_at>?
                   ORDER BY m.created_at DESC, m.rowid DESC LIMIT ?""",
                (conversation, owner, channel, _session_key(session),
                 int(self.profiles.clock()) - days * 86400, limit),
            ).fetchall())]

    def delete(self, session, *, channel, conversation=None):
        """Delete one conversation or all history belonging to the verified profile."""
        with self.storage.transaction(write=True) as db:
            owner = self.profiles.principal(db, session, channel=channel)
            if owner is None:
                raise PermissionError("history deletion requires a verified profile")
            if conversation is None:
                return db.execute("DELETE FROM conversations WHERE profile_id=?", (owner,)).rowcount
            return db.execute(
                "DELETE FROM conversations WHERE profile_id=? AND id=?", (owner, conversation)
            ).rowcount

    def list_conversations(self, session, *, channel):
        with self.storage.transaction() as db:
            owner = self.profiles.principal(db, session, channel=channel)
            days = self._retention(db, owner)
            if not days:
                return []
            cutoff = int(self.profiles.clock()) - days * 86400
            return [tuple(row) for row in db.execute(
                """SELECT c.id, c.started_at FROM conversations c WHERE c.profile_id=?
                   AND EXISTS (SELECT 1 FROM messages m
                               WHERE m.conversation_id=c.id AND m.created_at>?)
                   ORDER BY c.started_at DESC, c.id LIMIT 16""",
                (owner, cutoff),
            )]

    @staticmethod
    def _retention(db, owner):
        row = db.execute("SELECT history_days FROM profiles WHERE id=?", (owner,)).fetchone()
        return row[0] if row else 0

    @staticmethod
    def _prune(db, owner, cutoff):
        db.execute(
            """DELETE FROM messages WHERE created_at<=? AND conversation_id IN
               (SELECT id FROM conversations WHERE profile_id=?)""",
            (cutoff, owner),
        )
        db.execute(
            """DELETE FROM conversations WHERE profile_id=? AND started_at<=?
               AND NOT EXISTS (SELECT 1 FROM messages WHERE conversation_id=conversations.id)""",
            (owner, cutoff),
        )
