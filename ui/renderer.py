from datetime import datetime
from PIL import Image, ImageDraw

from .theme import THEMES, font
from .icons import draw_icon, draw_weather_icon
from .weather import load_weather


WIDTH = 480
HEIGHT = 320

WEEKDAYS = (
    "Segunda-feira",
    "Terça-feira",
    "Quarta-feira",
    "Quinta-feira",
    "Sexta-feira",
    "Sábado",
    "Domingo"
)

MONTHS = (
    "janeiro", "fevereiro", "março",
    "abril", "maio", "junho",
    "julho", "agosto", "setembro",
    "outubro", "novembro", "dezembro"
)

STATUS = {
    "ativado": (
        "LUMI ATIVADA",
        "Preparando a escuta"
    ),
    "escutando": (
        "ESCUTANDO",
        "Estou ouvindo você"
    ),
    "processando": (
        "PROCESSANDO",
        "Preparando a resposta"
    ),
    "falando": (
        "FALANDO",
        "Respondendo"
    ),
    "nao_entendi": (
        "NÃO ENTENDI",
        "Por favor, tente novamente"
    ),
    "erro": (
        "ERRO",
        "Não consegui responder"
    )
}


def format_date(now):

    weekday = WEEKDAYS[now.weekday()]
    month = MONTHS[now.month - 1]

    return f"{weekday}, {now.day} de {month}"


def render(state="aguardando", now=None, processing=None):

    now = now or datetime.now()

    visual_state = {
        "ativado": "escutando",
        "nao_entendi": "aguardando",
    }.get(state, state)
    theme = THEMES[visual_state]

    background = theme["background"]
    foreground = theme["foreground"]
    secondary = theme["secondary"]

    image = Image.new(
        "RGB",
        (WIDTH, HEIGHT),
        background
    )

    canvas = ImageDraw.Draw(image)

    def text(value, x, y, size,
             bold=False, mono=False,
             anchor="mm", color=None):

        selected = font(size, bold, mono)

        # Evita cortar textos nas bordas.
        while selected.getlength(value) > WIDTH - 40:
            size -= 1
            selected = font(size, bold, mono)

        canvas.text(
            (x, y),
            value,
            font=selected,
            fill=color or foreground,
            anchor=anchor
        )

    # Identidade visual
    text(
        "LUMI", 24, 28, 24,
        bold=True, anchor="lm"
    )

    if state == "aguardando":

        # Indicador visual de repouso
        canvas.ellipse(
            (444, 21, 456, 33),
            fill="#61e0bd"
        )

        # Relogio digital
        text(
            now.strftime("%H:%M"),
            240, 116, 106,
            bold=True,
            mono=True
        )

        # Calendario
        text(
            format_date(now),
            240, 182, 22,
            color=secondary
        )

        # Separador
        canvas.line(
            (24, 208, 456, 208),
            fill="#64748b",
            width=1
        )

        # Area meteorologica

        weather = load_weather()

        if weather is None:

            text(
                "Brasília",
                240, 245, 24,
                bold=True
            )

            text(
                "Clima indisponível",
                240, 281, 19,
                color=secondary
            )

        else:

            draw_weather_icon(
                canvas,
                weather["icon"],
                56, 253,
                weather["is_day"]
            )

            text(
                f"{weather['temperature']:.0f}°",
                103, 245, 42,
                bold=True,
                anchor="lm"
            )

            condition = weather["condition"]

            condition_size = 17

            while font(condition_size).getlength(
                condition
            ) > 204:
                condition_size -= 1

            text(
                condition,
                24, 299, condition_size,
                anchor="lm",
                color=secondary
            )

            text(
                weather["city"],
                456, 228, 22,
                bold=True,
                anchor="rm"
            )

            if weather["daily_valid"]:

                maximum = weather["maximum"]
                minimum = weather["minimum"]

                text(
                    f"Máx {maximum:.0f}° · "
                    f"Mín {minimum:.0f}°",
                    456, 254, 18,
                    anchor="rm",
                    color=secondary
                )

                text(
                    f"Chuva máx. "
                    f"{weather['rain_probability']}%",
                    456, 278, 18,
                    anchor="rm",
                    color=secondary
                )

            if weather["stale"]:

                text(
                    "Dados desatualizados",
                    456, 305, 14,
                    anchor="rm",
                    color="#facc15"
                )

            else:

                text(
                    f"Dados {weather['display_time']}",
                    456, 305, 14,
                    anchor="rm",
                    color="#94a3b8"
                )

    else:

        # Relogio reduzido durante interacao
        text(
            now.strftime("%H:%M"),
            456, 28, 22,
            bold=True,
            mono=True,
            anchor="rm"
        )

        draw_icon(
            canvas,
            "erro" if state == "nao_entendi" else visual_state,
            240, 112 if state == "processando" else 132,
            foreground
        )

        label, description = STATUS[state]

        if state == "processando" and processing:

            description, elapsed = processing

            text(label, 240, 211, 34, bold=True)

            text(
                description,
                240, 251, 20,
                color=secondary
            )

            text(
                elapsed,
                240, 290, 30,
                bold=True,
                mono=True
            )

        else:

            text(label, 240, 245, 39, bold=True)

            text(
                description,
                240, 285, 19,
                color=secondary
            )

    return image


def draw(fb, state):

    if (fb.layout.width, fb.layout.height) != (480, 320):
        raise ValueError(
            "LUMI UI requer framebuffer 480x320"
        )

    fb.draw(render(state))
