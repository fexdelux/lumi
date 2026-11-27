import sqlite3
from time import monotonic

from .providers.weather import WeatherProvider
from .providers.location import LocationProvider
from .components import contains
from .navigation import BACK


TOGGLE = (340, 76, 468, 119)
LOCATION = (12, 130, 468, 183)
UPDATE = (12, 270, 468, 310)

INTERVALS = [
    (15, (12, 195, 156, 235)),
    (30, (168, 195, 312, 235)),
    (60, (324, 195, 468, 235))
]

FILTER = (12, 72, 468, 108)

PREVIOUS = (12, 270, 120, 310)
NEXT = (360, 270, 468, 310)

ALL_LETTERS = (12, 266, 468, 310)


def grid_bounds(index):

    column = index % 7
    row = index // 7

    x = 12 + column * 66
    y = 76 + row * 47

    return (x, y, x + 60, y + 41)


def city_bounds(index):

    y = 115 + index * 29

    return (12, y, 468, y + 26)


class WeatherController:

    PAGES = (
        "weather",
        "weather_states",
        "weather_cities",
        "weather_letters"
    )

    def __init__(self, navigation):

        self.navigation = navigation
        self.provider = WeatherProvider()
        self.location = LocationProvider()

        self.state = None
        self.letter = ""
        self.page_number = 0
        self.message = ""
        self.last_request = None
        self.request_cooldown = 15

    @property
    def page(self):
        return self.navigation.page

    def open(self, page):

        self.navigation.page = page
        self.message = ""

        return True

    def remaining_cooldown(self):

        if self.last_request is None:
            return 0

        remaining = (
            self.request_cooldown
            - (monotonic() - self.last_request)
        )

        return max(0, int(remaining + 0.999))

    def cities(self):

        return self.location.cities(
            self.state["codigo_uf"],
            page=self.page_number,
            limit=5,
            search=self.letter
        )

    def handle_touch(self, x, y):

        try:

            return self._handle_touch(x, y)

        except (
            OSError, ValueError, KeyError,
            TypeError, sqlite3.Error
        ) as exc:

            self.message = "Falha na operação"

            print(
                f"WEATHER UI: {exc}",
                flush=True
            )

            return True

    def _handle_touch(self, x, y):

        if contains(BACK, x, y):

            return self.open({
                "weather": "settings",
                "weather_states": "weather",
                "weather_cities": "weather_states",
                "weather_letters": "weather_cities"
            }[self.page])

        if self.page == "weather":

            if contains(TOGGLE, x, y):
                return self.provider.toggle()

            if contains(LOCATION, x, y):
                return self.open("weather_states")

            for minutes, bounds in INTERVALS:

                if contains(bounds, x, y):

                    return self.provider.set_interval(
                        minutes
                    )

            if contains(UPDATE, x, y):

                if self.remaining_cooldown() > 0:
                    return False

                if self.provider.request_update():

                    self.last_request = monotonic()

                    self.message = "Atualização solicitada"
                else:
                    self.message = "Clima desativado"

                return True

        elif self.page == "weather_states":

            for index, state in enumerate(
                self.location.states()
            ):

                if contains(grid_bounds(index), x, y):

                    self.state = state
                    self.page_number = 0
                    self.letter = ""

                    return self.open("weather_cities")

        elif self.page == "weather_cities":

            if contains(FILTER, x, y):
                return self.open("weather_letters")

            data = self.cities()

            if contains(PREVIOUS, x, y):

                if self.page_number > 0:
                    self.page_number -= 1
                    return True

                return False

            if contains(NEXT, x, y):

                if self.page_number + 1 < data["pages"]:
                    self.page_number += 1
                    return True

                return False

            for index, item in enumerate(data["items"]):

                if contains(city_bounds(index), x, y):

                    city = self.location.city(
                        item["codigo_ibge"]
                    )

                    if city:
                        self.provider.set_city(city)
                        return self.open("weather")

        elif self.page == "weather_letters":

            if contains(ALL_LETTERS, x, y):

                self.letter = ""
                self.page_number = 0

                return self.open("weather_cities")

            for index, letter in enumerate(
                "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            ):

                if contains(grid_bounds(index), x, y):

                    self.letter = letter
                    self.page_number = 0

                    return self.open("weather_cities")

        return False
