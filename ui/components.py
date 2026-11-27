from .theme import font


BACKGROUND = "#101e30"
PANEL = "#20354b"
FOREGROUND = "#ffffff"
SECONDARY = "#cbd5e1"
ACCENT = "#61e0bd"


def button(canvas, bounds, label,
           color=PANEL, size=22):

    x1, y1, x2, y2 = bounds

    canvas.rounded_rectangle(
        bounds,
        radius=12,
        fill=color
    )

    canvas.text(
        ((x1+x2)//2, (y1+y2)//2),
        label,
        font=font(size, bold=True),
        fill=FOREGROUND,
        anchor="mm"
    )


def header(canvas, title):

    canvas.rounded_rectangle(
        (12, 8, 68, 56),
        radius=10,
        fill=PANEL
    )

    canvas.line(
        [(46, 20), (28, 32), (46, 44)],
        fill=FOREGROUND,
        width=4
    )

    canvas.text(
        (84, 32),
        title,
        font=font(24, bold=True),
        fill=FOREGROUND,
        anchor="lm"
    )

    canvas.line(
        (16, 64, 464, 64),
        fill="#34465a",
        width=1
    )


def contains(bounds, x, y):

    x1, y1, x2, y2 = bounds

    return x1 <= x <= x2 and y1 <= y <= y2
