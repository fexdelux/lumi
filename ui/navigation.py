from .components import contains


GEAR = (400, 0, 479, 65)
BACK = (0, 0, 78, 65)

MENUS = (
    ("display", "Tela", (12, 78, 156, 182)),
    ("weather", "Clima", (168, 78, 312, 182)),
    ("network", "Rede", (324, 78, 468, 182)),
    ("audio", "Áudio", (12, 194, 156, 306)),
    ("system", "Sistema", (168, 194, 312, 306)),
    ("applications", "Apps e Skills",
     (324, 194, 468, 306))
)

TITLES = {
    "settings": "Configurações",
    **{
        key: label
        for key, label, _ in MENUS
    }
}


class Navigation:

    def __init__(self):
        self.page = "home"

    def handle_touch(self, x, y):

        previous = self.page

        if self.page == "home":

            if contains(GEAR, x, y):
                self.page = "settings"

        elif contains(BACK, x, y):

            if self.page == "settings":
                self.page = "home"
            else:
                self.page = "settings"

        elif self.page == "settings":

            for key, _, bounds in MENUS:

                if contains(bounds, x, y):

                    self.page = key
                    break

        return self.page != previous
