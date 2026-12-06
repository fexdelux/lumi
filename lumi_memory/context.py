"""Bounded context construction. Only trusted callers can supply a session."""
from collections import deque
from dataclasses import dataclass
import json
from threading import RLock


@dataclass(frozen=True)
class Turn:
    role: str
    content: str


class ShortContext:
    def __init__(self, profiles):
        self.profiles = profiles
        self._lock = RLock()
        self._active = {}
        self._turns = {}

    def clear(self, channel):
        with self._lock:
            self._active.pop(channel, None)
            self._turns.pop(channel, None)

    def record(self, session, *, channel, turn):
        if turn.role not in {"user", "assistant"} or not 1 <= len(turn.content) <= 4096:
            raise ValueError("invalid context turn")
        with self._lock:
            if self._check(session, channel):
                self._turns[channel].append(turn)

    def recent(self, session, *, channel):
        with self._lock:
            return tuple(self._turns[channel]) if self._check(session, channel) else ()

    def _check(self, session, channel):
        with self.profiles.storage.transaction() as db:
            owner = self.profiles.principal(db, session, channel=channel)
        if owner is None:
            self.clear(channel)
            return False
        if self._active.get(channel) != session:
            self._active[channel] = session
            self._turns[channel] = deque(maxlen=6)
        return True


class ContextBuilder:
    """Cap encoded bytes conservatively for the installed 512-token context."""

    def __init__(self, profiles, memories, short_context):
        self.profiles = profiles
        self.memories = memories
        self.short_context = short_context

    def build(self, session, *, channel, query):
        # Reserve room for the original prompt and generated answer. Integration
        # must also measure the model's own template and context overhead.
        budget = min(160, max(0, 256 - len(query.encode("utf-8"))))
        if budget < 16:
            return ""
        facts = self.memories.retrieve(session, channel=channel, query=query, limit=4)
        turns = self.short_context.recent(session, channel=channel)
        parts = [
            json.dumps([record.category, record.name, record.value], ensure_ascii=False)
            for record in facts
        ]
        parts.extend(json.dumps([turn.role, turn.content], ensure_ascii=False)
                     for turn in reversed(turns))
        selected = []
        for part in parts:
            size = len(part.encode("utf-8")) + 1
            if size <= budget:
                selected.append(part)
                budget -= size
        with self.profiles.storage.transaction() as db:
            if self.profiles.principal(db, session, channel=channel) is None:
                return ""
        return "\n".join(selected)
