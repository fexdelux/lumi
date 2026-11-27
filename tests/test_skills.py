import unittest

from queue import Queue
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

from ui.skills_cache import SkillsCache
from ui.skills_controller import SkillsController


def inventory(total=2):
    return {
        "available": True,
        "core_running": True,
        "total": total,
        "error": None,
        "skills": [
            {
                "id": f"skill-{i}",
                "name": f"Skill {i}",
                "description": "Test",
                "version": "1.0",
                "package": f"package-{i}",
                "class": "TestSkill"
            }
            for i in range(total)
        ]
    }


class SkillsCacheTests(unittest.TestCase):

    def setUp(self):
        self.events = Queue()
        self.provider = Mock()
        self.provider.snapshot.return_value = inventory()
        self.cache = SkillsCache(
            self.provider,
            lambda: self.events.put("updated")
        )
        self.addCleanup(self.cache.close)

    def refresh(self, force=False):
        self.assertTrue(self.cache.refresh(force))
        self.assertEqual(
            self.events.get(timeout=3),
            "updated"
        )

    def test_initial_state(self):
        self.assertFalse(self.cache.snapshot()["available"])
        self.provider.snapshot.assert_not_called()

    def test_successful_refresh(self):
        self.refresh()
        self.assertEqual(self.cache.snapshot()["total"], 2)

    def test_cache_ttl(self):
        self.refresh()
        self.cache.last_attempt -= 11
        self.assertFalse(self.cache.refresh())
        self.provider.snapshot.assert_called_once()

    def test_expired_cache(self):
        self.refresh()
        self.cache.last_attempt -= 61
        self.cache.last_success -= 61
        self.refresh()
        self.assertEqual(self.provider.snapshot.call_count, 2)

    def test_manual_cooldown(self):
        self.refresh()
        self.assertFalse(self.cache.refresh(force=True))

    def test_manual_refresh(self):
        self.refresh()
        self.cache.last_attempt -= 11
        self.refresh(force=True)
        self.assertEqual(self.provider.snapshot.call_count, 2)

    def test_preserve_cache_on_failure(self):
        self.refresh()
        self.cache.last_attempt -= 11
        self.provider.snapshot.side_effect = OSError("Offline")
        self.refresh(force=True)
        data = self.cache.snapshot()
        self.assertTrue(data["available"])
        self.assertTrue(data["stale"])
        self.assertEqual(data["total"], 2)

    def test_recovery_after_failure(self):
        self.provider.snapshot.side_effect = [
            OSError("Offline"),
            inventory(4)
        ]
        self.refresh()
        self.assertFalse(self.cache.snapshot()["available"])
        self.cache.last_attempt -= 11
        self.refresh()
        self.assertEqual(self.cache.snapshot()["total"], 4)
        self.assertFalse(self.cache.snapshot()["stale"])

    def test_snapshot_isolation(self):
        self.refresh()
        data = self.cache.snapshot()
        data["skills"].clear()
        self.assertEqual(len(self.cache.snapshot()["skills"]), 2)

    def test_concurrent_refresh(self):
        started = Event()
        release = Event()
        self.addCleanup(release.set)

        def query():
            started.set()
            if not release.wait(3):
                raise TimeoutError()
            return inventory()

        self.provider.snapshot.side_effect = query
        self.assertTrue(self.cache.refresh())
        self.assertTrue(started.wait(3))
        self.assertTrue(self.cache.snapshot()["loading"])
        self.assertFalse(self.cache.refresh(force=True))
        release.set()
        self.events.get(timeout=3)
        self.provider.snapshot.assert_called_once()

    def test_closed_cache(self):
        self.cache.close()
        self.assertFalse(self.cache.refresh())


class SkillsControllerTests(unittest.TestCase):

    def setUp(self):
        self.navigation = SimpleNamespace(
            page="applications"
        )
        self.controller = SkillsController(self.navigation)
        self.controller.visited = True
        self.controller.cache = Mock()
        self.controller.cache.snapshot.return_value = inventory(7)

    def test_pagination(self):
        self.assertEqual(self.controller.pages(), 3)
        self.controller.page_number = 2
        self.assertEqual(len(self.controller.items()), 1)

    def test_next_page(self):
        self.assertTrue(
            self.controller.handle_touch(430, 290)
        )
        self.assertEqual(self.controller.page_number, 1)

    def test_page_boundary(self):
        self.controller.page_number = 2
        self.assertFalse(
            self.controller.handle_touch(430, 290)
        )

    def test_inventory_shrink(self):
        self.controller.page_number = 2
        data = inventory(1)
        data["stale"] = False
        self.controller.cache.snapshot.return_value = data
        self.controller.updated()
        self.assertEqual(self.controller.page_number, 0)

    def test_removed_selected_skill(self):
        self.controller.selected = {"id": "removed"}
        self.navigation.page = "skill_details"
        data = inventory(1)
        data["stale"] = False
        self.controller.cache.snapshot.return_value = data
        self.controller.updated()
        self.assertIsNone(self.controller.selected)
        self.assertEqual(self.navigation.page, "applications")


if __name__ == "__main__":
    unittest.main()
