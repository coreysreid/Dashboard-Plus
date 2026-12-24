"""Tests for decision 0309: Who uses Dashboard Plus, a record of the people who use it, with one owner made on upgrade and nothing enforced."""
import io
import json
import shutil
import sqlite3
import zipfile
from datetime import date
from unittest import mock

from support import before_connections, EXAMPLE_HOUSEHOLDS, ROOT, TempDirTestCase
from dashboard import __version__
from dashboard.core import backups, db, export, helpers, records, restore, settings, startup, sync, users
from dashboard.web import display
from dashboard.web.app import create_app
import load_example

PORT = 5171
BASE = f"http://127.0.0.1:{PORT}"
PEOPLE = "people__people"
TODAY = date(2026, 6, 1)


def make_pre_0309(path):
    """Turn a data file back into the shape every household had before decision 0309: no list of people who use
    it, core at step 23. Used to test the upgrade of an existing household."""
    conn = sqlite3.connect(path)
    try:
        before_connections(conn)
        conn.execute("DROP TABLE IF EXISTS core__users")
        conn.execute("DELETE FROM core__audit WHERE table_name = 'core__users'")
        for column in ("who", "purpose"):  # added to core__views by migrations 0026 and 0025 (decisions 0342, 0340)
            if column in [r[1] for r in conn.execute("PRAGMA table_info(core__views)")]:
                conn.execute(f"ALTER TABLE core__views DROP COLUMN {column}")
        conn.execute("DELETE FROM core__migrations WHERE track = 'core' AND number >= 24")
        conn.commit()
    finally:
        conn.close()


def snapshot(path) -> dict:
    """Every household table's rows (links and permanent IDs included), every history line and every setting:
    what an upgrade must never change."""
    conn = sqlite3.connect(path)
    try:
        found = {}
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE '%\\_\\_%' "
                                    "ESCAPE '\\' AND name NOT LIKE 'core\\_\\_%' ESCAPE '\\' ORDER BY name"):
            found[name] = conn.execute(f"SELECT * FROM {name} ORDER BY rowid").fetchall()
        found["history"] = conn.execute("SELECT * FROM core__audit WHERE table_name != 'core__users' "
                                        "ORDER BY id").fetchall()
        found["changes"] = conn.execute("SELECT * FROM core__sync_changes ORDER BY rowid").fetchall()
        found["settings"] = conn.execute("SELECT key, value FROM core__settings WHERE key != "
                                         "'connections.earlier_ticks' ORDER BY key").fetchall()  # 0372's own mark
        return found
    finally:
        conn.close()


class UpgradeTests(TempDirTestCase):
    """An existing household gets exactly one owner at start-up, and nothing else of it changes."""

    def test_every_example_household_upgrades_to_exactly_one_owner_and_nothing_else_changes(self):
        for household in EXAMPLE_HOUSEHOLDS:
            with self.subTest(household):
                folder = self.tmp / household
                load_example.load(household, folder, today=TODAY)
                path = folder / "dashboard.db"
                make_pre_0309(path)
                before = snapshot(path)
                startup.prepare(folder, ROOT / "modules")
                after = snapshot(path)
                self.assertEqual(before, after)  # every record, link, ID, history line and setting as it was
                conn = db.connect(path)
                try:
                    found = users.listing(conn)
                    self.assertEqual(len(found), 1)
                    self.assertEqual(found[0]["role"], "owner")
                    self.assertIsNone(found[0]["disabled_at"])
                    living = conn.execute(f"SELECT name, global_id FROM {PEOPLE} WHERE deleted_at IS NULL "
                                          f"AND lives_here = 1").fetchall()
                    if len(living) == 1:
                        self.assertEqual((found[0]["name"], found[0]["people_global_id"]), tuple(living[0]))
                    else:
                        self.assertEqual((found[0]["name"], found[0]["people_global_id"]), ("Me", None))
                    lines = conn.execute("SELECT actor, action FROM core__audit WHERE table_name = 'core__users'"
                                         ).fetchall()
                    self.assertEqual([tuple(r) for r in lines], [("system", "user_first_owner")])
                finally:
                    conn.close()
                backed_up = list((folder / "backups").glob("before-update-*.db"))
                self.assertTrue(backed_up)  # the update backup came first
                startup.prepare(folder, ROOT / "modules")  # a second start changes nothing
                self.assertEqual(snapshot(path), after)
                conn = db.connect(path)
                try:
                    self.assertEqual(len(users.listing(conn)), 1)
                    self.assertEqual(conn.execute("SELECT COUNT(*) FROM core__audit WHERE table_name = 'core__users'"
                                                  ).fetchone()[0], 1)
                finally:
                    conn.close()

    def test_one_person_who_lives_here_names_and_links_the_owner(self):
        load_example.load("taylor", self.tmp / "t", today=TODAY)
        conn = db.connect(self.tmp / "t" / "dashboard.db")
        try:
            owner = users.listing(conn)[0]
            person = conn.execute(f"SELECT name, global_id FROM {PEOPLE} WHERE lives_here = 1").fetchall()
            self.assertEqual(len(person), 1)
            self.assertEqual((owner["name"], owner["people_global_id"]), tuple(person[0]))
        finally:
            conn.close()

    def test_a_household_without_people_gets_me(self):
        shutil.copytree(ROOT / "modules" / "stock", self.tmp / "modules" / "stock")
        data = self.tmp / "data"
        startup.prepare(data, self.tmp / "modules")
        conn = db.connect(data / "dashboard.db")
        try:
            self.assertEqual(users.listing(conn), [])  # setup not finished: nobody yet
            settings.put(conn, "setup.done", True)
        finally:
            conn.close()
        startup.prepare(data, self.tmp / "modules")
        conn = db.connect(data / "dashboard.db")
        try:
            found = users.listing(conn)
            self.assertEqual([(u["name"], u["role"], u["people_global_id"]) for u in found], [("Me", "owner", None)])
        finally:
            conn.close()

    def test_a_turned_off_owner_list_is_never_refilled(self):
        load_example.load("smith", self.tmp / "s", today=TODAY)
        conn = db.connect(self.tmp / "s" / "dashboard.db")
        try:
            self.assertIsNone(users.ensure_owner(conn))  # someone is already in the list
            self.assertEqual(len(users.listing(conn)), 1)
        finally:
            conn.close()


class WebTestCase(TempDirTestCase):
    MODULES = ("people", "stock")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.registry = records.build_registry(self.report.loaded)

    def connect(self):
        conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(conn.close)
        return conn

    def client(self):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def post(self, client, path, **data):
        return client.post(path, base_url=BASE, data={"_csrf": client.csrf, **data})

    def page(self, client):
        return client.get("/settings/who-uses", base_url=BASE).get_data(as_text=True)


class WizardTests(WebTestCase):
    def test_the_wizard_makes_the_first_owner_and_asks_nothing_new(self):
        client = self.client()
        wizard = client.get("/setup", base_url=BASE).get_data(as_text=True)
        self.assertNotIn("Who uses Dashboard Plus", wizard)  # the wizard's words are as before
        modules = [m.name for m in self.report.loaded]
        response = client.post("/setup", base_url=BASE, data={"_csrf": client.csrf, "name_1": "Rosa Garcia",
                                                              "modules": modules})
        self.assertEqual(response.status_code, 302)
        conn = self.connect()
        found = users.listing(conn)
        self.assertEqual([(u["name"], u["role"]) for u in found], [("Rosa Garcia", "owner")])
        rosa = conn.execute(f"SELECT global_id FROM {PEOPLE} WHERE name = 'Rosa Garcia'").fetchone()[0]
        self.assertEqual(found[0]["people_global_id"], rosa)

    def test_two_people_in_the_wizard_give_an_owner_called_me(self):
        client = self.client()
        modules = [m.name for m in self.report.loaded]
        client.post("/setup", base_url=BASE, data={"_csrf": client.csrf, "name_1": "Rosa Garcia",
                                                   "name_2": "Leo Garcia", "modules": modules})
        self.assertEqual([(u["name"], u["people_global_id"]) for u in users.listing(self.connect())], [("Me", None)])


class SettingsPageTests(WebTestCase):
    def setUp(self):
        super().setUp()
        conn = self.connect()
        store = records.Records(conn, self.registry)
        store.create(PEOPLE, {"name": "Rosa Garcia", "lives_here": True})
        store.create(PEOPLE, {"name": "Dr Invented Clinic", "lives_here": False})
        settings.put(conn, "setup.done", True)
        self.owner = users.ensure_owner(conn)

    def uid(self, name):
        return next(u["uid"] for u in users.listing(self.connect()) if u["name"] == name)

    def test_settings_links_to_the_page(self):
        page = self.client().get("/settings", base_url=BASE).get_data(as_text=True)
        self.assertIn('href="/settings/who-uses"', page)

    def test_the_page_lists_people_with_their_role_and_says_nothing_is_enforced(self):
        page = self.page(self.client())
        self.assertIn("<h1>Who uses Dashboard Plus</h1>", page)
        self.assertIn("Rosa Garcia", page)
        self.assertIn("Owner · This is me: Rosa Garcia in People", page)
        self.assertIn("Sign-in comes in a later step.", page)
        self.assertIn("anyone at this computer sees everything, as now", page)
        self.assertIn("The only owner stays on.", page)
        self.assertIn('<optgroup label="Lives here">', page)
        self.assertIn('<optgroup label="Other people">', page)
        self.assertIn("The program listed Rosa Garcia as the first owner", page)

    def test_add_rename_link_turn_off_and_back_on(self):
        client = self.client()
        response = self.post(client, "/settings/who-uses/add", name="  Leo   Garcia ")
        self.assertEqual(response.status_code, 302)
        self.assertIn("Added. They are a member.", client.get(response.location, base_url=BASE).get_data(as_text=True))
        leo = self.uid("Leo Garcia")
        self.assertEqual(users.get(self.connect(), leo)["role"], "member")
        self.post(client, f"/settings/who-uses/{leo}/rename", name="Leo G")
        self.assertEqual(users.get(self.connect(), leo)["name"], "Leo G")
        clinic = self.connect().execute(f"SELECT global_id FROM {PEOPLE} WHERE name = 'Dr Invented Clinic'"
                                        ).fetchone()[0]
        self.post(client, f"/settings/who-uses/{leo}/me", person=clinic)
        self.assertEqual(users.get(self.connect(), leo)["people_global_id"], clinic)
        self.post(client, f"/settings/who-uses/{leo}/me", person="")
        self.assertIsNone(users.get(self.connect(), leo)["people_global_id"])
        self.post(client, f"/settings/who-uses/{leo}/off")
        self.assertIsNotNone(users.get(self.connect(), leo)["disabled_at"])
        page = self.page(client)
        self.assertIn("<h2>Turned off</h2>", page)
        self.assertIn("turned off Leo G", page)
        self.post(client, f"/settings/who-uses/{leo}/on")
        self.assertIsNone(users.get(self.connect(), leo)["disabled_at"])
        actions = [r[0] for r in self.connect().execute(
            "SELECT action FROM core__audit WHERE table_name = 'core__users' ORDER BY id")]
        self.assertEqual(actions, ["user_first_owner", "user_added", "user_renamed", "user_linked", "user_linked",
                                   "user_off", "user_on"])
        actors = {r[0] for r in self.connect().execute(
            "SELECT actor FROM core__audit WHERE table_name = 'core__users' AND action != 'user_first_owner'")}
        self.assertEqual(actors, {"person"})  # nobody signs in yet

    def test_the_last_owner_cannot_be_turned_off(self):
        client = self.client()
        response = self.post(client, f"/settings/who-uses/{self.owner['uid']}/off")
        self.assertEqual(response.status_code, 409)
        self.assertIn("At least one owner must stay on", response.get_data(as_text=True))
        self.assertIsNone(users.get(self.connect(), self.owner["uid"])["disabled_at"])
        with self.assertRaises(users.UserError):
            users.turn_off(self.connect(), self.owner["uid"])

    def test_names_are_checked_and_a_card_number_is_never_kept_or_echoed(self):
        client = self.client()
        for typed, words in (("", "Write a name"), ("x" * 41, "up to 40 characters"),
                             ("Leo 4111 1111 1111 1111", "card number")):
            response = self.post(client, "/settings/who-uses/add", name=typed)
            self.assertEqual(response.status_code, 422, typed)
            self.assertIn(words, response.get_data(as_text=True))
        self.assertNotIn("4111 1111", response.get_data(as_text=True))
        self.assertEqual(len(users.listing(self.connect())), 1)

    def test_one_people_record_is_linked_to_one_person_at_most(self):
        conn = self.connect()
        rosa = conn.execute(f"SELECT global_id FROM {PEOPLE} WHERE name = 'Rosa Garcia'").fetchone()[0]
        other = users.add(conn, "Leo Garcia")
        with self.assertRaises(users.UserError) as refused:
            users.link_person(conn, other["uid"], rosa)
        self.assertIn("already linked to Rosa Garcia", str(refused.exception))
        with self.assertRaises(users.UserError):
            users.link_person(conn, other["uid"], "00000000-0000-4000-8000-000000000000")

    def test_no_pin_password_or_hash_is_kept(self):
        columns = {r[1] for r in self.connect().execute("PRAGMA table_info(core__users)")}
        self.assertEqual(columns, {"id", "uid", "name", "role", "people_global_id", "created_at", "disabled_at"})


class HistoryActorTests(WebTestCase):
    def test_a_user_line_is_accepted_and_named_and_a_person_line_is_never_relabelled(self):
        conn = self.connect()
        settings.put(conn, "setup.done", True)
        owner = users.ensure_owner(conn)
        users.rename(conn, owner["uid"], "Rosa Garcia")
        store = records.Records(conn, self.registry)
        first = store.create(PEOPLE, {"name": "Invented Person"})
        second = store.create(PEOPLE, {"name": "Signed In Person"}, actor=f"user:{owner['uid']}")
        with self.assertRaises(ValueError):
            store.create(PEOPLE, {"name": "Bad"}, actor="user:not-a-uid")
        actors = [r[0] for r in conn.execute("SELECT actor FROM core__audit WHERE table_name = ? ORDER BY id",
                                             (PEOPLE,))]
        self.assertEqual(actors, ["person", f"user:{owner['uid']}"])
        self.assertEqual(display.actor_text("person", conn), "You")  # one person in the list: as before
        page = self.client().get(f"/t/{PEOPLE}/{first}", base_url=BASE).get_data(as_text=True)
        self.assertIn("You added this", page)
        users.add(conn, "Invented Second")
        conn.commit()
        self.assertEqual(display.actor_text("person", conn), "Someone using this computer (before sign-in)")
        self.assertEqual(display.actor_text(f"user:{owner['uid']}", conn), "Rosa Garcia")
        self.assertEqual(display.actor_text("user:00000000-0000-4000-8000-000000000000", conn),
                         "Someone who uses Dashboard Plus")
        page = self.client().get(f"/t/{PEOPLE}/{first}/edit", base_url=BASE).get_data(as_text=True)
        if "Someone using this computer (before sign-in) added this" not in page:  # the record page shows history
            page = self.client().get(f"/t/{PEOPLE}/{first}", base_url=BASE).get_data(as_text=True)
        self.assertIn("Someone using this computer (before sign-in) added this", page)
        self.assertNotIn("You added this", page)
        page = self.client().get(f"/t/{PEOPLE}/{second}/edit", base_url=BASE).get_data(as_text=True)
        if "Rosa Garcia added this" not in page:
            page = self.client().get(f"/t/{PEOPLE}/{second}", base_url=BASE).get_data(as_text=True)
        self.assertIn("Rosa Garcia added this", page)


class NeverLeavesTests(WebTestCase):
    """Users are never exported, never in the change log for other computers and never given to a helper."""

    def setUp(self):
        super().setUp()
        conn = self.connect()
        settings.put(conn, "setup.done", True)
        users.ensure_owner(conn)

    def test_adding_and_changing_people_writes_no_change_line(self):
        conn = self.connect()
        waiting = conn.execute("SELECT COUNT(*) FROM core__sync_changes").fetchone()[0]
        made = users.add(conn, "Kitchen Tablet Person")
        users.rename(conn, made["uid"], "Hall Tablet Person")
        users.turn_off(conn, made["uid"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM core__sync_changes").fetchone()[0], waiting)
        self.assertEqual(sync.check(conn, self.registry), [])

    def test_the_export_holds_no_one_from_the_list(self):
        conn = self.connect()
        users.add(conn, "Kitchen Tablet Person")
        data = export.build(conn, self.registry, __version__)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = archive.namelist()
            everything = b"".join(archive.read(n) for n in names).decode("utf-8", "replace")
        self.assertFalse([n for n in names if "users" in n])
        self.assertNotIn("Kitchen Tablet Person", everything)

    def test_a_helper_can_never_reach_the_list(self):
        conn = self.connect()
        users.add(conn, "Kitchen Tablet Person")
        helper, key = helpers.issue(conn, self.data, "Invented helper", "suggest", [m.name for m in self.report.loaded])
        allowed = helpers.allowed_registry(self.registry, helper)
        self.assertFalse([n for n in allowed if n.startswith("core__")])
        client = self.client()
        for path in ("/api/v1/tables", "/api/v1/tables/core__users/records", "/api/v1/tables/core__users/records/1"):
            response = client.get(path, base_url=BASE, headers={"Authorization": f"Bearer {key}"})
            self.assertNotIn("Kitchen Tablet Person", response.get_data(as_text=True), path)
            if "core__users" in path:
                self.assertIn(response.status_code, (403, 404), path)


class RestoreTests(WebTestCase):
    """A restore keeps the stricter of the backup and today for a person turned off; a pre-upgrade backup works."""

    def setUp(self):
        super().setUp()

        def fill(conn):
            records.Records(conn, self.registry).create(PEOPLE, {"name": "Rosa Garcia", "lives_here": True})
            settings.put(conn, "setup.done", True)
            users.ensure_owner(conn)
            return users.add(conn, "Leo Garcia")
        self.leo = self.with_conn(fill)

    def with_conn(self, work):
        """Run `work` on a connection that is closed straight after, so Windows lets a restore replace the file."""
        conn = db.connect(self.data / "dashboard.db")
        try:
            return work(conn)
        finally:
            conn.close()

    def turn_off(self):
        self.with_conn(lambda conn: users.turn_off(conn, self.leo["uid"]))

    def back_up(self, day=1):
        backups.daily(self.data, today=date(2026, 6, day))
        return f"daily-2026-06-0{day}.db"

    def restore(self, name):
        return restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", name),
                               self.report.loaded)

    def leo_off(self):
        return self.with_conn(lambda conn: users.get(conn, self.leo["uid"])["disabled_at"])

    def test_a_person_turned_off_since_the_backup_stays_turned_off(self):
        name = self.back_up()
        self.turn_off()
        before = self.leo_off()
        result = self.restore(name)
        self.assertEqual(self.leo_off(), before)
        self.assertEqual(result["people_kept_off"], 1)
        self.assertEqual(result["kept_as_today"], 0)  # not counted as a sharing, helper or pairing yes
        line = self.with_conn(lambda conn: conn.execute(
            "SELECT actor, action FROM core__audit WHERE table_name = 'core__users' ORDER BY id DESC LIMIT 1").fetchone())
        self.assertEqual(tuple(line), (restore.KEPT_ACTOR, "user_off_kept"))

    def test_the_restored_page_says_so(self):
        name = self.back_up()
        self.turn_off()
        self.restore(name)
        page = self.client().get("/settings/backups/restored", base_url=BASE).get_data(as_text=True)
        self.assertIn("1 person you had turned off stays turned off in", page)

    def test_a_backup_with_a_person_turned_off_is_put_back_as_it_was(self):
        self.turn_off()
        name = self.back_up()
        self.with_conn(lambda conn: users.turn_on(conn, self.leo["uid"]))
        result = self.restore(name)
        self.assertIsNotNone(self.leo_off())  # the backup's stricter answer stands
        self.assertEqual(result["people_kept_off"], 0)

    def test_undo_keeps_a_person_turned_off_after_the_restore(self):
        name = self.back_up()
        self.restore(name)
        self.turn_off()
        restore.undo(self.data, self.report.loaded)
        self.assertIsNotNone(self.leo_off())

    def test_a_backup_from_before_the_list_restores_with_one_owner_and_its_records(self):
        name = self.back_up()
        path = self.data / "backups" / name
        make_pre_0309(path)
        copy = sqlite3.connect(path)
        counts = copy.execute(f"SELECT COUNT(*) FROM {PEOPLE}").fetchone()[0]
        copy.close()
        self.restore(name)
        found, now = self.with_conn(lambda conn: (
            users.listing(conn), conn.execute(f"SELECT COUNT(*) FROM {PEOPLE}").fetchone()[0]))
        self.assertEqual([(u["name"], u["role"]) for u in found], [("Rosa Garcia", "owner")])
        self.assertEqual(now, counts)

    def test_a_turn_off_while_the_copy_is_prepared_stops_the_restore(self):
        name = self.back_up()
        real = restore._stage

        def stage_then_change(*args, **kwargs):
            found = real(*args, **kwargs)
            self.turn_off()
            return found
        with mock.patch.object(restore, "_stage", side_effect=stage_then_change):
            with self.assertRaises(restore.RestoreError):
                self.restore(name)
        self.assertIsNotNone(self.leo_off())
