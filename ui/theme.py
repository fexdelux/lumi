from pathlib import Path
from functools import lru_cache
from PIL import ImageFont


FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

THEMES = {
    "aguardando": {
        "background": "#101e30",
        "foreground": "#ffffff",
        "secondary": "#cbd5e1"
    },
    "escutando": {
        "background": "#136c40",
        "foreground": "#ffffff",
        "secondary": "#ffffff"
    },
    "processando": {
        "background": "#f4bf35",
        "foreground": "#151515",
        "secondary": "#151515"
    },
    "falando": {
        "background": "#2049ad",
        "foreground": "#ffffff",
        "secondary": "#ffffff"
    },
    "erro": {
        "background": "#a51d2d",
        "foreground": "#ffffff",
        "secondary": "#ffffff"
    }
}


@lru_cache(maxsize=16)
def font(size, bold=False, mono=False):

    if mono:
        name = "DejaVuSansMono"
    else:
        name = "DejaVuSans"

    if bold:
        name += "-Bold"

    return ImageFont.truetype(
        str(FONT_DIR / f"{name}.ttf"),
        size
    )
