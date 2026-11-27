import sys
from pathlib import Path
from time import sleep

HOME = Path.home()

sys.path.insert(0, str(HOME / "lumi"))
sys.path.insert(0, str(HOME / "LCD-show/lumi-lcd"))

from framebuffer import Framebuffer
from ui.renderer import draw


states = (
    "aguardando",
    "escutando",
    "processando",
    "falando",
    "erro",
    "aguardando"
)

with Framebuffer("/dev/fb1") as fb:

    for state in states:

        print(f"LUMI UI: {state}", flush=True)

        draw(fb, state)

        sleep(5)

print("LUMI UI: teste concluído")
