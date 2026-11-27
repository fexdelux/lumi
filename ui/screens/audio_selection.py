from PIL import Image, ImageDraw

from ..theme import font

from ..components import (
    BACKGROUND, PANEL, FOREGROUND,
    SECONDARY, ACCENT, header, button
)

from ..audio_selection_controller import (
    ROWS, PREVIOUS, NEXT, REFRESH
)


def render_audio_selection(controller):

    image = Image.new(
        "RGB", (480, 320), BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    selection = controller.selection

    header(
        canvas,
        "Microfones"
        if selection.direction == "input"
        else "Alto-falantes"
    )

    for bounds, item in zip(
        ROWS, selection.visible()
    ):

        x, y, right, bottom = bounds

        selected = selection.is_selected(item)

        canvas.rounded_rectangle(
            bounds,
            radius=10,
            fill="#136c40" if selected else PANEL
        )

        name = item["id"] or "Automatico"

        if len(name) > 28:
            name = name[:25] + "..."

        canvas.text(
            (x + 16, y + 19),
            name,
            font=font(19, bold=True),
            fill=FOREGROUND,
            anchor="lm"
        )

        subtitle = (
            "Selecionar quando houver apenas um"
            if item["id"] is None
            else f"ALSA - Device {item['device']}"
        )

        canvas.text(
            (x + 16, y + 42),
            subtitle,
            font=font(14),
            fill=SECONDARY,
            anchor="lm"
        )

        if selected:

            canvas.text(
                (right - 16, (y + bottom) // 2),
                "OK",
                font=font(15, bold=True),
                fill=ACCENT,
                anchor="rm"
            )

    button(canvas, PREVIOUS, "<", size=20)
    button(canvas, NEXT, ">", size=20)
    button(canvas, REFRESH, "Atual.", size=15)

    canvas.text(
        (190, 292),
        f"{selection.index + 1}/{selection.total_pages}",
        font=font(19),
        fill=FOREGROUND,
        anchor="mm"
    )

    if controller.message:

        canvas.rectangle(
            (12, 49, 468, 72),
            fill=BACKGROUND
        )

        canvas.text(
            (240, 60),
            controller.message,
            font=font(13),
            fill="#f4bf35",
            anchor="mm"
        )

    return image
