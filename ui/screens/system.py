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

from ..providers.system import SystemProvider


provider = SystemProvider()

REBOOT_BUTTON = (12, 270, 234, 310)
SHUTDOWN_BUTTON = (246, 270, 468, 310)


def metric(canvas, x, y, title, value,
           progress=None, color=FOREGROUND):

    canvas.rounded_rectangle(
        (x, y, x+222, y+73),
        radius=10,
        fill=PANEL
    )

    canvas.text(
        (x+12, y+16),
        title,
        font=font(16),
        fill=SECONDARY,
        anchor="lm"
    )

    selected = font(23, bold=True)

    size = 23

    while selected.getlength(value) > 198:
        size -= 1
        selected = font(size, bold=True)

    canvas.text(
        (x+12, y+43),
        value,
        font=selected,
        fill=color,
        anchor="lm"
    )

    if progress is not None:

        progress = max(0, min(100, progress))

        canvas.rounded_rectangle(
            (x+12, y+59, x+210, y+64),
            radius=2,
            fill="#40566d"
        )

        if progress > 0:

            canvas.rounded_rectangle(
                (
                    x+12,
                    y+59,
                    x+12+round(198*progress/100),
                    y+64
                ),
                radius=2,
                fill=ACCENT
            )


def power_status(power):

    if power is None:
        return (
            "Alimentação indisponível",
            SECONDARY
        )

    if power["undervoltage"]:
        return (
            "Subtensão ativa!",
            "#f87171"
        )

    if power["throttled"]:
        return (
            "Throttling ativo!",
            "#f87171"
        )

    if power["undervoltage_history"]:
        return (
            "Histórico de subtensão",
            "#facc15"
        )

    if power["throttled_history"]:
        return (
            "Histórico de throttling",
            "#facc15"
        )

    if power["raw"] != "0x0":
        return (
            f"Alerta: {power['raw']}",
            "#facc15"
        )

    return (
        "Alimentação normal",
        ACCENT
    )


def render_system():

    data = provider.snapshot()

    image = Image.new(
        "RGB",
        (480, 320),
        BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    header(canvas, "Sistema")

    cpu = data["cpu"]

    metric(
        canvas, 12, 76,
        "CPU",
        f"{cpu}%" if cpu is not None else "--%",
        progress=cpu
    )

    memory = data["memory"]

    metric(
        canvas, 246, 76,
        "Memória RAM",
        f"{memory['used']} / {memory['total']} MiB",
        progress=memory["percent"]
    )

    temp = data["temperature"]

    temp_color = FOREGROUND

    if temp is not None:

        if temp >= 80:
            temp_color = "#f87171"

        elif temp >= 70:
            temp_color = "#facc15"

        temp_text = (
            f"{temp:.1f}".replace(".", ",")
            + "°C"
        )

    else:
        temp_text = "--°C"

    metric(
        canvas, 12, 157,
        "Temperatura",
        temp_text,
        color=temp_color
    )

    metric(
        canvas, 246, 157,
        "Tempo ativo",
        data["uptime"]
    )

    message, color = power_status(
        data["power"]
    )

    canvas.ellipse(
        (17, 243, 29, 255),
        fill=color
    )

    canvas.text(
        (37, 249),
        message,
        font=font(17, bold=True),
        fill=color,
        anchor="lm"
    )

    button(
        canvas,
        REBOOT_BUTTON,
        "Reiniciar",
        size=19
    )

    button(
        canvas,
        SHUTDOWN_BUTTON,
        "Desligar",
        color="#982638",
        size=19
    )

    return image
