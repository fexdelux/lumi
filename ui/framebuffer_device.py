from pathlib import Path
import stat


def find_lcd():

    for fb in sorted(
        Path("/sys/class/graphics").glob("fb[0-9]*")
    ):

        try:

            name = (fb / "name").read_text().strip()

            if name != "fb_ili9486":
                continue

            device = Path("/dev") / fb.name

            if not stat.S_ISCHR(device.stat().st_mode):
                continue

            return str(device)

        except OSError:
            continue

    raise RuntimeError(
        "Framebuffer LCD ILI9486 nao encontrado."
    )
