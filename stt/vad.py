import math
import struct

from collections import deque


class VoiceActivityDetector:

    RATE = 16000
    FRAME_MS = 20
    FRAME_BYTES = 640

    def __init__(
        self,
        threshold_dbfs=-45,
        start_frames=3,
        silence_frames=50,
        preroll_frames=25,
    ):

        self.threshold = (
            32768 * 10 ** (threshold_dbfs / 20)
        )

        self.start_frames = start_frames
        self.silence_frames = silence_frames

        self.preroll = deque(maxlen=preroll_frames)

        self.started = False
        self.finished = False

        self.active_count = 0
        self.silent_count = 0

    def active(self, frame):

        if len(frame) != self.FRAME_BYTES:
            raise ValueError("Frame PCM invalido")

        samples = struct.iter_unpack("<h", frame)

        rms = math.sqrt(
            sum(s[0] * s[0] for s in samples)
            / (len(frame) // 2)
        )

        return rms >= self.threshold

    def feed(self, frame):

        if self.finished:
            return []

        active = self.active(frame)

        if not self.started:

            self.preroll.append(frame)

            self.active_count = (
                self.active_count + 1
                if active else 0
            )

            if self.active_count < self.start_frames:
                return []

            self.started = True

            frames = list(self.preroll)

            self.preroll.clear()

            return frames

        self.silent_count = (
            0 if active
            else self.silent_count + 1
        )

        if self.silent_count >= self.silence_frames:
            self.finished = True

        return [frame]
