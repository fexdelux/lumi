import math

from PIL import Image, ImageDraw
from ..theme import font
from ..components import (
    BACKGROUND, PANEL, FOREGROUND,
    SECONDARY, ACCENT, header, button
)


TEST_OUTPUT = (12, 250, 468, 294)
TEST_INPUT = (12, 250, 328, 294)

TEST_ACTION = (12, 250, 468, 296)
TEST_BACK = (12, 194, 468, 238)

GREEN = "#136c40"
RED = "#982638"
BLUE = "#2049ad"


def render_audio_test(controller):

    image = Image.new(
        "RGB", (480, 320), BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    microphone = (
        controller.page == "audio_test_input"
    )

    header(
        canvas,
        "Teste de microfone"
        if microphone
        else "Teste de som"
    )

    test = controller.audio_test
    data = test.snapshot()

    state = data["state"]

    def center(y, value, size=20, color=FOREGROUND):

        canvas.text(
            (240, y),
            str(value),
            font=font(size, bold=True),
            fill=color,
            anchor="mm"
        )

    if test.busy:

        messages = {
            "starting": "Preparando...",
            "recording": "Gravando...",
            "analyzing": "Analisando...",
            "playing": "Reproduzindo..."
        }

        center(
            100,
            messages.get(state, "Aguarde..."),
            25
        )

        if state == "recording":

            elapsed = data["elapsed"]

            remaining = max(
                0, math.ceil(5 - elapsed)
            )

            center(
                155,
                f"00:{remaining:02d}",
                46,
                "#f87171"
            )

            progress = min(1, elapsed / 5)

            canvas.rounded_rectangle(
                (40, 200, 440, 216),
                radius=8,
                fill=PANEL
            )

            if progress > 0:

                canvas.rounded_rectangle(
                    (
                        40, 200,
                        40 + int(400 * progress),
                        216
                    ),
                    radius=8,
                    fill="#f87171"
                )

        else:

            center(
                165,
                "Teste de áudio em execução",
                17,
                SECONDARY
            )

        button(
            canvas, TEST_ACTION,
            "Cancelar",
            color=RED,
            size=22
        )

    elif state == "completed":

        center(
            87,
            "Teste concluído",
            24,
            ACCENT
        )

        result = data["result"] or {}

        if microphone:

            for y, label, key in (
                (120, "Pico", "peak_dbfs"),
                (146, "RMS", "rms_dbfs")
            ):

                value = result.get(key)

                text = (
                    f"{value:.2f} dBFS"
                    if value is not None
                    else "Silêncio"
                )

                canvas.text(
                    (24, y),
                    label,
                    font=font(18),
                    fill=SECONDARY,
                    anchor="lm"
                )

                canvas.text(
                    (456, y),
                    text,
                    font=font(18, bold=True),
                    fill=FOREGROUND,
                    anchor="rm"
                )

            center(
                174,
                "Amostras saturadas: "
                + str(result.get("clipped_samples", 0)),
                16
            )

        else:

            center(
                150,
                "Você ouviu as três notas?",
                20
            )

        button(
            canvas, TEST_BACK,
            "Voltar",
            color=PANEL,
            size=20
        )

        button(
            canvas, TEST_ACTION,
            "Testar novamente",
            color=BLUE,
            size=20
        )

    else:

        messages = {
            "cancelled": "Teste cancelado",
            "error": "Falha no teste de áudio",
            "idle": "Teste de áudio"
        }

        center(
            110,
            messages.get(state, state),
            24,
            "#f87171" if state == "error" else ACCENT
        )

        if data["error"]:

            error = data["error"][:88]

            center(145, error[:44], 14, SECONDARY)
            center(165, error[44:], 14, SECONDARY)

        button(
            canvas, TEST_BACK,
            "Voltar",
            color=PANEL,
            size=20
        )

        button(
            canvas, TEST_ACTION,
            "Testar novamente",
            color=BLUE,
            size=20
        )

    return image
