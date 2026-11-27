def draw_icon(canvas, state, x, y, color):

    if state == "escutando":

        canvas.rounded_rectangle(
            (x-22, y-53, x+22, y+25),
            radius=22,
            outline=color,
            width=6
        )

        canvas.arc(
            (x-40, y-32, x+40, y+48),
            0, 180,
            fill=color,
            width=6
        )

        canvas.line(
            (x, y+48, x, y+68),
            fill=color,
            width=6
        )

        canvas.line(
            (x-24, y+68, x+24, y+68),
            fill=color,
            width=6
        )

    elif state == "processando":

        canvas.ellipse(
            (x-48, y-48, x+48, y+48),
            outline=color,
            width=6
        )

        canvas.ellipse(
            (x-10, y-10, x+10, y+10),
            fill=color
        )

        for dx, dy in [
            (0, -32),
            (0, 32),
            (-32, 0),
            (32, 0)
        ]:
            canvas.ellipse(
                (x+dx-4, y+dy-4,
                 x+dx+4, y+dy+4),
                fill=color
            )

    elif state == "falando":

        canvas.polygon(
            [
                (x-65, y-20),
                (x-40, y-20),
                (x-8, y-45),
                (x-8, y+45),
                (x-40, y+20),
                (x-65, y+20)
            ],
            fill=color
        )

        for radius in (25, 45, 65):
            canvas.arc(
                (
                    x-radius,
                    y-radius,
                    x+radius,
                    y+radius
                ),
                -50, 50,
                fill=color,
                width=6
            )

    elif state == "erro":

        points = [
            (x, y-55),
            (x+58, y+46),
            (x-58, y+46),
            (x, y-55)
        ]

        canvas.line(points, fill=color, width=7)

        canvas.line(
            (x, y-20, x, y+12),
            fill=color,
            width=7
        )

        canvas.ellipse(
            (x-5, y+25, x+5, y+35),
            fill=color
        )


def draw_weather_icon(
    canvas, kind, x, y, is_day=True
):

    yellow = "#facc15"
    white = "#e2e8f0"
    blue = "#60a5fa"
    gray = "#94a3b8"
    background = "#101e30"

    if kind in ("clear", "partly"):

        color = yellow if is_day else white

        canvas.ellipse(
            (x-22, y-27, x+14, y+9),
            fill=color
        )

        if not is_day:

            canvas.ellipse(
                (x-10, y-32, x+22, y),
                fill=background
            )

        else:

            for dx, dy in (
                (0, -29), (0, 29),
                (-29, 0), (29, 0),
                (-21, -21), (21, -21),
                (-21, 21), (21, 21)
            ):

                canvas.line(
                    (
                        x-4+dx*0.75,
                        y-9+dy*0.75,
                        x-4+dx,
                        y-9+dy
                    ),
                    fill=yellow,
                    width=3
                )

        if kind == "clear":
            return

    if kind in (
        "partly", "cloud", "rain",
        "storm", "fog", "snow"
    ):

        cloud_color = (
            gray if kind == "storm"
            else white
        )

        canvas.ellipse(
            (x-28, y-4, x+2, y+24),
            fill=cloud_color
        )

        canvas.ellipse(
            (x-10, y-20, x+22, y+20),
            fill=cloud_color
        )

        canvas.ellipse(
            (x+9, y-1, x+34, y+24),
            fill=cloud_color
        )

        canvas.rounded_rectangle(
            (x-24, y+4, x+30, y+24),
            radius=10,
            fill=cloud_color
        )

    if kind == "rain":

        for dx in (-18, 0, 18):

            canvas.line(
                (
                    x+dx+3, y+30,
                    x+dx-3, y+43
                ),
                fill=blue,
                width=4
            )

    elif kind == "storm":

        canvas.polygon(
            [
                (x-4, y+21),
                (x+9, y+21),
                (x+2, y+34),
                (x+12, y+34),
                (x-8, y+51),
                (x-2, y+36),
                (x-12, y+36)
            ],
            fill=yellow
        )

    elif kind == "fog":

        for dy in (30, 39):

            canvas.line(
                (x-26, y+dy, x+28, y+dy),
                fill=gray,
                width=3
            )

    elif kind == "snow":

        for dx in (-18, 0, 18):

            canvas.ellipse(
                (
                    x+dx-3, y+30,
                    x+dx+3, y+36
                ),
                fill=white
            )

    elif kind == "unknown":

        canvas.ellipse(
            (x-25, y-25, x+25, y+25),
            outline=gray,
            width=4
        )

        canvas.line(
            (x-18, y+18, x+18, y-18),
            fill=gray,
            width=4
        )


def draw_gear(canvas, x, y, color):

    import math

    canvas.ellipse(
        (x-13, y-13, x+13, y+13),
        outline=color,
        width=4
    )

    canvas.ellipse(
        (x-4, y-4, x+4, y+4),
        outline=color,
        width=3
    )

    for angle in range(0, 360, 45):

        a = math.radians(angle)

        canvas.line(
            (
                x+13*math.cos(a),
                y+13*math.sin(a),
                x+19*math.cos(a),
                y+19*math.sin(a)
            ),
            fill=color,
            width=5
        )


def draw_menu_icon(canvas, kind, x, y):

    color = "#e2e8f0"
    width = 4

    if kind == "display":

        canvas.rounded_rectangle(
            (x-23, y-19, x+23, y+13),
            radius=4,
            outline=color,
            width=width
        )

        canvas.line(
            (x, y+13, x, y+23),
            fill=color, width=width
        )

        canvas.line(
            (x-15, y+23, x+15, y+23),
            fill=color, width=width
        )

    elif kind == "weather":

        canvas.ellipse(
            (x-24, y-25, x+8, y+7),
            fill="#facc15"
        )

        canvas.ellipse(
            (x-14, y-6, x+17, y+23),
            fill=color
        )

        canvas.ellipse(
            (x+3, y-14, x+27, y+23),
            fill=color
        )

        canvas.rounded_rectangle(
            (x-14, y+4, x+27, y+23),
            radius=8,
            fill=color
        )

    elif kind == "network":

        for radius in (12, 23, 34):

            canvas.arc(
                (
                    x-radius,
                    y-radius+18,
                    x+radius,
                    y+radius+18
                ),
                225, 315,
                fill=color,
                width=width
            )

        canvas.ellipse(
            (x-4, y+14, x+4, y+22),
            fill=color
        )

    elif kind == "audio":

        canvas.polygon(
            [
                (x-25, y-10),
                (x-13, y-10),
                (x+2, y-23),
                (x+2, y+23),
                (x-13, y+10),
                (x-25, y+10)
            ],
            fill=color
        )

        for radius in (17, 29):

            canvas.arc(
                (
                    x-radius, y-radius,
                    x+radius, y+radius
                ),
                -50, 50,
                fill=color,
                width=width
            )

    elif kind == "system":

        canvas.rounded_rectangle(
            (x-20, y-20, x+20, y+20),
            radius=5,
            outline=color,
            width=width
        )

        canvas.rectangle(
            (x-9, y-9, x+9, y+9),
            fill=color
        )

        for offset in (-12, 0, 12):

            canvas.line(
                (x+offset, y-27,
                 x+offset, y-20),
                fill=color, width=3
            )

            canvas.line(
                (x+offset, y+20,
                 x+offset, y+27),
                fill=color, width=3
            )

            canvas.line(
                (x-27, y+offset,
                 x-20, y+offset),
                fill=color, width=3
            )

            canvas.line(
                (x+20, y+offset,
                 x+27, y+offset),
                fill=color, width=3
            )

    elif kind == "applications":

        for dx in (-22, 3):
            for dy in (-22, 3):

                canvas.rounded_rectangle(
                    (
                        x+dx, y+dy,
                        x+dx+19, y+dy+19
                    ),
                    radius=4,
                    outline=color,
                    width=3
                )
