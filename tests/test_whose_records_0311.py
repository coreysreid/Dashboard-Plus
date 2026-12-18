"""Tests for decision 0311: whose records are whose. Health, private and Money records each have an owner kept beside them; an upgraded household's go to its first owner; while sign-in is on a signed-in person sees only their own (and a child's they care for) everywhere, while sign-in is off nothing changes; helpers, sync and restore stay as strict as before."""
import io
import shutil
import sqlite3
import zipfile
from datetime import date, datetime, timedelta, timezone
from unittest import mock

from support import ROOT, TempDirTestCase
from dashboard.core import (backups, db, export, helpers, migrations, ownership, records, restore, settings, startup,
                            sync, tidy, users)
from dashboard.core import users_sign_in as sign_in
from dashboard.web.app import create_app

PORT = 5173
BASE = f"http://127.0.0.1:{PORT}"
PEOPLE, INFO, VISITS, DOSES = "people__people", "people__important_info", "person_visits__visits", "medicine_doses__doses"
ACCOUNTS, MOVES, STOCK = "money__accounts", "money__transactions", "stock__items"
TREATMENTS, PETS = "pets__treatments", "pets__pets"
ROSA_PIN, LEO_FIRST, LEO_PIN = "473920", "582014", "640317"
START = datetime(2026, 6, 1, 9, 0, tzinfo=timezone.utc)
MODULES = ("people", "stock", "person_visits", "medicine_doses", "pets", "money")


class Clock:
    def __init__(self):
        self.at = START

    def __call__(self):
        return self.at


class OwnersCase(TempDirTestCase):
    """Rosa (the first owner, "This is me" for Rosa Garcia in People), Leo (a member, Leo Garcia) and Mia, a child."""

    def setUp(self):
        super().setUp()
        for name in MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        conn = self.connect()
        conn.execute("UPDATE core__modules SET enabled = 1")  # Money starts off (decision 0147)
        self.registry = records.build_registry(self.report.loaded)
        store = records.Records(conn, self.registry)
        self.rosa_p = store.create(PEOPLE, {"name": "Rosa Garcia", "lives_here": True})
        self.leo_p = store.create(PEOPLE, {"name": "Leo Garcia", "lives_here": False})
        self.mia_p = store.create(PEOPLE, {"name": "Mia Garcia", "relationship": "child"})
        settings.put(conn, "setup.done", True)
        self.rosa = users.ensure_owner(conn)["uid"]
        self.leo = users.add(conn, "Leo Garcia")["uid"]
        users.link_person(conn, self.leo, self.gid(PEOPLE, self.leo_p))
        clock = mock.patch.object(sign_in, "now", Clock())
        clock.start()
        self.addCleanup(clock.stop)

    def connect(self):
        conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(conn.close)
        return conn

    def store(self, conn=None):
        return records.Records(conn or self.connect(), self.registry)

    def gid(self, table, record_id):
        return self.connect().execute(f"SELECT global_id FROM {table} WHERE id = ?", (record_id,)).fetchone()[0]

    def owner(self, table, record_id):
        return ownership.owner_of(self.connect(), table, record_id)

    def pins(self, on=True):
        conn = self.connect()
        sign_in.first_owner_pin(conn, self.rosa, ROSA_PIN, ROSA_PIN)
        sign_in.give_first_pin(conn, self.rosa, self.leo, LEO_FIRST, LEO_FIRST)
        sign_in.sign_in(conn, self.leo, LEO_FIRST)
        sign_in.choose_own_pin(conn, self.leo, LEO_PIN, LEO_PIN)
        if on:
            sign_in.turn_on(conn, self.data, self.rosa)

    def client(self, uid=None, pin=None):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/help?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        if uid:
            response = self.post(client, "/sign-in", person=uid, pin=pin)
            self.assertEqual(response.status_code, 302, response.get_data(as_text=True)[:400])
        return client

    def get(self, client, path, status=200):
        response = client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, status, path)
        return response.get_data(as_text=True)

    def post(self, client, path, **data):
        return client.post(path, base_url=BASE, data={"_csrf": client.csrf, **data})

    def two_people_records(self):
        """Rosa's allergy and Leo's, each added on the page by its own person while signed in."""
        self.pins()
        rosa, leo = self.client(self.rosa, ROSA_PIN), self.client(self.leo, LEO_PIN)
        for client, person, detail in ((rosa, self.rosa_p, "Rosa peanut allergy"), (leo, self.leo_p, "Leo pollen allergy")):
            response = self.post(client, f"/t/{INFO}/new", person=str(person), kind="allergy", detail=detail)
            self.assertEqual(response.status_code, 302, response.get_data(as_text=True)[:600])
        conn = self.connect()
        found = {r["detail"]: r["id"] for r in conn.execute(f"SELECT id, detail FROM {INFO}")}
        return rosa, leo, found["Rosa peanut allergy"], found["Leo pollen allergy"]


def opens(page, table) -> set[int]:
    """The records of one list a page links to, by number."""
    import re
    return {int(n) for n in re.findall(rf"/t/{table}/(\d+)", page)}


class OwnerRulesTests(OwnersCase):
    def test_new_records_are_owned_by_whoever_makes_them_while_signed_in(self):
        _, _, rosa_info, leo_info = self.two_people_records()
        self.assertEqual(self.owner(INFO, rosa_info), "user:" + self.rosa)
        self.assertEqual(self.owner(INFO, leo_info), "user:" + self.leo)

    def test_a_dry_run_writes_no_owner_and_still_works_for_someone_who_sees_only_their_own(self):
        self.pins()
        entry = [(INFO, {"person": self.leo_p, "kind": "allergy", "detail": "Leo tried"})]
        conn = self.connect()
        self.assertEqual(self.store(conn).check_create(entry, "person"), {})  # nobody signed in: no owner question
        seeing = self.connect()
        ownership.attach(seeing, self.leo)
        ownership.hide(seeing, self.registry, self.leo)
        self.assertEqual(self.store(seeing).check_create(entry, "person"), {})  # Leo reads back the record being tried
        ownership.forget(seeing)
        self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {INFO}").fetchone()[0], 0)
        self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {ownership.OWNERS} WHERE table_name = ?",
                                      (INFO,)).fetchone()[0], 0)

    def test_household_wide_lists_get_no_owner(self):
        item = self.store().create(STOCK, {"name": "Rice"})
        self.assertIsNone(self.owner(STOCK, item))
        self.assertIsNone(self.owner(PEOPLE, self.rosa_p))

    def test_which_lists_belong_to_one_person(self):
        owned = ownership.owned_names(self.registry)
        for name in (INFO, VISITS, DOSES, TREATMENTS, "pets__given", "pets__vet_visits", ACCOUNTS, MOVES,
                     "money__transfers", "money__budgets", "money__money_back", "money__bank_layouts"):
            self.assertIn(name, owned)
        for name in (PEOPLE, "people__roles", STOCK, PETS, "money__categories", "money__tags", "pets__weights"):
            self.assertNotIn(name, owned)

    def test_with_nobody_signed_in_a_record_about_a_person_who_uses_it_is_theirs(self):
        store = self.store()
        leo_info = store.create(INFO, {"person": self.leo_p, "kind": "allergy", "detail": "Leo dust"})
        mia_info = store.create(INFO, {"person": self.mia_p, "kind": "allergy", "detail": "Mia milk"})
        self.assertEqual(self.owner(INFO, leo_info), "user:" + self.leo)
        self.assertEqual(self.owner(INFO, mia_info), "user:" + self.rosa)  # no carer yet: the first owner

    def test_a_record_follows_the_record_it_links_to(self):
        store = self.store()
        account = store.create(ACCOUNTS, {"name": "Leo everyday", "kind": "everyday", "currency": "AUD"})
        conn = self.connect()
        conn.execute(f"UPDATE {ownership.OWNERS} SET owner = ? WHERE table_name = ? AND record_id = ?",
                     ("user:" + self.leo, ACCOUNTS, account))
        moved = self.store(conn).create(MOVES, {"account": account, "direction": "out", "amount": "4.50"})
        self.assertEqual(self.owner(MOVES, moved), "user:" + self.leo)

    def test_a_pets_records_follow_the_pets_owner_in_people(self):
        store = self.store()
        pet = store.create(PETS, {"name": "Biscuit", "owner": self.leo_p})
        treatment = store.create(TREATMENTS, {"pet": pet, "name": "Worming", "kind": "worming"})
        given = store.create("pets__given", {"treatment": treatment, "given_on": "2026-05-01"}) \
            if "given_on" in self.registry["pets__given"].table.columns else None
        self.assertEqual(self.owner(TREATMENTS, treatment), "user:" + self.leo)
        if given:
            self.assertEqual(self.owner("pets__given", given), "user:" + self.leo)


class SignInOffTests(OwnersCase):
    def test_with_sign_in_off_every_page_shows_every_record_as_before(self):
        _, _, rosa_info, leo_info = self.two_people_records()
        sign_in.turn_off(self.connect(), self.data, self.rosa, ROSA_PIN)
        anyone = self.client()
        self.assertEqual(opens(self.get(anyone, f"/t/{INFO}"), INFO), {rosa_info, leo_info})
        self.get(anyone, f"/t/{INFO}/{rosa_info}")
        self.get(anyone, f"/t/{INFO}/{leo_info}")
        # someone who chose to sign in while it is off still sees everything (decision 0310 lets an owner sign in)
        leo = self.client(self.leo, LEO_PIN)
        self.assertEqual(opens(self.get(leo, f"/t/{INFO}"), INFO), {rosa_info, leo_info})


class SignedInTests(OwnersCase):
    def test_each_person_sees_only_their_own_on_the_list_record_and_search(self):
        rosa, leo, rosa_info, leo_info = self.two_people_records()
        for client, mine, theirs, mine_id, theirs_id in (
                (rosa, "Rosa peanut allergy", "Leo pollen allergy", rosa_info, leo_info),
                (leo, "Leo pollen allergy", "Rosa peanut allergy", leo_info, rosa_info)):
            page = self.get(client, f"/t/{INFO}")
            self.assertEqual(opens(page, INFO), {mine_id})
            self.assertIn("1 record", page)
            shown = self.post(client, f"/t/{INFO}/{mine_id}/reveal", column="detail")
            self.assertTrue(mine in shown.get_data(as_text=True))
            self.get(client, f"/t/{INFO}/{theirs_id}", status=404)
            self.assertEqual(self.post(client, f"/t/{INFO}/{theirs_id}/reveal", column="detail").status_code, 404)
            for path in ("/", "/attention", f"/t/{PEOPLE}/{self.rosa_p}", f"/t/{PEOPLE}/{self.leo_p}", "/to-do"):
                page = self.get(client, path)
                self.assertFalse(theirs in page or f"/t/{INFO}/{theirs_id}" in page, path)

    def test_an_owner_of_the_household_cannot_see_a_members_records_either(self):
        rosa, _, _, leo_info = self.two_people_records()
        self.get(rosa, f"/t/{INFO}/{leo_info}", status=404)
        response = self.post(rosa, f"/t/{INFO}/{leo_info}", detail="changed by someone else")
        self.assertIn(response.status_code, (404, 302))
        self.assertEqual(self.post(rosa, f"/t/{INFO}/{leo_info}/delete").status_code, 404)
        self.assertEqual(self.connect().execute(f"SELECT detail, deleted_at FROM {INFO} WHERE id = ?",
                                                (leo_info,)).fetchone()[:], ("Leo pollen allergy", None))

    def test_household_wide_lists_are_the_same_for_everyone(self):
        rosa, leo, _, _ = self.two_people_records()
        item = self.store().create(STOCK, {"name": "Rice"})
        for client in (rosa, leo):
            self.assertIn(item, opens(self.get(client, f"/t/{STOCK}"), STOCK))
            self.assertEqual(opens(self.get(client, f"/t/{PEOPLE}"), PEOPLE), {self.rosa_p, self.leo_p, self.mia_p})

    def test_money_is_one_persons(self):
        self.pins()
        rosa, leo = self.client(self.rosa, ROSA_PIN), self.client(self.leo, LEO_PIN)
        response = self.post(leo, f"/t/{ACCOUNTS}/new", name="Leo savings jar", kind="savings", currency="AUD",
                             starting_on="2026-05-01", status="open")
        self.assertEqual(response.status_code, 302, response.get_data(as_text=True)[:500])
        account = self.connect().execute(f"SELECT id FROM {ACCOUNTS}").fetchone()[0]
        self.assertEqual(self.owner(ACCOUNTS, account), "user:" + self.leo)
        self.assertTrue("Leo savings jar" in self.get(leo, f"/t/{ACCOUNTS}"))
        self.assertFalse("Leo savings jar" in self.get(rosa, f"/t/{ACCOUNTS}"))
        self.assertFalse("Leo savings jar" in self.get(rosa, "/ledger/money"))
        self.assertTrue("Leo savings jar" in self.get(leo, "/ledger/money"))

    def test_an_export_made_by_a_person_holds_only_their_own(self):
        rosa, leo, rosa_info, leo_info = self.two_people_records()
        for client, mine, theirs in ((rosa, rosa_info, leo_info), (leo, leo_info, rosa_info)):
            response = self.post(client, "/settings/export", include_health="yes")
            self.assertEqual(response.status_code, 200)
            with zipfile.ZipFile(io.BytesIO(response.data)) as kept:
                rows = kept.read(f"{INFO}.csv").decode("utf-8-sig").splitlines()[1:]
            self.assertEqual({int(r.split(",")[0]) for r in rows}, {mine})

    def test_a_link_to_a_record_you_cannot_see_shows_no_name(self):
        rosa, leo, rosa_info, _ = self.two_people_records()
        conn = self.connect()
        store = self.store(conn)
        medicine = store.create(INFO, {"person": self.leo_p, "kind": "medication", "detail": "Secret tablets"})
        dose = store.create(DOSES, {"recipient": self.leo_p, "medication": medicine, "given_at": "2026-05-31T08:00"})
        # The dose is Leo's but the medicine detail it names is Rosa's (as a later hand-over could leave it).
        conn.execute(f"UPDATE {ownership.OWNERS} SET owner = ? WHERE table_name = ? AND record_id = ?",
                     ("user:" + self.rosa, INFO, medicine))
        listed = self.post(leo, f"/t/{DOSES}/show").get_data(as_text=True)  # the list's Show (decision 0120)
        self.assertIn(ownership.CANNOT_SEE, listed)
        self.assertFalse("Secret tablets" in listed)
        page = self.post(leo, f"/t/{DOSES}/{dose}/show").get_data(as_text=True)
        self.assertIn(f"/t/{DOSES}/{dose}", page)
        self.assertFalse("Secret tablets" in page)

    def everywhere(self, client, extra=()):
        """Every page a hidden record could show on: list, Show, search, Home, Needs attention, Things to do and its
        calendar, the People pages' timelines, the visits' calendar and bars, the pets and their treatments."""
        pages = ["/", "/attention", "/to-do", f"/t/{VISITS}", f"/t/{PEOPLE}/{self.rosa_p}",
                 f"/t/{PEOPLE}/{self.leo_p}", "/calendar/pets__given", "/bars/person_visits__visits/visits",
                 f"/t/{TREATMENTS}", f"/t/{TREATMENTS}/suggest?column=name&q=worming", f"/t/{PETS}",
                 *extra]
        text = []
        for path in pages:
            response = client.get(path, base_url=BASE)
            self.assertIn(response.status_code, (200, 404), path)  # a page a list does not offer is not there
            text.append(response.get_data(as_text=True))
        text += [self.post(client, f"/t/{t}/show").get_data(as_text=True) for t in (VISITS, DOSES)]
        text += [self.post(client, f"/t/{PEOPLE}/{p}/show").get_data(as_text=True) for p in (self.rosa_p, self.leo_p)]
        return "\n".join(text)

    def test_history_shows_only_lines_about_records_this_person_can_see(self):
        _, _, rosa_info, leo_info = self.two_people_records()
        conn = self.connect()
        for record_id in (rosa_info, leo_info):
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                         "VALUES ('2026-12-18T09:00:00', 'user', ?, ?, ?, '{}', ?)",
                         (tidy.TIDY, INFO, record_id, '{"field": "detail", "choice": "x", "columns": {}}'))
        conn.commit()
        self.assertEqual({e["record_id"] for e in tidy.recent(self.store(conn))}, {rosa_info, leo_info})  # nobody hidden
        for uid, mine in ((self.leo, leo_info), (self.rosa, rosa_info)):
            seeing = self.connect()
            ownership.attach(seeing, uid)
            ownership.hide(seeing, self.registry, uid)
            self.assertEqual({e["record_id"] for e in tidy.recent(self.store(seeing))}, {mine})
            ownership.forget(seeing)

    def test_nothing_of_anothers_shows_on_any_page_where_it_could(self):
        self.pins()
        rosa, leo = self.client(self.rosa, ROSA_PIN), self.client(self.leo, LEO_PIN)
        soon = "2026-12-20"
        for client, person, kind, pet in ((rosa, self.rosa_p, "dentist", "Rosa cat"), (leo, self.leo_p, "optometrist", "Leo dog")):
            response = self.post(client, f"/t/{VISITS}/new", person=str(person), day="2026-12-01", kind=kind,
                                 reason=f"{pet} owner check", follow_up=soon)
            self.assertEqual(response.status_code, 302, kind)
        pets = {}
        for client, person, name in ((rosa, self.rosa_p, "Rosa cat"), (leo, self.leo_p, "Leo dog")):
            pets[name] = self.store().create(PETS, {"name": name, "owner": person})
            response = self.post(client, f"/t/{TREATMENTS}/new", pet=str(pets[name]), name=f"{name} worming paste",
                                 kind="worming", next_due=soon)
            self.assertEqual(response.status_code, 302, name)
        mine = self.everywhere(rosa)
        theirs = self.everywhere(leo)
        self.assertIn("Rosa cat worming paste", mine)
        self.assertNotIn("Leo dog worming paste", mine)
        self.assertNotIn("Optometrist", mine)
        self.assertIn("Leo dog worming paste", theirs)
        self.assertNotIn("Rosa cat worming paste", theirs)
        self.assertNotIn("Dentist", theirs)
        self.assertIn("Leo dog", mine)  # the pet itself is household-wide


class ChildTests(OwnersCase):
    def test_a_childs_carer_sees_the_childs_records_and_nobody_else_does(self):
        self.pins()
        rosa, leo = self.client(self.rosa, ROSA_PIN), self.client(self.leo, LEO_PIN)
        self.assertIn("Mia Garcia", self.get(rosa, "/settings/who-uses"))
        response = self.post(rosa, "/settings/who-uses/carer", child=self.gid(PEOPLE, self.mia_p), carer=self.rosa)
        self.assertEqual(response.status_code, 302)
        self.assertIn("Cared for by Rosa Garcia", self.get(rosa, "/settings/who-uses"))
        store = self.store()  # nobody signed in: a helper's suggestion or a file brought in
        by_nobody = store.create(INFO, {"person": self.mia_p, "kind": "allergy", "detail": "Mia milk"})
        self.assertEqual(self.owner(INFO, by_nobody), "child:" + self.gid(PEOPLE, self.mia_p))
        self.post(rosa, f"/t/{INFO}/new", person=str(self.mia_p), kind="dietary", detail="Mia no nuts")
        self.post(leo, f"/t/{INFO}/new", person=str(self.mia_p), kind="condition", detail="Mia asthma by Leo")
        ids = {r["detail"]: r["id"] for r in self.connect().execute(f"SELECT id, detail FROM {INFO}")}
        self.assertEqual(self.owner(INFO, ids["Mia no nuts"]), "child:" + self.gid(PEOPLE, self.mia_p))
        self.assertEqual(self.owner(INFO, ids["Mia asthma by Leo"]), "user:" + self.leo)  # stays Leo's (stage 4)
        self.assertEqual(opens(self.get(rosa, f"/t/{INFO}"), INFO), {ids["Mia milk"], ids["Mia no nuts"]})
        self.assertEqual(opens(self.get(leo, f"/t/{INFO}"), INFO), {ids["Mia asthma by Leo"]})

    def test_a_carer_is_named_once_and_only_for_a_child(self):
        conn = self.connect()
        with self.assertRaises(ownership.OwnershipError):
            ownership.name_carer(conn, self.gid(PEOPLE, self.rosa_p), self.rosa)  # Rosa uses Dashboard Plus
        ownership.name_carer(conn, self.gid(PEOPLE, self.mia_p), self.leo)
        with self.assertRaises(ownership.OwnershipError) as refused:
            ownership.name_carer(conn, self.gid(PEOPLE, self.mia_p), self.rosa)
        self.assertIn("Changing it is a hand-over", str(refused.exception))  # decision 0312
        self.assertEqual(ownership.carer_rows(conn)[0][:2], (self.gid(PEOPLE, self.mia_p), self.leo))

    def test_a_birthday_under_eighteen_makes_a_child(self):
        teen = self.store().create(PEOPLE, {"name": "Teen Garcia", "birthday": "2015-03-01"})
        adult = self.store().create(PEOPLE, {"name": "Adult Garcia", "birthday": "1990-03-01"})
        found = {c["name"] for c in ownership.children(self.connect())}
        self.assertEqual(found, {"Mia Garcia", "Teen Garcia"})
        self.assertTrue(teen and adult)

    def test_only_a_signed_in_owner_names_a_carer_while_sign_in_is_on(self):
        self.pins()
        leo = self.client(self.leo, LEO_PIN)
        response = self.post(leo, "/settings/who-uses/carer", child=self.gid(PEOPLE, self.mia_p), carer=self.leo)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(ownership.carer_rows(self.connect()), [])


def make_before_0311(path):
    """Turn a data file back into its shape before decision 0311: no owners, no carers, core at step 25."""
    conn = sqlite3.connect(path)
    try:
        conn.execute(f"DROP TABLE {ownership.OWNERS}")
        conn.execute(f"DROP TABLE {ownership.CARERS}")
        conn.execute("DELETE FROM core__migrations WHERE track = 'core' AND number >= 26")
        conn.commit()
    finally:
        conn.close()


def module_rows(path) -> dict:
    """Every row of every module list, every history line and every permanent ID, to compare before and after."""
    conn = sqlite3.connect(path)
    try:
        names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE "
                                            "'core\\_\\_%' ESCAPE '\\' AND name NOT LIKE 'sqlite%' ORDER BY name")]
        found = {n: [tuple(r) for r in conn.execute(f"SELECT * FROM {n} ORDER BY rowid")] for n in names}
        found["core__audit"] = [tuple(r) for r in conn.execute("SELECT * FROM core__audit ORDER BY id")]
        found["core__sync_changes"] = [tuple(r) for r in conn.execute("SELECT * FROM core__sync_changes ORDER BY seq")]
        return found
    finally:
        conn.close()


class UpgradeTests(OwnersCase):
    def test_an_upgraded_household_keeps_every_record_and_its_first_owner_owns_them(self):
        store = self.store()
        kept = [store.create(INFO, {"person": p, "kind": "allergy", "detail": f"Allergy {p}"})
                for p in (self.rosa_p, self.leo_p, self.mia_p)]
        account = store.create(ACCOUNTS, {"name": "Everyday", "kind": "everyday", "currency": "AUD"})
        path = self.data / "dashboard.db"
        make_before_0311(path)
        before = module_rows(path)
        backups_before = set((self.data / "backups").glob("before-update-*.db"))
        report = startup.prepare(self.data, self.tmp / "modules")
        self.assertIn("core 0026", " ".join(report.applied))
        self.assertTrue(set((self.data / "backups").glob("before-update-*.db")) - backups_before)  # backed up first
        self.assertEqual(module_rows(path), before)  # nothing a household saved changed
        conn = self.connect()
        rows = conn.execute(f"SELECT table_name, record_id, owner, how FROM {ownership.OWNERS} ORDER BY 1, 2").fetchall()
        self.assertEqual([tuple(r) for r in rows],
                         [(ACCOUNTS, account, "user:" + self.rosa, "upgrade")]
                         + [(INFO, i, "user:" + self.rosa, "upgrade") for i in kept])
        startup.prepare(self.data, self.tmp / "modules")  # a second start finds nothing to do
        self.assertEqual([tuple(r) for r in self.connect().execute(
            f"SELECT table_name, record_id, owner, how FROM {ownership.OWNERS} ORDER BY 1, 2")], [tuple(r) for r in rows])
        self.assertEqual(module_rows(path), before)

    def test_after_the_upgrade_the_first_owner_sees_everything_and_others_see_nothing_kept_before(self):
        store = self.store()
        old = store.create(INFO, {"person": self.leo_p, "kind": "allergy", "detail": "Leo old allergy"})
        make_before_0311(self.data / "dashboard.db")
        startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.owner(INFO, old), "user:" + self.rosa)  # nobody new gains it, even the person it is about
        self.pins()
        self.assertEqual(opens(self.get(self.client(self.rosa, ROSA_PIN), f"/t/{INFO}"), INFO), {old})
        self.assertEqual(opens(self.get(self.client(self.leo, LEO_PIN), f"/t/{INFO}"), INFO), set())


class RestoreTests(OwnersCase):
    def back_up(self, day):
        backups.daily(self.data, today=date(2026, 6, day))
        return f"daily-2026-06-0{day}.db"

    def restore(self, name):
        return restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", name), self.report.loaded)

    def test_a_restore_keeps_owners_and_todays_carers(self):
        _, _, rosa_info, leo_info = self.two_people_records()
        conn = self.connect()
        conn.close()
        name = self.back_up(1)
        conn = self.connect()
        ownership.name_carer(conn, self.gid(PEOPLE, self.mia_p), self.rosa)  # named after the copy was made
        conn.close()
        self.restore(name)
        conn = self.connect()
        self.assertEqual(ownership.owner_of(conn, INFO, rosa_info), "user:" + self.rosa)
        self.assertEqual(ownership.owner_of(conn, INFO, leo_info), "user:" + self.leo)
        self.assertEqual([r[:2] for r in ownership.carer_rows(conn)], [(self.gid(PEOPLE, self.mia_p), self.rosa)])

    def test_a_copy_from_before_0311_gives_its_records_to_its_first_owner(self):
        store = self.store()
        old = store.create(INFO, {"person": self.leo_p, "kind": "allergy", "detail": "Leo old allergy"})
        name = self.back_up(2)
        make_before_0311(self.data / "backups" / name)
        conn = self.connect()
        conn.execute(f"DELETE FROM {INFO} WHERE id = ?", (old,))  # only the copy has it now, so no owner today
        conn.commit()
        conn.close()
        self.restore(name)
        self.assertEqual(self.owner(INFO, old), "user:" + self.rosa)

    def test_today_s_owner_wins_over_the_copys(self):
        _, _, rosa_info, leo_info = self.two_people_records()
        name = self.back_up(3)
        conn = self.connect()
        # Today Rosa's allergy is handed to Leo (as a later stage could do); the copy still says Rosa.
        conn.execute(f"UPDATE {ownership.OWNERS} SET owner = ? WHERE table_name = ? AND record_id = ?",
                     ("user:" + self.leo, INFO, rosa_info))
        conn.commit()
        conn.close()
        self.restore(name)
        self.assertEqual(self.owner(INFO, rosa_info), "user:" + self.leo)  # a restore never moves it back


class HelperTests(OwnersCase):
    def test_the_helper_api_reads_as_before_whether_sign_in_is_on_or_off(self):
        _, _, rosa_info, leo_info = self.two_people_records()
        conn = self.connect()
        every = sorted(m.name for m in self.report.loaded)
        helper, key = helpers.issue(conn, self.data, "Reader", "read", every)
        helpers.set_yes(conn, helper.id, "health", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        api = app.test_client()
        response = api.get(f"/api/v1/tables/{INFO}/records", base_url=BASE, headers={"Authorization": f"Bearer {key}"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual({r["id"] for r in response.get_json()["records"]}, {rosa_info, leo_info})


class SpeedTests(OwnersCase):
    def count(self, client, path) -> int:
        asked = []
        real = db.connect

        def counting(where):
            conn = real(where)
            conn.set_trace_callback(asked.append)
            return conn
        with mock.patch.object(db, "connect", counting):
            self.get(client, path)
        return len(asked)

    def test_hiding_asks_the_same_number_of_questions_however_many_records_there_are(self):
        rosa, leo, _, _ = self.two_people_records()
        paths = (f"/t/{INFO}", "/", f"/t/{PEOPLE}/{self.leo_p}")
        few = {p: self.count(leo, p) for p in paths}
        store = self.store()
        for n in range(60):
            store.create(INFO, {"person": self.rosa_p, "kind": "allergy", "detail": f"Rosa more {n}"})
            store.create(INFO, {"person": self.leo_p, "kind": "allergy", "detail": f"Leo more {n}"})
        many = {p: self.count(leo, p) for p in paths}
        self.assertEqual(many, few)
        owned = len(ownership.owned_names(records.build_registry(self.report.loaded)))
        for path in (f"/t/{STOCK}", f"/t/{INFO}"):
            hiding = self.count(leo, path)
            with mock.patch.object(ownership, "hide", lambda *a: None):
                plain = self.count(leo, path)
            self.assertLessEqual(hiding - plain, 1 + owned, path)  # one look-up plus one hiding view per owned list
        sign_in.turn_off(self.connect(), self.data, self.rosa, ROSA_PIN)
        off = self.client()
        before = self.count(off, f"/t/{STOCK}")
        with mock.patch.object(ownership, "hide", lambda *a: self.fail("hidden while sign-in is off")):
            self.assertEqual(self.count(off, f"/t/{STOCK}"), before)

