"""Tests for the second check before desktop 2.0 (decision 0393): what is kept about cover goes with People or Pets when those are hidden, a restore says what the next sync brings back and what it cannot show, and a lost USB stick's copies are easy to find."""
import re
import unittest

from test_owners_groups_0375 import ITEMS, PEOPLE, PETS, OwnersTestCase
from test_sync_0381 import SyncTestCase
from dashboard.core import backups, restore


class HiddenPeopleAndPetsTests(OwnersTestCase):
    def test_kept_cover_is_not_shown_to_somebody_who_cannot_see_who_was_counted(self):
        water = self.store.create(ITEMS, {"name": "Water jugs", "category": "water", "unit": "litres", "drinking": "yes"})
        self.store.create("stock__lots", {"item": water, "quantity": 30})
        self.store.create(PETS, {"name": "Biscuit", "species": "dog"})
        self.conn.execute("INSERT INTO core__cover_kept (day, supply, days, target_days, people, pets, kept_at) "
                          "VALUES (?, 'stock__items', 6.5, 14, 41, 17, '2026-05-30T08:00:00+00:00')",
                          (self.app.config["TODAY"]().isoformat(),))
        self.conn.commit()
        worked_out = "41 people"
        self.assertIn(worked_out, self.see(self.leo, f"/supplies/{ITEMS}"))
        for hidden in (PEOPLE, PETS):
            with self.subTest(hidden=hidden):
                self.only_rosa(hidden)
                self.assertNotIn(worked_out, self.see(self.leo, f"/supplies/{ITEMS}"))
                self.assertIn(worked_out, self.see(self.rosa, f"/supplies/{ITEMS}"))
                self.give(hidden, ("group", "household"))


class RestoreWordsTests(OwnersTestCase):
    def preview(self, who):
        name = next(p.name for p in (self.data / "backups").glob("daily-*"))
        return self.see(who, f"/settings/backups/data/{name}")

    def test_a_preview_never_says_there_is_nothing_when_lists_are_hidden(self):
        self.conn.commit()
        backups.daily(self.data)
        for name in self.lists(self.leo):
            if name in self.lists(self.leo):  # hiding one can take others with it
                self.only_rosa(name)
        page = self.preview(self.leo)
        self.assertNotIn("Neither this backup nor your records", page)
        self.assertIn("There is nothing to compare in the lists you can see.", page)
        self.assertIn("Only the lists you can see are shown.", page)
        self.assertNotIn("nothing to compare", self.preview(self.rosa))
        self.assertNotIn('id="then-sync"', self.preview(self.rosa), "no other computer is connected")


class RestoreThenSyncTests(SyncTestCase):
    def test_the_preview_says_what_the_next_sync_brings_back_and_it_does(self):
        self.connected()
        self.desk.store.create("pets__pets", {"name": "Biscuit", "species": "dog"})
        self.sync()
        self.desk.conn.close()
        backups.daily(self.desk.data)
        name = next(p.name for p in (self.desk.data / "backups").glob("daily-*"))
        self.desk.reopen()
        self.desk.store.create("pets__pets", {"name": "Pepper", "species": "cat"})
        self.sync()
        self.desk.conn.close()
        path = f"/settings/backups/data/{name}"
        page = self.desk.get(path)
        self.assertIn("Records and details that only the other computer has come back by themselves.", page)
        seen = re.search(r'name="seen" value="([^"]+)"', page)[1]
        self.assertEqual(self.desk.post(f"{path}/restore", seen=seen).status_code, 302)
        self.desk.reopen()
        self.assertEqual(self.desk.names("pets__pets"), ["Biscuit"])
        self.sync()
        self.assertEqual(self.desk.names("pets__pets"), ["Biscuit", "Pepper"])


class LostStickTests(OwnersTestCase):
    def test_the_second_folder_is_named_only_when_it_holds_another_data_folders_copies(self):
        extra = self.tmp / "second"
        self.app.config["EXTRA_BACKUP_DIR"] = extra
        self.conn.commit()
        self.assertIsNone(restore.other_folders(None, self.conn))
        self.assertIsNone(restore.other_folders(extra, self.conn), "not made yet")
        backups.daily(self.data, extra)
        self.assertNotIn("lost-stick", self.see(self.rosa, "/settings/backups"))
        stick = extra / "0123456789ab"
        stick.mkdir()
        self.assertNotIn("lost-stick", self.see(self.rosa, "/settings/backups"), "no copy in it")
        own = next((self.data / "backups").glob("daily-*"))
        (stick / own.name).write_bytes(own.read_bytes())
        page = self.see(self.rosa, "/settings/backups")
        self.assertIn('id="lost-stick"', page)
        self.assertIn(str(extra), page)


class ThinkItThroughLinkTests(OwnersTestCase):
    MODULES = OwnersTestCase.MODULES + ("readiness",)

    def test_a_hidden_half_of_a_practice_leaves_no_link_to_a_page_that_is_not_there(self):
        self.assertIn("/drills/readiness", self.see(self.leo, "/t/readiness__drill_steps"))
        self.only_rosa("readiness__drill_runs")
        for name in self.lists(self.leo) & {"readiness__drill_steps", "readiness__drill_runs"}:
            self.assertNotIn("/drills/readiness", self.see(self.leo, f"/t/{name}"))
        self.see(self.leo, "/drills/readiness", 404)


if __name__ == "__main__":
    unittest.main()
