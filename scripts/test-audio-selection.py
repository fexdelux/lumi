import sys
import json
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from ui.providers.audio import AudioProvider

audio = AudioProvider()

print(json.dumps({
    "selection": audio.selector.snapshot(),
    "mixer": audio.snapshot()
}, indent=2))
