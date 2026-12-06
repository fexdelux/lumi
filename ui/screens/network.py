from PIL import Image, ImageDraw

from ..theme import font
from ..icons import draw_menu_icon

from ..components import (
    BACKGROUND,
    PANEL,
    FOREGROUND,
    SECONDARY,
    ACCENT,
    header,
    button
)

WIFI_BUTTON = (12, 269, 229, 310)
DETAILS_BUTTON = (245, 269, 468, 310)


def information(canvas, y, label, value):

    value = str(value or "--")

    canvas.text(
        (24, y),
        label,
        font=font(17),
        fill=SECONDARY,
        anchor="lm"
    )

    size = 17

    while font(size).getlength(value) > 270:
        size -= 1

        if size <= 10:
            break

    if font(size).getlength(value) > 270:
        while (
            len(value) > 1
            and font(size).getlength(value + "...") > 270
        ):
            value = value[:-1]

        value += "..."

    canvas.text(
        (456, y),
        value,
        font=font(size),
        fill=FOREGROUND,
        anchor="rm"
    )

    canvas.line(
        (24, y+15, 456, y+15),
        fill="#34465a"
    )


def render_network(provider, *, details=False, message=""):

    data = provider.snapshot()

    image = Image.new(
        "RGB", (480, 320), BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    if details:

        header(canvas, "Detalhes da rede")

        dns = data["dns"]

        rows = [
            ("Interface", data["interface"]),
            ("IPv4", data["ipv4"]),
            ("Gateway", data["gateway"]),
            ("MAC", data["mac"]),
            ("DNS 1", dns[0] if dns else None),
            ("DNS 2", dns[1] if len(dns) > 1 else None)
        ]

        for index, (label, value) in enumerate(rows):

            information(
                canvas,
                88 + index * 34,
                label,
                value
            )

        return image

    header(canvas, "Rede")

    connected = data["connected"]

    if data["wifi_enabled"] is False:

        status = "Wi-Fi desligado"
        color = SECONDARY

    elif not data["available"]:

        status = "Rede indisponível"
        color = "#facc15"

    elif connected:

        status = "Wi-Fi conectado"
        color = ACCENT

    else:

        status = "Wi-Fi desconectado"
        color = "#f87171"

    canvas.rounded_rectangle(
        (12, 76, 468, 152),
        radius=12,
        fill=PANEL
    )

    draw_menu_icon(
        canvas, "network", 48, 109
    )

    canvas.text(
        (88, 94),
        status,
        font=font(19, bold=True),
        fill=color,
        anchor="lm"
    )

    ssid = data["ssid"] or "--"

    while (
        len(ssid) > 1
        and font(16).getlength(ssid) > 280
    ):
        ssid = ssid[:-1]

    canvas.text(
        (88, 120),
        ssid,
        font=font(16),
        fill=SECONDARY,
        anchor="lm"
    )

    signal = data["signal"]

    if signal is not None:

        canvas.text(
            (454, 96),
            f"{signal}%",
            font=font(25, bold=True),
            fill=color,
            anchor="rm"
        )

        canvas.rounded_rectangle(
            (88, 137, 454, 143),
            radius=3,
            fill="#40566d"
        )

        if signal > 0:

            canvas.rounded_rectangle(
                (
                    88, 137,
                    88 + round(366 * signal / 100),
                    143
                ),
                radius=3,
                fill=color
            )

    ipv4 = data["ipv4"]

    if ipv4:
        ipv4 = ipv4.split("/")[0]

    ethernet = {
        "up": "Conectada",
        "down": "Desconectada",
        "lowerlayerdown": "Desconectada"
    }.get(
        data["ethernet"],
        "Indisponível"
    )

    information(canvas, 169, "IPv4", ipv4)

    information(
        canvas, 199,
        "Gateway", data["gateway"]
    )

    information(
        canvas, 229,
        "Ethernet", ethernet
    )

    if message:
        canvas.text(
            (24, 256), message, font=font(14), fill="#facc15", anchor="lm"
        )

    wifi_enabled = data["wifi_enabled"]
    button(
        canvas, WIFI_BUTTON,
        {True: "Desligar Wi-Fi", False: "Ligar Wi-Fi"}.get(
            wifi_enabled, "Wi-Fi indisponível"
        ),
        color="#475569" if wifi_enabled is None else PANEL,
        size=17,
    )
    button(canvas, DETAILS_BUTTON, "Mais informações", size=17)

    return image
