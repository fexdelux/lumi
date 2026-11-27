from .providers.skills import SkillsProvider
from .skills_cache import SkillsCache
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

        self.cache = SkillsCache(self.provider)
        self.visited = False
        self.selected = None
        self.page_number = 0

    @property
    def page(self):
        return self.navigation.page

    def refresh(self):

        return self.cache.refresh(force=True)

    def snapshot(self):

        if not self.visited:

            self.visited = True
            self.cache.refresh()

        return self.cache.snapshot()

    def updated(self):

        data = self.cache.snapshot()

        pages = (
            data["total"] + PAGE_SIZE - 1
        ) // PAGE_SIZE

        self.page_number = min(
            self.page_number,
            max(0, pages - 1)
        )

        if self.selected is not None:

            selected_id = self.selected["id"]

            self.selected = next(
                (
                    item for item in data["skills"]
                    if item["id"] == selected_id
                ),
                None
            )

            if self.selected is None:
                if self.page == "skill_details":
                    self.navigation.page = "applications"

        print(
            f"SKILLS: {data['total']} instaladas | "
            f"Core: {data['core_running']} | "
            f"Disponivel: {data['available']} | "
            f"Cache antigo: {data['stale']}",
            flush=True
        )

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
                self.visited = False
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
