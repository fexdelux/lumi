import math
import struct
import wave

from pathlib import Path
from tempfile import TemporaryDirectory

from .playback import AudioPlayback
from .resources import resource_lock


def play_activation_beep(cancel):
    """Play a short, locally generated cue on the configured output."""
    rate = 16000
    count = rate * 120 // 1000
    fade = rate * 8 // 1000
    amplitude = 4915
    step = math.tau * 880 / rate
    samples = b"".join(
        struct.pack(
            "<h", int(amplitude * min(1, i / fade, (count - 1 - i) / fade)
                      * math.sin(step * i))
        )
        for i in range(count)
    )

    with TemporaryDirectory(prefix="lumi-activation-") as directory:
        path = Path(directory) / "beep.wav"
        with wave.open(str(path), "wb") as audio:
            audio.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            audio.writeframes(samples)

        with resource_lock("audio", cancel=cancel, timeout=2):
            AudioPlayback().play(path, timeout=3, cancel=cancel, reconnect=False)
