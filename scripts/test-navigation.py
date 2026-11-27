import sys

from pathlib import Path
from queue import Queue, Empty

HOME = Path.home()

sys.path.insert(0, str(HOME / "lumi"))
sys.path.insert(
    0, str(HOME / "LCD-show/lumi-lcd")
)

from PIL import ImageDraw
from framebuffer import Framebuffer

from ui.touch import TouchReader
from ui.navigation import Navigation
from ui.renderer import render
from ui.icons import draw_gear
from ui.screens.settings import render_settings


events = Queue()
reader = TouchReader(events)
navigation = Navigation()


def redraw(fb):

    if navigation.page == "home":

        image = render("aguardando")

        canvas = ImageDraw.Draw(image)

        canvas.rectangle(
            (400, 0, 479, 65),
            fill="#101e30"
        )

        draw_gear(
            canvas, 444, 30, "#e2e8f0"
        )

    else:

        image = render_settings(
            navigation.page
        )

    fb.draw(image)

    print(
        f"Tela: {navigation.page}",
        flush=True
    )


reader.start()

try:

    with Framebuffer("/dev/fb1") as fb:

        redraw(fb)

        while reader.is_alive():

            try:
                _, x, y = events.get(timeout=1)
            except Empty:
                continue

            print(f"Touch: {x}, {y}")

            if navigation.handle_touch(x, y):
                redraw(fb)

except KeyboardInterrupt:
    pass

finally:
    reader.stop()
    reader.join(timeout=2)
