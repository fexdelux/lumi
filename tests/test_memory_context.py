from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lumi_memory.context import ContextBuilder, ShortContext, Turn
from lumi_memory.memory import Memories
from lumi_memory.profiles import Profiles
from lumi_memory.storage import Storage


class MemoryContextTests(unittest.TestCase):
    def setUp(self):
        fixture = TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        storage = Storage(Path(fixture.name) / "private" / "memory.db")
        self.profiles = Profiles(storage, authorize_admin=lambda: True)
        self.owner_id = self.profiles.create("Owner", "fixture-owner")
        self.reader_id = self.profiles.create("Reader", "fixture-reader")
        self.owner = self.profiles.authenticate(self.owner_id, "fixture-owner", "lcd")
        self.reader = self.profiles.authenticate(self.reader_id, "fixture-reader", "terminal")
        self.memories = Memories(self.profiles)

    def save(self, value, *, name="cor favorita", priority=0):
        return self.memories.save(
            self.owner, channel="lcd", name=name, value=value,
            category="preference", source="fixture", priority=priority,
        )

    def test_isolation_sharing_update_and_revocation(self):
        record = self.save("azul")
        self.assertEqual(self.memories.retrieve(self.reader, channel="terminal"), [])
        self.assertFalse(self.memories.delete(self.reader, channel="terminal", record_id=record))
        self.memories.membership(self.owner, channel="lcd", enabled=True)
        self.memories.membership(self.reader, channel="terminal", enabled=True)

        def share():
            return self.memories.share(self.owner, channel="lcd", record_id=record,
                                       recipient=self.reader_id, enabled=True)

        self.assertTrue(share())
        [shared] = self.memories.retrieve(self.reader, channel="terminal")
        self.assertTrue(shared.shared)
        self.assertEqual(shared.value, "azul")
        self.assertEqual(self.save("verde"), record)
        self.assertEqual(self.memories.retrieve(self.reader, channel="terminal"), [])
        self.assertTrue(share())
        self.memories.membership(self.owner, channel="lcd", enabled=False)
        self.assertFalse(share())
        self.assertEqual(self.memories.retrieve(self.reader, channel="terminal"), [])

    def test_typed_records_and_rank(self):
        self.save(True)
        self.save(2, name="cor contador", priority=2)
        self.save("uma frase", name="cor da parede")
        records = self.memories.retrieve(self.owner, channel="lcd", query="cor", limit=2)
        self.assertEqual(records[0].value, 2)
        self.assertEqual(len(records), 2)
        self.assertEqual(self.memories.retrieve(self.owner, channel="lcd", query="avião"), [])
        with self.assertRaises(PermissionError):
            self.memories.delete(None, channel="lcd", record_id=records[0].id)

    def test_short_context_limit_and_identity_change(self):
        self.save("azul")
        short = ShortContext(self.profiles)
        builder = ContextBuilder(self.profiles, self.memories, short)
        for index in range(9):
            short.record(self.owner, channel="lcd", turn=Turn("user", f"mensagem {index}"))
        self.assertEqual(len(short.recent(self.owner, channel="lcd")), 6)
        context = builder.build(self.owner, channel="lcd", query="Qual a minha cor?")
        self.assertIn("azul", context)
        self.assertLessEqual(len(context.encode()), 160)
        self.assertEqual(builder.build(self.owner, channel="lcd", query="á" * 200), "")
        self.assertEqual(builder.build(None, channel="terminal", query="cor"), "")
        replacement = self.profiles.authenticate(self.reader_id, "fixture-reader", "lcd")
        self.assertEqual(builder.build(replacement, channel="lcd", query="cor"), "")
        self.assertEqual(short.recent(self.owner, channel="lcd"), ())
