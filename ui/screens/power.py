from PIL import Image, ImageDraw

from ..theme import font

from ..components import (
    BACKGROUND,
    PANEL,
    FOREGROUND,
    SECONDARY,
    button
)


CANCEL_BUTTON = (24, 200, 228, 252)
CONFIRM_BUTTON = (252, 200, 456, 252)


def render_power(action):

    image = Image.new(
        "RGB", (480, 320), BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    label = (
        "Reiniciar"
        if action == "reboot"
        else "Desligar"
    )

    canvas.rounded_rectangle(
        (12, 12, 468, 308),
        radius=16,
        fill=PANEL
    )

    canvas.arc(
        (217, 31, 263, 77),
        -45, 225,
        fill="#f87171",
        width=5
    )

    canvas.line(
        (240, 25, 240, 52),
        fill="#f87171",
        width=5
    )

    canvas.text(
        (240, 112),
        f"{label} a LUMI?",
        font=font(27, bold=True),
        fill=FOREGROUND,
        anchor="mm"
    )

    canvas.text(
        (240, 152),
        "O sistema sera encerrado",
        font=font(19),
        fill=SECONDARY,
        anchor="mm"
    )

    canvas.text(
        (240, 178),
        "com seguranca.",
        font=font(19),
        fill=SECONDARY,
        anchor="mm"
    )

    button(
        canvas,
        CANCEL_BUTTON,
        "Cancelar",
        color="#40566d",
        size=21
    )

    button(
        canvas,
        CONFIRM_BUTTON,
        label,
        color="#982638",
        size=21
    )

    return image
