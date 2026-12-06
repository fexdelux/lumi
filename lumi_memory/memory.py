"""Explicit, scoped durable facts and typed preferences."""
from dataclasses import dataclass
import json
import re
from uuid import uuid4


_WORD = re.compile(r"[^\W_]+")
_WINDOW = 64
_TYPES = {str, bool, int}


@dataclass(frozen=True)
class Memory:
    id: str
    category: str
    name: str
    value: str | bool | int
    source: str
    priority: int
    updated_at: int
    shared: bool


class Memories:
    def __init__(self, profiles):
        self.profiles = profiles
        self.storage = profiles.storage

    def _owner(self, db, session, channel):
        owner = self.profiles.principal(db, session, channel=channel)
        if owner is None:
            raise PermissionError("operation requires a verified profile")
        return owner

    def save(self, session, *, channel, name, value, category, source, priority=0):
        name = name.strip()
        source = source.strip()
        if not (
            category in {"fact", "preference"}
            and (type(value) is str if category == "fact" else type(value) in _TYPES)
            and 1 <= len(name) <= 80
            and 1 <= len(source) <= 256
            and type(priority) is int and 0 <= priority <= 5
        ):
            raise ValueError("invalid memory record")
        if isinstance(value, str) and not value.strip():
            raise ValueError("invalid memory value")
        encoded = json.dumps(value, ensure_ascii=False)
        if len(encoded) > 1024:
            raise ValueError("memory value exceeds the storage budget")
        with self.storage.transaction(write=True) as db:
            owner = self._owner(db, session, channel)
            db.execute(
                """DELETE FROM memory_grants WHERE memory_id IN (
                       SELECT id FROM memories WHERE owner=? AND category=? AND name=?
                   )""",
                (owner, category, name),
            )
            result = db.execute(
                """INSERT INTO memories(id, owner, category, name, value, source, priority, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(owner, category, name) DO UPDATE SET
                       value=excluded.value, source=excluded.source,
                       priority=excluded.priority, updated_at=excluded.updated_at
                   RETURNING id""",
                (str(uuid4()), owner, category, name, encoded, source,
                 priority, int(self.profiles.clock())),
            ).fetchone()
            return result[0]

    def delete(self, session, *, channel, record_id):
        with self.storage.transaction(write=True) as db:
            owner = self._owner(db, session, channel)
            return db.execute("DELETE FROM memories WHERE id=? AND owner=?",
                              (record_id, owner)).rowcount == 1

    def membership(self, session, *, channel, enabled):
        if type(enabled) is not bool:
            raise ValueError("membership requires explicit consent")
        with self.storage.transaction(write=True) as db:
            owner = self._owner(db, session, channel)
            if enabled:
                db.execute("INSERT OR IGNORE INTO household_members VALUES (?)", (owner,))
            else:
                db.execute("DELETE FROM household_members WHERE profile_id=?", (owner,))
                db.execute(
                    "DELETE FROM memory_grants WHERE memory_id IN (SELECT id FROM memories WHERE owner=?)",
                    (owner,),
                )

    def share(self, session, *, channel, record_id, recipient, enabled):
        if type(enabled) is not bool:
            raise ValueError("sharing requires explicit consent")
        with self.storage.transaction(write=True) as db:
            owner = self._owner(db, session, channel)
            owns = db.execute("SELECT 1 FROM memories WHERE id=? AND owner=?",
                              (record_id, owner)).fetchone()
            if not owns:
                return False
            if not enabled:
                return db.execute("DELETE FROM memory_grants WHERE memory_id=? AND member_id=?",
                                  (record_id, recipient)).rowcount == 1
            members = db.execute(
                "SELECT count(*) FROM household_members WHERE profile_id IN (?, ?)",
                (owner, recipient),
            ).fetchone()[0]
            if members != 2:
                return False
            db.execute("INSERT OR IGNORE INTO memory_grants VALUES (?, ?)", (record_id, recipient))
            return True

    def retrieve(self, session, *, channel, query="", limit=8):
        if type(limit) is not int or not 1 <= limit <= 16:
            raise ValueError("invalid retrieval limit")
        with self.storage.transaction() as db:
            owner = self.profiles.principal(db, session, channel=channel)
            if owner is None:
                return []
            rows = db.execute(
                """SELECT id, category, name, value, source, priority, updated_at, owner<>? AS shared
                   FROM memories WHERE owner=? OR id IN (
                       SELECT memory_id FROM memory_grants WHERE member_id=?
                   )
                   ORDER BY updated_at DESC, id LIMIT ?""",
                (owner, owner, owner, _WINDOW),
            ).fetchall()
        words = set(_WORD.findall(query[:1024].casefold()))

        def score(row):
            text = f"{row['name']} {row['value']}".casefold()
            matches = len(words.intersection(_WORD.findall(text)))
            return (-matches, -row["priority"], -row["updated_at"], row["id"])

        relevant = sorted(rows, key=score)
        if words:
            relevant = [row for row in relevant if score(row)[0] < 0]
        return [
            Memory(row["id"], row["category"], row["name"], json.loads(row["value"]),
                   row["source"], row["priority"], row["updated_at"], bool(row["shared"]))
            for row in relevant[:limit]
        ]
