from .components import contains
from .navigation import BACK


SELECT_DEVICE = (12, 65, 468, 89)

ROWS = (
    (12, 76, 468, 134),
    (12, 142, 468, 200),
    (12, 208, 468, 266)
)

PREVIOUS = (12, 274, 90, 310)
NEXT = (290, 274, 368, 310)
REFRESH = (376, 274, 468, 310)


class AudioSelectionController:

    PAGES = (
        "audio_select_input",
        "audio_select_output"
    )

    def __init__(self, controller):

        self.controller = controller
        self.index = 0
        self.items = []
        self.preference = {}

    @property
    def direction(self):

        if self.controller.page == "audio_select_input":
            return "input"

        return "output"

    @property
    def selector(self):
        return self.controller.provider.selector

    @property
    def total_pages(self):
        return max(1, (len(self.items) + 2) // 3)

    def visible(self):
        start = self.index * 3
        return self.items[start:start + 3]

    def refresh(self):

        self.preference = self.selector.config.get(
            self.direction
        )

        self.items = [{
            "id": None,
            "device": None
        }] + self.selector.available(self.direction)

        self.index = min(
            self.index, self.total_pages - 1
        )

    def open(self, direction):

        self.index = 0

        self.controller.open(
            f"audio_select_{direction}"
        )

        self.refresh()

        return True

    def close(self):

        return self.controller.open(
            "audio_microphone"
            if self.direction == "input"
            else "audio_output"
        )

    def is_selected(self, item):

        return (
            self.preference.get("card") == item["id"]
            and self.preference.get("device")
                == item["device"]
        )

    def handle_touch(self, x, y):

        if contains(BACK, x, y):
            return self.close()

        if contains(REFRESH, x, y):
            self.refresh()
            return True

        if contains(PREVIOUS, x, y):
            self.index = max(0, self.index - 1)
            return True

        if contains(NEXT, x, y):
            self.index = min(
                self.total_pages - 1,
                self.index + 1
            )
            return True

        for bounds, item in zip(ROWS, self.visible()):

            if contains(bounds, x, y):

                self.selector.select(
                    self.direction,
                    item["id"],
                    item["device"]
                )

                print(
                    f"AUDIO: {self.direction} "
                    f"selected={item['id']} "
                    f"device={item['device']}",
                    flush=True
                )

                return self.close()

        return False
