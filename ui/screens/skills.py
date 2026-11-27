from PIL import Image, ImageDraw

from ..theme import font

from ..components import (
    BACKGROUND, PANEL, FOREGROUND,
    SECONDARY, ACCENT, header, button
)

from ..skills_controller import (
    REFRESH, PREVIOUS, NEXT,
    skill_bounds
)


def fit_text(value, width, size=17, bold=False):

    value = str(value or "--")

    selected_font = font(size, bold=bold)

    if selected_font.getlength(value) <= width:
        return value

    while (
        len(value) > 1
        and selected_font.getlength(value + "...") > width
    ):
        value = value[:-1]

    return value + "..."


def render_list(canvas, controller):

    header(canvas, "Apps e Skills")

    data = controller.snapshot()

    canvas.text(
        (16, 85),
        f"Instaladas: {data['total']}"
        if data["available"]
        else "Inventário indisponível",
        font=font(18, bold=True),
        fill=FOREGROUND,
        anchor="lm"
    )

    core = data["core_running"]

    if core is True:
        status = "Core ativo"
        color = ACCENT

    elif core is False:
        status = "Core inativo"
        color = "#f4bf35"

    else:
        status = "Core desconhecido"
        color = SECONDARY

    canvas.text(
        (464, 85),
        status,
        font=font(15),
        fill=color,
        anchor="rm"
    )

    if data["loading"] and not data["available"]:

        canvas.text(
            (240, 180),
            "Consultando skills...",
            font=font(19),
            fill=SECONDARY,
            anchor="mm"
        )

    elif not data["available"]:

        canvas.text(
            (240, 180),
            "Falha na consulta de skills",
            font=font(19),
            fill=SECONDARY,
            anchor="mm"
        )

    elif not data["skills"]:

        canvas.text(
            (240, 180),
            "Nenhuma skill instalada",
            font=font(19),
            fill=SECONDARY,
            anchor="mm"
        )

    if data["stale"]:

        canvas.text(
            (240, 102),
            "Inventario desatualizado",
            font=font(12),
            fill="#f4bf35",
            anchor="mm"
        )

    for index, skill in enumerate(controller.items()):

        bounds = skill_bounds(index)

        x, y, right, bottom = bounds

        canvas.rounded_rectangle(
            bounds, radius=8, fill=PANEL
        )

        canvas.text(
            (x + 12, y + 13),
            fit_text(skill["name"], 330, 18, True),
            font=font(18, bold=True),
            fill=FOREGROUND,
            anchor="lm"
        )

        canvas.text(
            (x + 12, y + 33),
            fit_text(skill["description"], 350, 14),
            font=font(14),
            fill=SECONDARY,
            anchor="lm"
        )

        canvas.text(
            (right - 12, y + 13),
            fit_text(skill["version"], 90, 14),
            font=font(14),
            fill=ACCENT,
            anchor="rm"
        )

        canvas.text(
            (right - 12, y + 33),
            ">",
            font=font(18),
            fill=ACCENT,
            anchor="rm"
        )

    button(
        canvas, REFRESH,
        "Consultando..."
        if data["loading"]
        else "Tentar novamente"
        if data["stale"]
        else "Atualizar",
        size=15 if data["stale"] else 17
    )

    button(
        canvas, PREVIOUS, "<",
        color=PANEL if controller.page_number > 0
        else "#34465a",
        size=21
    )

    pages = controller.pages()

    button(
        canvas, NEXT, ">",
        color=PANEL
        if controller.page_number + 1 < pages
        else "#34465a",
        size=21
    )

    current = controller.page_number + 1 if pages else 0

    canvas.text(
        (324, 289),
        f"{current} / {pages}",
        font=font(17),
        fill=FOREGROUND,
        anchor="mm"
    )


def render_details(canvas, controller):

    header(canvas, "Detalhes da skill")

    skill = controller.selected

    if not skill:
        return

    canvas.text(
        (24, 91),
        fit_text(skill["name"], 432, 23, True),
        font=font(23, bold=True),
        fill=FOREGROUND,
        anchor="lm"
    )

    canvas.text(
        (24, 119),
        fit_text(skill["description"], 432, 15),
        font=font(15),
        fill=SECONDARY,
        anchor="lm"
    )

    fields = (
        ("Plugin", skill["id"]),
        ("Pacote", skill["package"]),
        ("Classe", skill["class"]),
        ("Versão", skill["version"])
    )

    for index, (label, value) in enumerate(fields):

        y = 151 + index * 38

        canvas.text(
            (24, y),
            label,
            font=font(13),
            fill=SECONDARY,
            anchor="lm"
        )

        canvas.text(
            (24, y + 18),
            fit_text(value, 432, 16),
            font=font(16),
            fill=FOREGROUND,
            anchor="lm"
        )

    canvas.text(
        (240, 308),
        "Instalada - Inventário local",
        font=font(15),
        fill=ACCENT,
        anchor="mm"
    )


def render_skills(controller):

    image = Image.new(
        "RGB", (480, 320), BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    if controller.page == "skill_details":

        render_details(canvas, controller)

    else:

        render_list(canvas, controller)

    return image
