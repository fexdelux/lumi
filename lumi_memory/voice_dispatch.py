"""Transfer an STT result to the local voice coordinator before OVOS dispatch."""

from common.correlation import validate_request_id
from . import voice_ipc


class LocalUtteranceDispatch:
    def __init__(self, path, *, timeout=2):
        self.path = path
        self.timeout = timeout

    def __call__(self, request_id, recognition, cancelled):
        request_id = validate_request_id(request_id)
        if cancelled.is_set():
            return False
        with voice_ipc.connect(self.path, timeout=self.timeout) as connection:
            voice_ipc.send(connection, {
                "phase": "classify",
                "request_id": request_id,
                "transcript": recognition.text,
            })
            reply = voice_ipc.receive(connection)
        if reply.get("request_id") != request_id or reply.get("phase") != "classified":
            raise ValueError("unexpected local classification reply")
        route = reply.get("route")
        if route not in ("guest", "confirm", "private"):
            raise ValueError("invalid local voice route")
        return not cancelled.is_set() and route == "guest"
