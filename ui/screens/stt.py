from PIL import Image, ImageDraw

from ..theme import font

from ..components import (
    BACKGROUND, PANEL, FOREGROUND,
    SECONDARY, ACCENT, header, button,
)

from ..stt_controller import (
    ENABLED, MINUS, PLUS, DIAGNOSTIC,
)


def render_stt(controller):

    image = Image.new(
        "RGB", (480, 320), BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    header(canvas, "Reconhecimento (STT)")

    def text(value, x, y, size=18,
             color=FOREGROUND, anchor="lm"):

        canvas.text(
            (x, y), value,
            font=font(size),
            fill=color,
            anchor=anchor,
        )

    def row(bounds, label, value):

        canvas.rounded_rectangle(
            bounds,
            radius=8,
            fill=PANEL,
        )

        x1, y1, x2, y2 = bounds
        y = (y1 + y2) // 2

        text(label, x1 + 12, y)
        text(value, x2 - 12, y, 18, ACCENT, "rm")

    try:

        data = controller.snapshot()

    except (OSError, ValueError):

        text(
            "Configuracao STT invalida",
            240, 155, 22, "#f87171", "mm"
        )

        return image

    row(
        ENABLED,
        "Reconhecimento de voz",
        "Ativado" if data["enabled"]
        else "Desativado",
    )

    row(
        (12, 128, 468, 174),
        "Motor principal",
        "Vosk - PT-BR",
    )

    button(canvas, MINUS, "-", size=26)
    button(canvas, PLUS, "+", size=26)

    text(
        "Tempo de escuta",
        240, 195, 17, SECONDARY, "mm"
    )

    text(
        f'{data["capture_seconds"]} segundos',
        240, 222, 23, ACCENT, "mm"
    )

    row(
        DIAGNOSTIC,
        "Log de transcricoes STT",
        "Ativado" if data["diagnostic_log"]
        else "Desativado",
    )

    text(
        controller.message or "Preferencias de escuta",
        240, 305, 14, SECONDARY, "mm"
    )

    return image
