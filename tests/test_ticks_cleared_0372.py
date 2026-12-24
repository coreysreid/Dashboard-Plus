"""Tests for Earlier ticks turned off, once (decision 0372): health list and access hint ticks no password stood behind are cleared one time, an older backup never brings them back, everything else a connection was given stays, and Connections says so."""
import json

from support import before_connections
from test_users_password_0367 import BASE, GOOD, PasswordTestCase
from dashboard.core import (connections_approval as approval, connections_cleared as cleared, db, helpers, records,
                            restore, settings, startup, users_password as passwords)

PETS, WEIGHTS, TREATMENTS, VISITS = "pets__pets", "pets__weigh_ins", "pets__treatments", "pets__vet_visits"
EXITS, MOVES = "home_layout__exits", "stock__movements"
NOTICE = ("Some access given before passwords existed was turned off. Tick again where you still want it; sensitive "
          "details ask for your password.")


class EarlierTicksTestCase(PasswordTestCase):
    MODULES = ("people", "stock", "home_layout", "pets")

    def connection(self, name, access, parts):
        """One made on the Connections page, with every list in its parts ticked."""
        lists = helpers.part_lists(self.registry)
        return helpers.issue(self.conn, self.data, name, access, parts, [n for part in parts for n in lists[part]])

    def setUp(self):
        super().setUp()
        store = records.Records(self.conn, self.registry)
        pet = store.create(PETS, {"name": "Biscuit", "species": "dog"})
        store.create(VISITS, {"pet": pet, "day": "2026-11-20", "reason": "Invented sore paw"})
        self.helper, self.key = self.connection("Pet diary", "suggest", ["pets", "home_layout"])

    def earlier(self, helper=None):
        """Both yeses as they were given before passwords existed, in a data file this update has not opened yet."""
        for what in helpers.CONSENTS:
            helpers.set_yes(self.conn, (helper or self.helper).id, what, True)
        self.not_yet()

    def not_yet(self):
        with db.transaction(self.conn):
            self.conn.execute("DELETE FROM core__settings WHERE key = ?", (cleared.DONE,))

    def start(self):
        return startup.prepare(self.data, self.tmp / "modules")

    def link(self, helper=None):
        return helpers.get(self.conn, (helper or self.helper).id)

    def api(self, path):
        return self.client.get(f"/api/v1/{path}", base_url=BASE, headers={"Authorization": f"Bearer {self.key}"})

    def history(self):
        return self.conn.execute("SELECT * FROM core__audit WHERE action = ? ORDER BY id", (cleared.ACTION,)).fetchall()

    def health(self, link):
        return {n for n in link.lists if self.registry[n].table.health}

    def save(self, helper, **ticks):
        """Save a connection's card with every list in its parts ticked."""
        lists = approval.possible_lists(self.registry, helper)
        return self.post(f"/settings/connections/{helper.id}/consent", lists_shown="yes", lists=lists,
                         sensitive_shown=lists, **ticks)

    def approve(self, helper, **ticks):
        address = self.save(helper, **ticks).headers["Location"]
        self.assertIn("/approve/", address)
        done = self.post(address, answer="yes", by=self.rosa, password=GOOD)
        self.assertIn("saved=", done.headers["Location"])

    def backup(self, name="daily-2026-12-01.db"):
        """A copy from before this update."""
        self.not_yet()
        return db.backup_to(self.conn, self.data / "backups" / name).name

    def put_back(self, name):
        self.conn.close()
        restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", name), self.report.loaded)
        self.conn = self.connect()


class ClearedTests(EarlierTicksTestCase):
    def test_every_health_and_access_hint_tick_is_cleared_and_nothing_else(self):
        other, _key = self.connection("Pantry", "read", ["stock"])
        self.earlier()
        before = self.link()
        self.assertTrue(self.health(before))
        self.start()
        after = self.link()
        self.assertFalse(after.reads_health or after.reads_access_hints)
        self.assertEqual(set(after.lists), set(before.lists) - self.health(before))
        self.assertIn(WEIGHTS, after.lists)
        self.assertEqual((after.access, after.modules, after.active), (before.access, before.modules, True))
        self.assertEqual(self.link(other), other)

    def test_a_connection_reads_exactly_what_it_would_have_without_the_ticks(self):
        paths = ("me", "tables", "guide", "attention", f"tables/{VISITS}/records", f"tables/{TREATMENTS}/records",
                 f"tables/{EXITS}/records", f"tables/{PETS}/records")
        never = {p: (self.api(p).status_code, self.api(p).get_data(as_text=True)) for p in paths}
        self.assertEqual(never[f"tables/{VISITS}/records"][0], 404)
        self.earlier()
        self.assertEqual(self.api(f"tables/{VISITS}/records").status_code, 200)
        self.start()
        for path in paths:
            answer = self.api(path)
            self.assertEqual((answer.status_code, answer.get_data(as_text=True)), never[path], path)
        self.save(self.helper, health="yes")  # no password in this household: ticked again as before (0305)
        self.assertEqual(self.api(f"tables/{VISITS}/records").status_code, 200)
        self.start()
        self.assertEqual(self.api(f"tables/{VISITS}/records").status_code, 200)

    def test_it_runs_once_with_one_line_in_history(self):
        second, _key = self.connection("Vet notes", "read", ["pets"])
        self.earlier()
        helpers.set_yes(self.conn, second.id, "health", True)
        self.start()
        line, = self.history()
        self.assertEqual((line["actor"], line["record_id"]), ("system", 0))
        self.assertEqual(set(json.loads(line["before"])), {str(self.helper.id), str(second.id)})
        self.assertNotIn("Pet diary", line["before"])
        helpers.set_yes(self.conn, second.id, "health", True)
        helpers.set_lists(self.conn, second.id, self.registry, {VISITS}, {VISITS})
        kept = (self.link(), self.link(second))
        self.start()
        self.start()
        self.assertEqual((self.link(), self.link(second)), kept)
        self.assertEqual(len(self.history()), 1)

    def test_a_household_with_nothing_to_clear_is_told_nothing(self):
        self.start()
        self.assertEqual(self.history(), [])
        self.assertNotIn("before passwords existed was", self.get("/settings/connections"))

    def test_what_an_owner_gave_with_a_password_stays(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        self.approve(self.helper, health="yes", access_hints="yes")
        pantry, _key = self.connection("Pantry", "read", ["stock"])
        self.approve(pantry, sensitive=[MOVES])
        self.not_yet()
        kept = (self.link(), self.link(pantry))
        self.assertTrue(kept[0].reads_health and kept[0].reads_access_hints and kept[1].sensitive_yes)
        self.start()
        self.assertEqual((self.link(), self.link(pantry)), kept)
        self.assertEqual(self.history(), [])

    def test_sensitive_details_given_with_a_password_outlast_an_earlier_health_tick(self):
        helpers.set_yes(self.conn, self.helper.id, "health", True)
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        self.approve(self.helper, health="yes", sensitive=[VISITS])
        given = self.link().sensitive_yes
        self.not_yet()
        self.start()
        self.assertEqual((self.link().reads_health, self.health(self.link())), (False, {VISITS}))
        self.assertEqual(self.link().sensitive_yes, given)
        self.assertEqual(self.api(f"tables/{VISITS}/records?include=sensitive").status_code, 404)

    def test_with_a_password_ticking_again_asks_for_it(self):
        self.earlier()
        self.start()
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        address = self.save(self.helper, health="yes").headers["Location"]
        self.assertIn("Vet visits", self.get(address))
        self.assertEqual(self.api(f"tables/{VISITS}/records").status_code, 404)
        self.approve(self.helper, health="yes")
        self.assertEqual(self.api(f"tables/{VISITS}/records").status_code, 200)

    def test_a_data_file_from_before_connections_is_brought_up_to_date_and_cleared(self):
        self.earlier()
        with db.transaction(self.conn):
            before_connections(self.conn)
            self.conn.execute("DELETE FROM core__migrations WHERE track = 'core' AND number > 26")
        self.conn.execute("PRAGMA user_version = 26")
        self.conn.commit()
        self.assertEqual(self.start().module_problems, {})
        self.assertFalse(self.link().reads_health or self.link().reads_access_hints or self.health(self.link()))
        self.assertEqual(len(self.history()), 1)


class RestoreTests(EarlierTicksTestCase):
    def test_an_older_backup_does_not_bring_them_back(self):
        self.earlier()
        name = self.backup()
        self.start()
        self.put_back(name)
        self.assertFalse(self.link().reads_health or self.link().reads_access_hints or self.health(self.link()))
        self.assertEqual(self.api(f"tables/{VISITS}/records").status_code, 404)
        self.assertEqual(len(self.history()), 1)
        self.start()
        self.assertEqual(len(self.history()), 1)

    def test_nor_when_they_were_ticked_again_since(self):
        self.earlier()
        name = self.backup()
        self.start()
        self.save(self.helper, health="yes")
        self.put_back(name)
        self.assertFalse(self.link().reads_health or self.health(self.link()))

    def test_undo_of_a_restore_made_before_the_update_does_not_either(self):
        self.earlier()
        name = self.backup()
        self.put_back(name)  # its before-restore copy still has the earlier ticks
        self.not_yet()
        self.start()
        self.conn.close()
        restore.undo(self.data, self.report.loaded)
        self.conn = self.connect()
        self.assertFalse(self.link().reads_health or self.link().reads_access_hints or self.health(self.link()))


class WordsTests(EarlierTicksTestCase):
    def test_connections_says_so_until_got_it_is_pressed(self):
        self.earlier()
        self.start()
        page = self.get("/settings/connections")
        self.assertIn(NOTICE, page)
        self.assertIn("Health lists: not given · Access hints: not given", page)
        self.assertEqual(self.post("/settings/connections/earlier-access/seen").status_code, 302)
        self.assertNotIn(NOTICE, self.get("/settings/connections"))
        self.start()
        self.assertNotIn(NOTICE, self.get("/settings/connections"))

    def test_who_gave_it_what_has_the_line_only_where_something_was_cleared(self):
        pantry, _key = self.connection("Pantry", "read", ["stock"])
        self.earlier()
        self.start()
        words = "The program turned off some access given before passwords existed"
        self.assertEqual(self.get(f"/settings/connections/{self.helper.id}/crossed").count(words), 1)
        self.assertNotIn(words, self.get(f"/settings/connections/{pantry.id}/crossed"))
        self.assertFalse(settings.get(self.conn, cleared.DONE) is None)
