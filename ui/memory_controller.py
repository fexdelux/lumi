"""Touch-only local profile and memory controls, independent of MessageBus."""
from time import monotonic

from .components import contains
from lumi_memory.memory import Memories


ENTRY = (294, 9, 468, 55)
ROW = (12, 80, 468, 111)
PREVIOUS = (12, 272, 112, 312)
NEXT = (122, 272, 222, 312)
ACTION = (232, 272, 468, 312)
KEY_ROWS = (
    "abcdefghijklmnopqrstuvwxyz0123456789",
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    " !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~",
)


def row_bounds(index):
    x1, y1, x2, y2 = ROW
    return x1, y1 + index * 36, x2, y2 + index * 36


def key_bounds(index):
    row, column = divmod(index, 10)
    return 10 + column * 46, 105 + row * 40, 53 + column * 46, 142 + row * 40


class MemoryController:
    page_size = 5

    def __init__(self, profiles, clock=monotonic):
        self.profiles = profiles
        self.memories = Memories(profiles)
        self.clock = clock
        self.session = None
        self.next_attempt = 0
        self.reset()

    def reset(self):
        try:
            self.profiles.sign_out(self.session)
        finally:
            self.session = None
            self.mode = "profiles"
            self.entries = []
            self.offset = 0
            self.selected = None
            self.secret = ""
            self.ticket = ""
            self.first_password = ""
            self.layer = 0
            self.message = ""

    def open(self):
        self.reset()
        self.entries = self.profiles.local_profile_choices()

    def refresh(self):
        if not self.session:
            return
        if not self.profiles.is_verified(self.session, channel="lcd"):
            self.open()
            self.message = "Sessão encerrada"
            return
        self.entries = self.memories.retrieve(self.session, channel="lcd", limit=16)
        if self.mode in {"detail", "delete"}:
            current = next((entry for entry in self.entries if entry.id == self.selected.id), None)
            if current != self.selected:
                self._load_memories()
                self.message = "A memória foi alterada ou removida"

    def _keyboard(self, mode):
        self.mode = mode
        self.secret = ""
        self.layer = 0

    def _submit(self):
        if self.clock() < self.next_attempt:
            self.message = "Aguarde para tentar novamente"
            self.secret = ""
            return
        value, self.secret = self.secret, ""
        if self.mode == "code":
            if len(value) == 12 and value.isascii() and value.isdigit():
                self.ticket = value
                self.message = "O perfil guarda memórias só com sua autorização"
                self._keyboard("new")
            else:
                self.message = "Digite os 12 dígitos do código"
            return
        if self.mode == "new":
            if len(value) < 8:
                self.message = "Use pelo menos 8 caracteres"
                return
            self.first_password = value
            self.message = ""
            self._keyboard("confirm")
            return
        if self.mode == "confirm":
            if value != self.first_password:
                self.first_password = ""
                self._keyboard("new")
                self.message = "Senhas diferentes"
                return
            code, self.ticket = self.ticket, ""
            self.first_password = ""
            self.next_attempt = self.clock() + 2
            profile = self.profiles.redeem_enrollment(code, value)
            self.open()
            self.message = "Perfil cadastrado" if profile else "Código inválido ou expirado"
            return
        self.next_attempt = self.clock() + 2
        self.session = self.profiles.authenticate(self.selected, value, "lcd")
        if self.session is None:
            self.message = "Senha inválida ou perfil indisponível"
            return
        self._load_memories()

    def _load_memories(self):
        self.mode = "records"
        self.entries = self.memories.retrieve(self.session, channel="lcd", limit=16)
        self.selected = None
        self.offset = 0
        self.message = ""

    def touch(self, x, y):
        self.refresh()
        if self.mode in {"profiles", "records"}:
            self._touch_list(x, y)
        elif self.mode in {"detail", "delete"}:
            if contains(ACTION, x, y):
                if self.mode == "detail" and not self.selected.shared:
                    self.mode = "delete"
                elif self.mode == "delete":
                    self.memories.delete(self.session, channel="lcd", record_id=self.selected.id)
                    self._load_memories()
        else:
            self._touch_keyboard(x, y)

    def _touch_list(self, x, y):
        if contains(ACTION, x, y):
            if self.mode == "profiles":
                self._keyboard("code")
                self.message = ""
            else:
                self.open()
            return
        if contains(PREVIOUS, x, y):
            self.offset = max(0, self.offset - self.page_size)
            return
        if contains(NEXT, x, y):
            if self.offset + self.page_size < len(self.entries):
                self.offset += self.page_size
            return
        for index, entry in enumerate(self.entries[self.offset:self.offset + self.page_size]):
            if contains(row_bounds(index), x, y):
                if self.mode == "profiles":
                    self.selected = entry[0]
                    self._keyboard("login")
                    self.message = ""
                else:
                    self.selected = entry
                    self.mode = "detail"
                return

    def _touch_keyboard(self, x, y):
        if contains(PREVIOUS, x, y) and self.mode != "code":
            self.layer = (self.layer + 1) % len(KEY_ROWS)
        elif contains(NEXT, x, y):
            self.secret = self.secret[:-1]
        elif contains(ACTION, x, y):
            self._submit()
        else:
            for index, key in enumerate(self.keys):
                if contains(key_bounds(index), x, y):
                    if len(self.secret) < (12 if self.mode == "code" else 128):
                        self.secret += key
                    return

    @property
    def keys(self):
        return "0123456789" if self.mode == "code" else KEY_ROWS[self.layer]

    def back(self):
        if self.mode in {"detail", "delete"}:
            self._load_memories()
        elif self.mode != "profiles":
            self.open()
        else:
            self.reset()
            return False
        return True
