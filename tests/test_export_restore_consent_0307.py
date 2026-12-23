"""Tests for decision 0307: health lists leave in an export only with a tick, and a restore never brings back a yes taken back since."""
import io
import json
import shutil
import sqlite3
import zipfile
from datetime import date
from unittest import mock

from support import ROOT, TempDirTestCase
from dashboard import __version__
from dashboard.core import backups, db, export, helpers, records, restore, settings, startup, sync, sync_consent
from dashboard.core import sync_sharing as sharing
from dashboard.web.app import create_app

PORT = 5163
BASE = f"http://127.0.0.1:{PORT}"
PEOPLE, INFO, DOSES = "people__people", "people__important_info", "medicine_doses__doses"
PETS, TREATMENTS, GIVEN, VISITS, WEIGHTS = "pets__pets", "pets__treatments", "pets__given", "pets__vet_visits", \
    "pets__weigh_ins"
HEALTH_SHOWN = {INFO, TREATMENTS, GIVEN, VISITS}  # health lists that are not private history
TITLES = ("Important details", "Treatments and medicine", "Treatments given", "Vet visits")
NOTE = "pets__pets.notes"
SORE_PAW = "Invented sore paw"


def unzip(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


class ConsentTestCase(TempDirTestCase):
    MODULES = ("people", "stock", "medical", "medicine_doses", "pets")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.loaded = self.report.loaded
        self.registry = records.build_registry(self.loaded)
        conn = self.connect()
        settings.put(conn, "household.country", "Australia")
        self.fill(records.Records(conn, self.registry))
        conn.close()

    def connect(self):
        return db.connect(self.data / "dashboard.db")

    def fill(self, store):
        """Invented records in every health list, and one that is not."""
        person = store.create(PEOPLE, {"name": "Rosa Garcia", "lives_here": True})
        med = store.create(INFO, {"person": person, "kind": "medication", "detail": "Invented tablet 5"})
        store.create(DOSES, {"recipient": person, "medication": med, "given_at": "2026-11-20T08:00:00",
                             "amount": "2.5", "unit": "tablet"})
        pet = store.create(PETS, {"name": "Biscuit", "species": "dog"})
        treatment = store.create(TREATMENTS, {"pet": pet, "name": "Invented drops", "kind": "medicine"})
        store.create(GIVEN, {"treatment": treatment, "given_on": "2026-11-20"})
        store.create(VISITS, {"pet": pet, "day": "2026-11-20", "reason": SORE_PAW})
        store.create(WEIGHTS, {"pet": pet, "day": "2026-11-20", "weight": "12.5"})

    def with_conn(self, work):
        conn = self.connect()
        try:
            return work(conn)
        finally:
            conn.close()

    def choose(self, wanted):
        return self.with_conn(lambda conn: sharing.apply(conn, self.registry, wanted))

    def now(self):
        return self.with_conn(lambda conn: sharing.current(conn, self.registry))

    def client(self):
        self.with_conn(lambda conn: settings.put(conn, "setup.done", True))
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client


# ----- part 1: Export my records ------------------------------------------------------------------------------

class ExportHealthTests(ConsentTestCase):
    def build(self, **kwargs):
        return unzip(self.with_conn(lambda conn: export.build(conn, self.registry, __version__, **kwargs)))

    def test_health_lists_are_left_out_unless_asked_for(self):
        files = self.build()
        for name in HEALTH_SHOWN:
            self.assertNotIn(f"{name}.csv", files, name)
        self.assertIn(f"{WEIGHTS}.csv", files)  # an ordinary list is still there
        self.assertIn(f"{PETS}.csv", files)
        everything = b"".join(files.values()).decode("utf-8", "replace")
        for words in (SORE_PAW, "Invented drops", "Invented tablet 5"):
            self.assertNotIn(words, everything)
        manifest = json.loads(files["manifest.json"])
        self.assertFalse(manifest["includes_health_lists"])
        self.assertEqual(sorted(manifest["health_lists_left_out"]), sorted(TITLES))
        readme = files["README.txt"].decode()
        self.assertIn("Health lists left out because you did not tick to include them:", readme)
        for title in TITLES:
            self.assertIn(title, readme)

    def test_the_tick_adds_them_and_private_history_still_never_goes(self):
        files = self.build(include_health=True)
        for name in HEALTH_SHOWN:
            self.assertIn(f"{name}.csv", files, name)
        self.assertIn(SORE_PAW, files[f"{VISITS}.csv"].decode("utf-8-sig"))
        self.assertNotIn(f"{DOSES}.csv", files)  # medicine doses are private history: never exported (0120)
        manifest = json.loads(files["manifest.json"])
        self.assertTrue(manifest["includes_health_lists"])
        self.assertEqual(manifest["health_lists_left_out"], [])
        self.assertIn("Health lists you ticked to include:", files["README.txt"].decode())

    def test_every_export_is_a_line_in_history_with_its_health_yes(self):
        def lines(conn):
            return [json.loads(r[0]) for r in conn.execute(
                "SELECT after FROM core__audit WHERE action = 'export' AND table_name = ? ORDER BY id",
                (export.HISTORY,))]
        self.with_conn(lambda conn: export.record(conn, self.registry, include_health=False, include_deleted=False))
        self.with_conn(lambda conn: export.record(conn, self.registry, include_health=True, include_deleted=True))
        found = self.with_conn(lines)
        self.assertEqual(found[0], {"health_yes": False, "health_lists": [], "include_deleted": False, "detailed": False})
        self.assertEqual(found[1]["health_yes"], True)
        self.assertEqual(sorted(found[1]["health_lists"]), sorted(HEALTH_SHOWN))

    def test_the_backup_stays_complete(self):
        made = backups.daily(self.data, today=date(2026, 6, 1))
        copy = sqlite3.connect(made[0])
        try:
            for name in HEALTH_SHOWN | {DOSES}:
                self.assertEqual(copy.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0], 1, name)
        finally:
            copy.close()


class ExportPageTests(ConsentTestCase):
    def test_the_page_names_the_health_lists_with_a_box_unticked(self):
        client = self.client()
        page = client.get("/settings/export", base_url=BASE).get_data(as_text=True)
        self.assertIn("Health lists are left out unless you tick", page)
        self.assertIn('name="include_health"', page)
        box = page[page.index('name="include_health"') - 200:page.index('name="include_health"') + 200]
        self.assertNotIn("checked", box)
        self.assertIn("Also include my health lists:", page)
        for title in TITLES:
            self.assertIn(title, page)
        self.assertNotIn("Medicine doses", page.split("Health lists are left out")[1])  # private: never offered

    def test_download_without_the_tick_leaves_them_out_and_with_it_adds_them(self):
        client = self.client()
        plain = unzip(client.post("/settings/export", base_url=BASE, data={"_csrf": client.csrf}).data)
        self.assertNotIn(f"{VISITS}.csv", plain)
        ticked = unzip(client.post("/settings/export", base_url=BASE,
                                   data={"_csrf": client.csrf, "include_health": "yes"}).data)
        self.assertIn(f"{VISITS}.csv", ticked)
        found = self.with_conn(lambda conn: [json.loads(r[0])["health_yes"] for r in conn.execute(
            "SELECT after FROM core__audit WHERE action = 'export' ORDER BY id")])
        self.assertEqual(found, [False, True])

    def test_no_health_box_when_no_health_list_is_switched_on(self):
        client = self.client()
        with mock.patch.dict(client.application.config, {"REGISTRY_FOR_REQUEST": lambda: {
                n: i for n, i in self.registry.items() if not i.table.health}}):
            page = client.get("/settings/export", base_url=BASE).get_data(as_text=True)
        self.assertNotIn('name="include_health"', page)


# ----- part 2: a restore keeps today's stricter answer ---------------------------------------------------------

class RestoreTestCase(ConsentTestCase):
    def back_up(self, day=1):
        backups.daily(self.data, today=date(2026, 6, day))
        return f"daily-2026-06-0{day}.db"

    def restore(self, name):
        return restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", name), self.loaded)

    def add_visit(self):
        def work(conn):
            pet = conn.execute(f"SELECT id FROM {PETS}").fetchone()[0]
            records.Records(conn, self.registry).create(VISITS, {"pet": pet, "day": "2026-11-21", "reason": SORE_PAW})
        self.with_conn(work)

    def count(self, table):
        return self.with_conn(lambda conn: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

    def waiting(self, table):
        return self.with_conn(lambda conn: conn.execute(
            "SELECT COUNT(*) FROM core__sync_changes WHERE table_name = ?", (table,)).fetchone()[0])


class RestoreSharingTests(RestoreTestCase):
    def test_a_share_taken_back_since_the_backup_stays_taken_back(self):
        self.choose({VISITS: "shared", NOTE: "shared", WEIGHTS: "shared"})
        self.add_visit()  # written ready to go while shared
        name = self.back_up()
        self.assertGreater(self.waiting(VISITS), 0)
        self.choose({VISITS: "local", NOTE: "local", WEIGHTS: "local"})
        result = self.restore(name)
        now = self.now()
        self.assertEqual(now[VISITS], "local")
        self.assertEqual(now[NOTE], "local")
        self.assertEqual(now[WEIGHTS], "local")
        self.assertEqual(self.waiting(VISITS), 0)  # nothing of a list kept here is left ready to go
        self.assertEqual(self.waiting(WEIGHTS), 0)
        self.assertEqual(result["kept_as_today"], 3)
        self.assertEqual(self.count(VISITS), 2)  # the records themselves came back as they were
        line = self.with_conn(lambda conn: conn.execute(
            "SELECT actor, after FROM core__audit WHERE action = 'sharing_choice' ORDER BY id DESC LIMIT 1").fetchone())
        self.assertEqual(line[0], restore.KEPT_ACTOR)
        self.assertFalse(json.loads(line[1])["loosened"])

    def test_a_backup_that_shares_less_is_put_back_as_it_was(self):
        self.choose({VISITS: "local", NOTE: "local"})
        name = self.back_up()
        self.choose({VISITS: "shared", NOTE: "shared"})
        result = self.restore(name)
        self.assertEqual(self.now()[VISITS], "local")
        self.assertEqual(self.now()[NOTE], "local")
        self.assertEqual(result["kept_as_today"], 0)

    def test_a_health_question_put_back_since_stays_unanswered(self):
        entry = self.choose({INFO: "shared"})
        name = self.back_up()
        self.with_conn(lambda conn: sharing.undo(conn, self.registry, entry))  # the question is back
        self.assertEqual(self.now()[INFO], sharing.ASK)
        self.restore(name)
        self.assertEqual(self.now()[INFO], sharing.ASK)
        self.assertIn(INFO, self.with_conn(lambda conn: sharing.unanswered(conn, self.registry)))

    def test_the_sharing_history_says_it_was_kept_after_a_restore(self):
        self.choose({VISITS: "shared"})
        name = self.back_up()
        self.choose({VISITS: "local"})
        self.restore(name)
        client = self.client()
        page = client.get("/settings/sharing", base_url=BASE).get_data(as_text=True)
        self.assertIn("kept as it was just before a restore", page)

    def test_undo_brings_back_what_the_restore_narrowed_but_not_what_was_taken_back_after(self):
        self.choose({VISITS: "local", NOTE: "local"})
        name = self.back_up()
        self.choose({VISITS: "shared", NOTE: "shared"})
        self.restore(name)  # the backup shares less: both kept here now
        self.assertEqual(self.now()[VISITS], "local")
        # after the restore nobody touched Vet visits, but someone set the note detail... kept here again
        self.choose({NOTE: "shared"})
        self.choose({NOTE: "local"})
        restore.undo(self.data, self.loaded)
        now = self.now()
        self.assertEqual(now[VISITS], "shared")  # the yes from just before the restore, never taken back
        self.assertEqual(now[NOTE], "local")      # taken back after the restore: stays taken back

    def test_undo_keeps_a_share_taken_back_after_the_restore(self):
        self.choose({VISITS: "shared"})
        name = self.back_up()
        self.restore(name)
        self.choose({VISITS: "local"})
        restore.undo(self.data, self.loaded)
        self.assertEqual(self.now()[VISITS], "local")

    def test_a_choice_made_while_the_copy_was_prepared_stops_the_restore(self):
        self.choose({VISITS: "shared"})
        name = self.back_up()
        real = restore._stage

        def stage_then_change(*args, **kwargs):
            found = real(*args, **kwargs)
            self.choose({VISITS: "local"})
            return found
        with mock.patch.object(restore, "_stage", side_effect=stage_then_change):
            with self.assertRaises(restore.RestoreError) as refused:
                self.restore(name)
        self.assertIn(restore.NOTHING_CHANGED, str(refused.exception))
        self.assertEqual(self.now()[VISITS], "local")
        self.assertEqual(sorted(p.name for p in self.data.glob("restore-staging-*")), [])


class RestorePairingTests(RestoreTestCase):
    def agree(self):
        def work(conn):
            sharing.apply(conn, self.registry, {n: "local" for n in sharing.unanswered(conn, self.registry)})
            return sync_consent.record(conn, self.registry, "User 2's laptop", "User 1")
        return self.with_conn(work)

    def consents(self):
        return self.with_conn(lambda conn: sync_consent.consents(conn))

    def test_a_pairing_yes_not_in_todays_records_is_not_brought_back(self):
        self.agree()
        name = self.back_up()
        self.with_conn(lambda conn: (conn.execute(f"DELETE FROM {sync_consent.TABLE}"), conn.commit()))
        result = self.restore(name)
        self.assertEqual(self.consents(), [])
        self.assertEqual(result["kept_as_today"], 1)
        line = self.with_conn(lambda conn: conn.execute(
            "SELECT actor, before FROM core__audit WHERE action = 'sync_consent_not_restored'").fetchone())
        self.assertEqual(line[0], restore.KEPT_ACTOR)
        self.assertEqual(json.loads(line[1])["name"], "User 2's laptop")

    def test_a_pairing_yes_still_there_today_is_kept(self):
        kept = self.agree()
        name = self.back_up()
        self.restore(name)
        self.assertEqual([c["pairing_id"] for c in self.consents()], [kept["pairing_id"]])


class RestoreHelperTests(RestoreTestCase):
    def issue(self, access="suggest", parts=("people", "pets")):
        return self.with_conn(lambda conn: helpers.issue(conn, self.data, "Pet diary helper", access, list(parts)))

    def helper(self, helper_id):
        return self.with_conn(lambda conn: helpers.get(conn, helper_id))

    def sql(self, statement, *params):
        self.with_conn(lambda conn: (conn.execute(statement, params), conn.commit()))

    def test_a_helper_not_in_todays_records_is_turned_off(self):
        made, key = self.issue()
        name = self.back_up()
        self.sql("UPDATE core__helpers SET key_id = 'gone' WHERE id = ?", made.id)  # today has no such helper
        self.restore(name)
        self.assertFalse(self.helper(made.id).active)
        self.assertIsNone(self.with_conn(lambda conn: helpers.verify(conn, self.data, f"Bearer {key}")))

    def test_a_narrower_grant_today_is_kept(self):
        made, _ = self.issue()
        name = self.back_up()
        self.sql("UPDATE core__helpers SET access = 'read', modules = ? WHERE id = ?", json.dumps(["people"]), made.id)
        result = self.restore(name)
        found = self.helper(made.id)
        self.assertTrue(found.active)
        self.assertEqual((found.access, found.modules), ("read", ["people"]))
        self.assertEqual(result["kept_as_today"], 1)

    def test_a_helper_yes_taken_back_today_is_not_brought_back(self):
        columns = self.with_conn(lambda conn: [r[1] for r in conn.execute("PRAGMA table_info(core__helpers)")])
        if "health_yes_at" not in columns:  # decision 0305 adds it; a stand-in until then
            self.sql("ALTER TABLE core__helpers ADD COLUMN health_yes_at TEXT")
        made, _ = self.issue()
        self.sql("UPDATE core__helpers SET health_yes_at = '2026-06-01T00:00:00+00:00' WHERE id = ?", made.id)
        name = self.back_up()
        self.sql("UPDATE core__helpers SET health_yes_at = NULL WHERE id = ?", made.id)
        self.restore(name)
        value = self.with_conn(lambda conn: conn.execute(
            "SELECT health_yes_at FROM core__helpers WHERE id = ?", (made.id,)).fetchone()[0])
        self.assertIsNone(value)

    def test_a_helper_made_and_unchanged_stays_on(self):
        made, key = self.issue()
        name = self.back_up()
        result = self.restore(name)
        self.assertTrue(self.helper(made.id).active)
        self.assertEqual(result["kept_as_today"], 0)
        self.assertIsNotNone(self.with_conn(lambda conn: helpers.verify(conn, self.data, f"Bearer {key}")))

    def test_undo_after_restoring_a_copy_from_before_the_helper_keeps_it_on(self):
        name = self.back_up()
        made, key = self.issue()
        self.restore(name)  # the copy is from before this helper
        restore.undo(self.data, self.loaded)
        self.assertTrue(self.helper(made.id).active)
        self.assertIsNotNone(self.with_conn(lambda conn: helpers.verify(conn, self.data, f"Bearer {key}")))


class RestorePageTests(RestoreTestCase):
    def test_the_restored_page_says_what_was_kept(self):
        self.choose({VISITS: "shared"})
        name = self.back_up()
        self.choose({VISITS: "local"})
        self.restore(name)
        client = self.client()
        page = client.get("/settings/backups/restored", base_url=BASE).get_data(as_text=True)
        self.assertIn("1 yes was not brought back", page)
        self.assertIn("/settings/sharing", page)

    def test_nothing_is_said_when_nothing_was_kept(self):
        name = self.back_up()
        self.restore(name)
        page = self.client().get("/settings/backups/restored", base_url=BASE).get_data(as_text=True)
        self.assertNotIn("was not brought back", page)
