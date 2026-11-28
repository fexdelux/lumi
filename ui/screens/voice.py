from PIL import Image, ImageDraw

from ..theme import font
from ..components import (
    BACKGROUND, PANEL, FOREGROUND,
    SECONDARY, ACCENT, header, button
)

from ..voice_controller import (
    ENABLED, ENGINE, MINUS, PLUS,
    FALLBACK, PIPER, ESPEAK,
    TOOLS, TEST_VOICE, CACHE_TOGGLE, CACHE_CLEAR
)

from speech.providers.base import SpeechError


def render_voice(controller):

    image = Image.new(
        "RGB", (480, 320), BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    selecting = controller.page == "audio_voice_engine"
    tools = controller.page == "audio_voice_tools"

    header(
        canvas,
        "Motor de voz" if selecting
        else "Teste e cache" if tools
        else "Voz (TTS)"
    )

    def text(value, x, y, size=18,
             color=FOREGROUND, anchor="lm"):

        canvas.text(
            (x, y),
            value,
            font=font(size),
            fill=color,
            anchor=anchor
        )

    def row(bounds, label, value, color=ACCENT):

        x1, y1, x2, y2 = bounds

        canvas.rounded_rectangle(
            bounds, radius=8, fill=PANEL
        )

        y = (y1 + y2) // 2

        text(label, x1 + 12, y)
        text(value, x2 - 12, y, 18, color, "rm")

    try:
        data = controller.snapshot()
    except (SpeechError, OSError):

        text(
            "Configuração TTS inválida",
            240, 150, 20, "#f87171", "mm"
        )

        return image

    engine = data["engine"]

    if tools:

        button(
            canvas, TEST_VOICE,
            "Testar voz",
            color="#2049ad",
            size=22
        )

        row(
            CACHE_TOGGLE,
            "Cache de voz",
            "Ativado" if data["cache"]["enabled"]
            else "Desativado"
        )

        snapshot = controller.cache.snapshot()

        used = snapshot["mib"]
        limit = data["cache"]["max_size_mb"]

        text(
            f"{snapshot['files']} áudios",
            24, 201, 17, SECONDARY
        )

        text(
            f"{used:.2f} / {limit} MiB",
            456, 201, 17, ACCENT, "rm"
        )

        canvas.rounded_rectangle(
            (24, 220, 456, 232),
            radius=5,
            fill="#40566d"
        )

        ratio = min(1, used / limit)

        if ratio > 0:
            canvas.rectangle(
                (24, 220, 24 + round(432 * ratio), 232),
                fill=ACCENT
            )

        button(
            canvas,
            CACHE_CLEAR,
            "Confirmar limpeza" if controller.confirm_clear
            else "Limpar cache",
            color="#783333",
            size=19
        )

    elif selecting:

        for key, title, description, bounds in (
            (
                "piper", "Piper Neural",
                "Voz natural - Faber Medium", PIPER
            ),
            (
                "espeak", "eSpeak NG",
                "Voz robótica - baixo consumo", ESPEAK
            )
        ):

            selected = key == engine

            canvas.rounded_rectangle(
                bounds,
                radius=12,
                fill=PANEL,
                outline=ACCENT if selected else "#475569",
                width=2
            )

            x1, y1, x2, y2 = bounds

            text(title, x1 + 18, y1 + 26, 23)

            text(
                description,
                x1 + 18, y1 + 57,
                16, SECONDARY
            )

            if selected:
                text(
                    "Ativo",
                    x2 - 18, y1 + 26,
                    17, ACCENT, "rm"
                )

    else:

        row(
            ENABLED,
            "Síntese de voz",
            "Ativada" if data["enabled"] else "Desativada",
            ACCENT if data["enabled"] else SECONDARY
        )

        row(
            ENGINE,
            "Motor principal",
            "Piper Neural >" if engine == "piper"
            else "eSpeak NG >"
        )

        button(canvas, MINUS, "-", size=26)
        button(canvas, PLUS, "+", size=26)

        if engine == "piper":

            speed = 1 / data["piper"]["length_scale"]
            value = f"Velocidade: {speed:.2f}x"

        else:

            speed = data["espeak"]["speed"]
            value = f"Velocidade: {speed} ppm"

        text(value, 240, 194, 20, ACCENT, "mm")

        fallback = (
            "N/A" if engine == "espeak"
            else "Ativado" if data["fallback"]
            else "Desativado"
        )

        row(FALLBACK, "Fallback automático", fallback)

    if not selecting and not tools:

        button(
            canvas, TOOLS,
            controller.message or "Teste e cache >",
            size=18
        )

    else:

        text(
            controller.message or "Preferências de voz",
            240, 305, 15, SECONDARY, "mm"
        )

    return image
