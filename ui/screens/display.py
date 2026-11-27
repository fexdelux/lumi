from PIL import Image, ImageDraw

from ..theme import font

from ..components import (
    BACKGROUND,
    PANEL,
    FOREGROUND,
    SECONDARY,
    ACCENT,
    header,
    button
)


MINUS_BUTTON = (20, 122, 90, 182)
PLUS_BUTTON = (390, 122, 460, 182)
RESET_BUTTON = (120, 262, 360, 308)


def render_display(provider):

    image = Image.new(
        "RGB", (480, 320), BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    header(canvas, "Tela")

    value = provider.brightness

    canvas.text(
        (24, 91),
        "Luminosidade",
        font=font(23, bold=True),
        fill=FOREGROUND,
        anchor="lm"
    )

    canvas.text(
        (456, 91),
        f"{value}%",
        font=font(27, bold=True),
        fill=ACCENT,
        anchor="rm"
    )

    button(
        canvas,
        MINUS_BUTTON,
        "-",
        size=36
    )

    button(
        canvas,
        PLUS_BUTTON,
        "+",
        size=36
    )

    canvas.rounded_rectangle(
        (110, 143, 370, 161),
        radius=9,
        fill="#40566d"
    )

    canvas.rounded_rectangle(
        (
            110, 143,
            110 + round(260 * value / 100),
            161
        ),
        radius=9,
        fill=ACCENT
    )

    canvas.text(
        (110, 182),
        "20%",
        font=font(15),
        fill=SECONDARY,
        anchor="lm"
    )

    canvas.text(
        (370, 182),
        "100%",
        font=font(15),
        fill=SECONDARY,
        anchor="rm"
    )

    canvas.line(
        (24, 204, 456, 204),
        fill="#34465a"
    )

    canvas.text(
        (24, 224),
        "Controle por software",
        font=font(17),
        fill=SECONDARY,
        anchor="lm"
    )

    canvas.text(
        (456, 224),
        "480 x 320",
        font=font(17),
        fill=SECONDARY,
        anchor="rm"
    )

    canvas.text(
        (24, 244),
        "Preferencia salva automaticamente",
        font=font(15),
        fill=ACCENT,
        anchor="lm"
    )

    button(
        canvas,
        RESET_BUTTON,
        "Restaurar padrão",
        size=18
    )

    return image
