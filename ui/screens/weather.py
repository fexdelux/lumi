import sqlite3

from PIL import Image, ImageDraw

from ..theme import font

from ..components import (
    BACKGROUND, PANEL, FOREGROUND,
    SECONDARY, ACCENT, header, button
)

from ..weather_controller import (
    TOGGLE, LOCATION, UPDATE,
    INTERVALS, FILTER, PREVIOUS,
    NEXT, ALL_LETTERS,
    grid_bounds, city_bounds
)


SELECTED = "#136c40"


def fit_text(value, width, size=20):

    value = str(value)

    if font(size).getlength(value) <= width:
        return value

    while (
        len(value) > 1
        and font(size).getlength(value + "...") > width
    ):
        value = value[:-1]

    return value + "..."


def settings(canvas, controller):

    header(canvas, "Clima")

    data = controller.provider.snapshot()

    enabled = data.get("enabled", True)

    canvas.text(
        (24, 98), "Meteorologia",
        font=font(20, bold=True),
        fill=FOREGROUND,
        anchor="lm"
    )

    button(
        canvas, TOGGLE,
        "ON" if enabled else "OFF",
        color=SELECTED if enabled else "#982638",
        size=20
    )

    location = (
        f'{data["city"]} - {data["uf"]}'
    )

    button(
        canvas, LOCATION,
        fit_text(location, 420),
        size=20
    )

    for minutes, bounds in INTERVALS:

        active = (
            data["interval_minutes"] == minutes
        )

        button(
            canvas, bounds,
            f"{minutes} min",
            color=SELECTED if active else PANEL,
            size=18
        )

    last = data["last_update"] or "--"

    status = (
        controller.message
        or f"Última atualização: {last}"
    )

    canvas.text(
        (240, 251),
        status,
        font=font(15),
        fill=ACCENT,
        anchor="mm"
    )

    remaining = controller.remaining_cooldown()

    if remaining > 0 and enabled:

        label = f"Aguarde {remaining} segundos"
        color = "#34465a"

    else:

        label = "Atualizar agora"
        color = PANEL if enabled else "#34465a"

    button(
        canvas, UPDATE,
        label,
        color=color,
        size=19
    )


def states(canvas, controller):

    header(canvas, "Estados")

    config = controller.provider.load()

    for index, state in enumerate(
        controller.location.states()
    ):

        active = state["uf"] == config["uf"]

        button(
            canvas,
            grid_bounds(index),
            state["uf"],
            color=SELECTED if active else PANEL,
            size=19
        )

    canvas.text(
        (240, 292),
        "Selecione uma unidade federativa",
        font=font(16),
        fill=SECONDARY,
        anchor="mm"
    )


def cities(canvas, controller):

    uf = controller.state["uf"]

    header(canvas, f"Municípios - {uf}")

    button(
        canvas, FILTER,
        f'Filtro: {controller.letter or "Todos"}',
        size=17
    )

    data = controller.cities()

    for index, item in enumerate(data["items"]):

        button(
            canvas,
            city_bounds(index),
            fit_text(item["nome"], 426, 17),
            size=17
        )

    if not data["items"]:

        canvas.text(
            (240, 182),
            "Nenhum município encontrado",
            font=font(18),
            fill=SECONDARY,
            anchor="mm"
        )

    button(canvas, PREVIOUS, "<", size=22)
    button(canvas, NEXT, ">", size=22)

    page = data["page"] + 1 if data["pages"] else 0

    canvas.text(
        (240, 290),
        f'{page} / {data["pages"]}',
        font=font(18, bold=True),
        fill=FOREGROUND,
        anchor="mm"
    )


def letters(canvas, controller):

    header(canvas, "Filtro alfabético")

    for index, letter in enumerate(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    ):

        button(
            canvas,
            grid_bounds(index),
            letter,
            color=(
                SELECTED
                if controller.letter == letter
                else PANEL
            ),
            size=20
        )

    button(
        canvas, ALL_LETTERS,
        "Todas as letras",
        size=19
    )


def render_weather(controller):

    image = Image.new(
        "RGB", (480, 320), BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    screens = {
        "weather": settings,
        "weather_states": states,
        "weather_cities": cities,
        "weather_letters": letters
    }

    try:

        screens[controller.page](
            canvas, controller
        )

    except (
        OSError, ValueError, KeyError,
        TypeError, sqlite3.Error
    ) as exc:

        header(canvas, "Clima")

        canvas.text(
            (240, 155),
            "Dados indisponíveis",
            font=font(23, bold=True),
            fill=FOREGROUND,
            anchor="mm"
        )

        print(
            f"WEATHER RENDER: {exc}",
            flush=True
        )

    return image
