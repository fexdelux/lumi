from PIL import Image, ImageDraw

from ..theme import font
from ..audio_selection_controller import SELECT_DEVICE
from .audio_selection import render_audio_selection
from .audio_test import (
    render_audio_test,
    TEST_INPUT,
    TEST_OUTPUT
)

from ..components import (
    BACKGROUND, PANEL, FOREGROUND,
    SECONDARY, ACCENT, header, button
)

from ..audio_controller import (
    OUTPUT, MICROPHONE, VOICE, STT,
    MINUS, PLUS, TOGGLE, AGC
)


GREEN = "#136c40"
RED = "#982638"
DISABLED = "#34465a"


def menu_item(canvas, bounds, title, subtitle):

    canvas.rounded_rectangle(
        bounds, radius=10, fill=PANEL
    )

    x, y, right, bottom = bounds

    canvas.text(
        (x + 18, y + 16),
        title,
        font=font(21, bold=True),
        fill=FOREGROUND,
        anchor="lm"
    )

    canvas.text(
        (x + 18, y + 38),
        subtitle,
        font=font(15),
        fill=SECONDARY,
        anchor="lm"
    )

    canvas.text(
        (right - 18, (y + bottom) // 2),
        ">",
        font=font(22),
        fill=ACCENT,
        anchor="rm"
    )


def description(data, label):

    if not data["available"]:
        return "Dispositivo indisponível"

    if data["enabled"] is False:
        return "Silenciado"

    percent = data["percent"]

    return (
        f"{label}: {percent}%"
        if percent is not None
        else "Controle indisponível"
    )


def audio_menu(canvas, controller):

    header(canvas, "Áudio")

    data = controller.provider.snapshot()

    menu_item(
        canvas, OUTPUT,
        "Alto-falante",
        description(data["output"], "Volume")
    )

    menu_item(
        canvas, MICROPHONE,
        "Microfone",
        description(data["microphone"], "Ganho")
    )

    menu_item(
        canvas, VOICE,
        "Voz da LUMI",
        "Sintese de voz (TTS)"
    )

    menu_item(
        canvas, STT,
        "Reconhecimento",
        "Escuta e diagnostico (STT)"
    )


def level(canvas, label, value):

    canvas.text(
        (24, 106), label,
        font=font(23, bold=True),
        fill=FOREGROUND,
        anchor="lm"
    )

    canvas.text(
        (456, 106),
        f"{value}%" if value is not None else "--",
        font=font(29, bold=True),
        fill=ACCENT,
        anchor="rm"
    )

    color = PANEL if value is not None else DISABLED

    button(
        canvas, MINUS, "-",
        color=color, size=32
    )

    button(
        canvas, PLUS, "+",
        color=color, size=32
    )

    canvas.rounded_rectangle(
        (110, 143, 370, 161),
        radius=9,
        fill=DISABLED
    )

    if value is not None and value > 0:

        end = 110 + int(260 * value / 100)

        canvas.rounded_rectangle(
            (110, 143, end, 161),
            radius=9,
            fill=ACCENT
        )


def audio_control(canvas, controller, output):

    header(
        canvas,
        "Alto-falante" if output else "Microfone"
    )

    data = (
        controller.provider.output()
        if output
        else controller.provider.microphone()
    )

    direction = "output" if output else "input"

    selected = controller.provider.selector.resolve(direction)
    preference = controller.provider.selector.config.get(direction)

    name = (
        selected["id"] if selected
        else preference["card"] or "Automatico"
    )

    button(
        canvas, SELECT_DEVICE,
        name[:30] + "  >",
        color=PANEL, size=15
    )

    if not data["available"]:

        canvas.text(
            (240, 160),
            "Dispositivo indisponível",
            font=font(21, bold=True),
            fill=SECONDARY,
            anchor="mm"
        )

        return

    level(
        canvas,
        "Volume" if output else "Ganho",
        data["percent"]
    )

    enabled = data["enabled"]

    if enabled is None:
        label = "Controle indisponível"
        color = DISABLED

    elif enabled:
        label = (
            "Silenciar"
            if output
            else "Silenciar microfone"
        )
        color = PANEL

    else:
        label = (
            "Ativar som"
            if output
            else "Ativar microfone"
        )
        color = RED

    button(
        canvas, TOGGLE,
        label,
        color=color,
        size=20
    )

    if output:

        canvas.text(
            (24, 270),
            "Controle ALSA",
            font=font(17),
            fill=SECONDARY,
            anchor="lm"
        )

        if data["db"] is not None:

            canvas.text(
                (456, 270),
                f'{data["db"]:.2f} dB',
                font=font(17),
                fill=ACCENT,
                anchor="rm"
            )

    else:

        agc = controller.provider.agc()

        canvas.text(
            (24, 272),
            "Ganho automático",
            font=font(19),
            fill=FOREGROUND,
            anchor="lm"
        )

        active = agc["enabled"]

        button(
            canvas, AGC,
            (
                "--" if active is None
                else "ON" if active
                else "OFF"
            ),
            color=GREEN if active else PANEL,
            size=19
        )

    button(
        canvas,
        TEST_OUTPUT if output else TEST_INPUT,
        "Testar alto-falante" if output else "Testar microfone",
        color=GREEN if output else "#2049ad",
        size=19
    )

    if controller.message:

        canvas.text(
            (240, 309),
            controller.message,
            font=font(13),
            fill="#f4bf35",
            anchor="mm"
        )


def audio_voice(canvas):

    header(canvas, "Voz da LUMI")

    canvas.text(
        (240, 140),
        "Síntese de voz",
        font=font(25, bold=True),
        fill=FOREGROUND,
        anchor="mm"
    )

    canvas.text(
        (240, 185),
        "Motor TTS a configurar",
        font=font(19),
        fill=SECONDARY,
        anchor="mm"
    )

    canvas.text(
        (240, 225),
        "Processamento local",
        font=font(16),
        fill=ACCENT,
        anchor="mm"
    )


def render_audio(controller):

    try:

        return _render_audio(controller)

    except (OSError, ValueError) as exc:

        print(
            f"AUDIO: render error {exc}",
            flush=True
        )

        image = Image.new(
            "RGB", (480, 320), BACKGROUND
        )

        canvas = ImageDraw.Draw(image)

        header(canvas, "Audio")

        canvas.text(
            (240, 125),
            "Configuracao indisponivel",
            font=font(22, bold=True),
            fill="#f87171",
            anchor="mm"
        )

        canvas.text(
            (240, 170),
            "Verifique config/audio.json",
            font=font(18),
            fill=SECONDARY,
            anchor="mm"
        )

        canvas.text(
            (240, 220),
            "Preferencias preservadas",
            font=font(16),
            fill=ACCENT,
            anchor="mm"
        )

        return image


def _render_audio(controller):

    if controller.page in (
        "audio_test_input",
        "audio_test_output"
    ):
        return render_audio_test(controller)


    if controller.page in controller.selection.PAGES:
        return render_audio_selection(controller)


    image = Image.new(
        "RGB", (480, 320), BACKGROUND
    )

    canvas = ImageDraw.Draw(image)

    if controller.page == "audio":

        audio_menu(canvas, controller)

    elif controller.page == "audio_output":

        audio_control(canvas, controller, True)

    elif controller.page == "audio_microphone":

        audio_control(canvas, controller, False)

    elif controller.page == "audio_voice":

        audio_voice(canvas)

    return image
