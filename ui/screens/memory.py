from PIL import Image, ImageDraw

from ..components import ACCENT, BACKGROUND, FOREGROUND, SECONDARY, button, header
from ..memory_controller import ACTION, NEXT, PREVIOUS, key_bounds, row_bounds
from ..theme import font


TITLES = {
    "profiles": "Perfis locais",
    "records": "Minhas memórias",
    "detail": "Memória",
    "delete": "Excluir memória?",
    "code": "Código de cadastro",
    "new": "Crie uma senha",
    "confirm": "Confirme a senha",
    "login": "Senha do perfil",
}


def _line(canvas, x, y, text, *, size=16, color=FOREGROUND):
    selected = font(size)
    while selected.getlength(text) > 432:
        text = text[:-2].rstrip("…") + "…"
    canvas.text((x, y), text, font=selected, fill=color, anchor="lm")


def render_memory(control):
    image = Image.new("RGB", (480, 320), BACKGROUND)
    canvas = ImageDraw.Draw(image)
    header(canvas, TITLES[control.mode])
    if control.mode in {"profiles", "records"}:
        entries = control.entries[control.offset:control.offset + control.page_size]
        for index, entry in enumerate(entries):
            bounds = row_bounds(index)
            label = entry[1] if control.mode == "profiles" else entry.name
            if control.mode == "records" and entry.shared:
                label += " · Compartilhada"
            button(canvas, bounds, "", size=16)
            _line(canvas, 24, (bounds[1] + bounds[3]) // 2, label)
        if not entries:
            _line(canvas, 16, 102,
                  "Sem perfis cadastrados" if control.mode == "profiles" else "Sem memórias")
        if control.offset:
            button(canvas, PREVIOUS, "Anterior", size=15)
        if control.offset + control.page_size < len(control.entries):
            button(canvas, NEXT, "Próxima", size=15)
        button(canvas, ACTION, "Cadastrar" if control.mode == "profiles" else "Encerrar sessão",
               size=16)
    elif control.mode in {"detail", "delete"}:
        _line(canvas, 16, 100, control.selected.name, size=20)
        value = str(control.selected.value).replace("\n", " ")
        for index in range(4):
            if not value:
                break
            end = min(90, len(value))
            while end > 1 and font(16).getlength(value[:end]) > 430:
                end -= 1
            _line(canvas, 16, 132 + index * 25, value[:end])
            value = value[end:]
        if value:
            _line(canvas, 16, 232, "…")
        if not control.selected.shared:
            button(canvas, ACTION, "Confirmar exclusão" if control.mode == "delete" else "Excluir",
                   color="#982638", size=16)
    else:
        _line(canvas, 16, 85, "●" * min(len(control.secret), 24), color=SECONDARY)
        for index, key in enumerate(control.keys):
            button(canvas, key_bounds(index), key if key != " " else "␣", size=17)
        if control.mode != "code":
            button(canvas, PREVIOUS, "ABC / #", size=15)
        button(canvas, NEXT, "Apagar", size=15)
        button(canvas, ACTION, "Confirmar", size=16)
    if control.message:
        _line(canvas, 16, 255 if control.mode in {"profiles", "records", "code"} else 91,
              control.message, size=13, color=ACCENT)
    return image
