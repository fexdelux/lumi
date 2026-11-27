from PIL import Image, ImageDraw

from ..theme import font
from ..icons import draw_menu_icon

from ..navigation import MENUS, TITLES

from ..components import (
    BACKGROUND,
    PANEL,
    FOREGROUND,
    SECONDARY,
    header
)


def render_settings(page):

    image = Image.new(
        "RGB",
        (480, 320),
        BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    header(canvas, TITLES[page])

    if page == "settings":

        for key, label, bounds in MENUS:

            x1, y1, x2, y2 = bounds
            x = (x1+x2)//2

            canvas.rounded_rectangle(
                bounds,
                radius=12,
                fill=PANEL
            )

            draw_menu_icon(
                canvas,
                key,
                x,
                y1+37
            )

            canvas.text(
                (x, y2-21),
                label,
                font=font(
                    18 if key == "applications"
                    else 22,
                    bold=True
                ),
                fill=FOREGROUND,
                anchor="mm"
            )

    else:

        draw_menu_icon(
            canvas, page, 240, 140
        )

        canvas.text(
            (240, 208),
            TITLES[page],
            font=font(30, bold=True),
            fill=FOREGROUND,
            anchor="mm"
        )

        canvas.text(
            (240, 250),
            "Em desenvolvimento",
            font=font(19),
            fill=SECONDARY,
            anchor="mm"
        )

    return image
