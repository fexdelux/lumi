from .providers.skills import SkillsProvider
from .components import contains
from .navigation import BACK


REFRESH = (12, 268, 172, 310)
PREVIOUS = (180, 268, 244, 310)
NEXT = (404, 268, 468, 310)

PAGE_SIZE = 3


def skill_bounds(index):

    y = 110 + index * 51

    return (12, y, 468, y + 46)


class SkillsController:

    PAGES = (
        "applications",
        "skill_details"
    )

    def __init__(self, navigation):

        self.navigation = navigation
        self.provider = SkillsProvider()

        self.data = None
        self.selected = None
        self.page_number = 0

    @property
    def page(self):
        return self.navigation.page

    def refresh(self):

        self.data = self.provider.snapshot()

        self.page_number = 0
        self.selected = None

        print(
            f"SKILLS: {self.data['total']} instaladas | "
            f"Core: {self.data['core_running']} | "
            f"Disponivel: {self.data['available']}",
            flush=True
        )

        return True

    def snapshot(self):

        if self.data is None:
            self.refresh()

        return self.data

    def pages(self):

        total = self.snapshot()["total"]

        return (total + PAGE_SIZE - 1) // PAGE_SIZE

    def items(self):

        start = self.page_number * PAGE_SIZE

        return self.snapshot()["skills"][
            start:start + PAGE_SIZE
        ]

    def handle_touch(self, x, y):

        if contains(BACK, x, y):

            if self.page == "skill_details":

                self.navigation.page = "applications"
                self.selected = None

            else:

                self.navigation.page = "settings"
                self.data = None
                self.selected = None
                self.page_number = 0

            return True

        if self.page == "skill_details":
            return False

        if contains(REFRESH, x, y):
            return self.refresh()

        if contains(PREVIOUS, x, y):

            if self.page_number > 0:
                self.page_number -= 1
                return True

            return False

        if contains(NEXT, x, y):

            if self.page_number + 1 < self.pages():
                self.page_number += 1
                return True

            return False

        for index, skill in enumerate(self.items()):

            if contains(skill_bounds(index), x, y):

                self.selected = skill

                self.navigation.page = "skill_details"

                print(
                    f"SKILLS: detalhes {skill['id']}",
                    flush=True
                )

                return True

        return False
