"""Authorize a classified voice turn before reading or presenting private data."""

from dataclasses import dataclass
from enum import Enum
from threading import RLock
from time import monotonic

from common.correlation import validate_request_id


class Route(Enum):
    GUEST = "guest"
    CONFIRM = "confirm"
    PRIVATE = "private"


@dataclass(frozen=True)
class VoiceTurn:
    request_id: str
    profile_id: str | None
    route: Route


class VoiceGate:
    """One foreground turn. Call only from trusted local components."""

    def __init__(self, profiles, short_context, *, clock=monotonic, lifetime=120):
        self.profiles = profiles
        self.short_context = short_context
        self.clock = clock
        self.lifetime = lifetime
        self._lock = RLock()
        self._request = None
        self._turn = None
        self._session = None
        self._last_session = None
        self._deadline = 0
        self._recent = {}

    def begin(self, request_id):
        with self._lock:
            request_id = validate_request_id(request_id)
            now = self.clock()
            self._recent = {key: deadline for key, deadline in self._recent.items() if deadline > now}
            if request_id in self._recent or len(self._recent) >= 128:
                return False
            self._request = request_id
            self._deadline = now + self.lifetime
            self._recent[request_id] = self._deadline
            self._turn = None
            self._session = None
            return True

    def classify(self, request_id, candidate, session):
        """A calibrated unique match is a candidate; ambiguity is represented by None."""
        with self._lock:
            if not self._current(request_id) or self._turn is not None:
                return None
            if not candidate:
                self._switch_context(None)
                self._turn = VoiceTurn(request_id, None, Route.GUEST)
            elif self._principal(session) == candidate:
                self._set_private(request_id, candidate, session)
            else:
                self._switch_context(None)
                self._turn = VoiceTurn(request_id, candidate, Route.CONFIRM)
            return self._turn

    def confirm(self, turn, session):
        with self._lock:
            if (
                not self._current(turn.request_id)
                or self._turn is not turn
                or turn.route is not Route.CONFIRM
                or self._principal(session) != turn.profile_id
            ):
                return None
            self._set_private(turn.request_id, turn.profile_id, session)
            return self._turn

    def private_session(self, turn):
        """Check again before retrieval, inference and display."""
        with self._lock:
            if (
                not self._current(turn.request_id)
                or self._turn is not turn
                or turn.route is not Route.PRIVATE
            ):
                return None
            if self._principal(self._session) != turn.profile_id:
                self.cancel()
                return None
            return self._session

    def cancel(self):
        with self._lock:
            self._request = None
            self._turn = None
            self._session = None
            self._switch_context(None)

    def _current(self, request_id):
        return self._request == request_id and self.clock() < self._deadline

    def _principal(self, session):
        with self.profiles.storage.transaction() as db:
            return self.profiles.principal(db, session, channel="lcd")

    def _set_private(self, request_id, profile_id, session):
        self._switch_context(session)
        self._session = session
        self._turn = VoiceTurn(request_id, profile_id, Route.PRIVATE)

    def _switch_context(self, session):
        if self._last_session != session:
            self.short_context.clear("lcd")
            self._last_session = session
