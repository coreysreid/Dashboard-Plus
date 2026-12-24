"""Tests for decision 0335: Erase for good, off until the household allows it, one deleted record at a time after typing ERASE, its values gone from the record, its history and every copy kept, with a plain line that it happened. All data is invented."""
import io
import json
import re
import shutil
import sqlite3
import zipfile
from datetime import date
from unittest import mock

from support import ROOT, TempDirTestCase, share_as_before_0306
import test_food_from_stock_0182 as food
from dashboard import __version__
from dashboard.core import actions, db, erase, backups, export, proposals, records, restore, settings, shopping, \
    startup, sync_consent, sync_sharing, tidy, users
from dashboard.core.records import RecordNotFound, ValidationError
from dashboard.web import display
from dashboard.web.app import create_app

PORT = 5335
BASE = f"http://127.0.0.1:{PORT}"
PEOPLE, PETS, TREATMENTS, GIVEN = "people__people", "pets__pets", "pets__treatments", "pets__given"
INFO, DOCS, PLACES, ITEMS = "people__important_info", "documents__documents", "documents__copy_places", "stock__items"
SECRETS = ("Quillfeather", "striped tortoiseshell", "marmalade habit")
OP = "op-0123456789abcdef"


def plain(response) -> str:
    text = re.sub(r"<[^>]+>", " ", re.sub(r"<style.*?</style>", " ", response.get_data(as_text=True), flags=re.S))
    return re.sub(r"\s+", " ", text).replace("&#39;", "'").replace("&#34;", '"')


class EraseTestCase(TempDirTestCase):
    MODULES = ("people", "pets", "stock", "documents")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.path = self.data / "dashboard.db"
        self.conn = db.connect(self.path)
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        settings.put(self.conn, "setup.done", True)

    def client(self):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k",
                         extra_backup_dir=self.tmp / "second")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def allow(self):
        erase.set_allowed(self.conn, "on")

    def pet(self, delete=True):
        """A pet whose three details went through create and two changes, then (usually) an ordinary delete."""
        pet = self.store.create(PETS, {"name": SECRETS[0], "species": "cat", "breed": "tabby"})
        self.store.update(PETS, pet, {"breed": SECRETS[1]})
        self.store.update(PETS, pet, {"notes": SECRETS[2]})
        if delete:
            self.store.delete(PETS, pet)
        return pet

    def dump(self) -> str:
        """Every value of every table, as text."""
        tables = [r[0] for r in self.conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        return "\n".join(str(tuple(r)) for t in tables for r in self.conn.execute(f"SELECT * FROM {t}"))

    def assertGone(self, *words):
        text, raw = self.dump(), self.path.read_bytes()
        for word in words:
            self.assertNotIn(word, text)
            self.assertNotIn(word.encode("utf-8"), raw)  # nor in an unused part of the data file

    def history_rows(self, table, record_id):
        return self.conn.execute("SELECT * FROM core__audit WHERE table_name = ? AND record_id = ? ORDER BY id",
                                 (table, record_id)).fetchall()


class ChoiceTests(EraseTestCase):
    def test_it_is_off_by_default_and_every_way_in_is_refused_in_plain_words(self):
        pet, client = self.pet(), self.client()
        before = self.dump()
        self.assertFalse(erase.allowed(self.conn))
        self.assertNotIn("Erase for good", plain(client.get(f"/t/{PETS}/{pet}", base_url=BASE)))
        for response in (client.get(f"/t/{PETS}/{pet}/erase", base_url=BASE),
                         client.post(f"/t/{PETS}/{pet}/erase", data={"_csrf": client.csrf, "typed": "ERASE"},
                                     base_url=BASE)):
            self.assertEqual(response.status_code, 403)
            self.assertIn("Erase for good is switched off for this household, so nothing was erased", plain(response))
        with self.assertRaises(erase.EraseRefused):
            erase.erase(self.store, PETS, pet, "ERASE")
        self.assertEqual(self.dump(), before)

    def test_settings_offers_the_choice_saves_it_and_keeps_a_line_only_when_it_changes(self):
        client = self.client()
        page = client.get("/settings/home", base_url=BASE)
        self.assertIn("Allow Erase for good", plain(page))
        self.assertIn("Off keeps every deleted record, so it can always be brought back", plain(page))
        self.assertIn('<option value="off" selected>', page.get_data(as_text=True))
        form = {"_csrf": client.csrf, "modules": list(self.MODULES), "country": "", "storeys": "1"}
        for was, choice in (("off", "on"), ("on", "on"), ("on", "off")):
            data = dict(form, erase_for_good=choice, erase_for_good_was=was)
            self.assertEqual(client.post("/settings", data=data, base_url=BASE).status_code, 302)
            self.assertEqual(erase.allowed(self.conn), choice == "on")
        lines = self.conn.execute("SELECT actor, before, after FROM core__audit WHERE action = ?",
                                  (erase.CHOICE_ACTION,)).fetchall()
        self.assertEqual([json.loads(r["after"])["erase_for_good"] for r in lines], ["on", "off"])
        client.post("/settings", data=form, base_url=BASE)  # a page opened before this choice existed changes nothing
        self.assertFalse(erase.allowed(self.conn))
        bad = client.post("/settings", data=dict(form, erase_for_good="maybe"), base_url=BASE)
        self.assertEqual(bad.status_code, 422)
        self.assertIn("Choose on or off.", plain(bad))
        client.post("/setup", data=dict(form, erase_for_good="on"), base_url=BASE)  # the first-run questions never ask
        self.assertFalse(erase.allowed(self.conn))

    def test_a_settings_page_left_open_since_before_a_change_does_not_undo_it(self):
        self.allow()
        client = self.client()
        self.assertIn('name="erase_for_good_was" value="on"',
                      client.get("/settings/home", base_url=BASE).get_data(as_text=True))
        form = {"_csrf": client.csrf, "modules": list(self.MODULES), "country": "", "storeys": "1"}
        stale = dict(form, erase_for_good="on", erase_for_good_was="on")
        erase.set_allowed(self.conn, "off")  # switched off in another tab since
        self.assertEqual(client.post("/settings", data=stale, base_url=BASE).status_code, 302)
        self.assertFalse(erase.allowed(self.conn))
        client.post("/settings", data=dict(form, erase_for_good="on"), base_url=BASE)  # which page asked is not known
        self.assertFalse(erase.allowed(self.conn))
        wrong = client.post("/settings", data=dict(stale, storeys="99"), base_url=BASE)  # shown again after a mistake
        self.assertEqual(wrong.status_code, 422)
        self.assertIn('name="erase_for_good_was" value="on"', wrong.get_data(as_text=True))
        self.allow()  # and a page that showed off leaves it on when it is saved unchanged
        client.post("/settings", data=dict(form, erase_for_good="off", erase_for_good_was="off"), base_url=BASE)
        self.assertTrue(erase.allowed(self.conn))

    def test_the_choice_and_its_history_line_are_saved_together_or_not_at_all(self):
        self.conn.execute("CREATE TRIGGER stop BEFORE INSERT ON core__audit BEGIN SELECT RAISE(ABORT, 'stopped'); END")
        with self.assertRaises(sqlite3.Error):
            self.allow()
        self.assertFalse(erase.allowed(self.conn))

    def back_up(self) -> restore.Copy:
        name = backups.daily(self.data, today=date(2026, 6, 1))[0].name
        return restore.get({"data": self.data / "backups"}, "data", name)

    def after(self, work):
        """Close the data file, do a restore or its undo, and say whether the switch is on afterwards."""
        self.conn.close()
        entry = work()
        self.conn = db.connect(self.path)
        self.addCleanup(self.conn.close)
        return entry, erase.allowed(self.conn)

    def test_restoring_a_backup_never_switches_it_back_on(self):
        self.allow()
        copy = self.back_up()
        erase.set_allowed(self.conn, "off")
        entry, on = self.after(lambda: restore.restore(self.data, copy, self.report.loaded))
        self.assertFalse(on)
        self.assertEqual(entry["kept_as_today"], 1)
        line = self.conn.execute("SELECT actor, after FROM core__audit WHERE action = ? ORDER BY id DESC LIMIT 1",
                                 (erase.CHOICE_ACTION,)).fetchone()
        self.assertEqual((line["actor"], json.loads(line["after"])), (restore.KEPT_ACTOR, {"erase_for_good": "off"}))

    def test_a_backup_from_when_it_was_off_puts_it_off_and_undo_follows_only_a_change_made_since(self):
        copy = self.back_up()
        self.allow()
        self.assertFalse(self.after(lambda: restore.restore(self.data, copy, self.report.loaded))[1])
        self.assertTrue(self.after(lambda: restore.undo(self.data, self.report.loaded))[1])
        self.after(lambda: restore.restore(self.data, copy, self.report.loaded))
        self.allow()
        erase.set_allowed(self.conn, "off")  # a person's own answer, given after the restore
        self.assertFalse(self.after(lambda: restore.undo(self.data, self.report.loaded))[1])

    def test_a_helper_has_no_way_to_it(self):
        self.allow()
        pet, client = self.pet(), self.client()
        rules = [r.rule for r in client.application.url_map.iter_rules() if "erase" in r.rule]
        self.assertEqual(set(rules), {"/t/<table>/<int:record_id>/erase"})
        with self.assertRaises(erase.EraseRefused):
            erase.erase(self.store, PETS, pet, "ERASE", actor="agent:kitchen")
        self.assertIn(SECRETS[1], self.dump())


class ConfirmTests(EraseTestCase):
    def test_the_page_says_what_goes_and_what_stays_and_needs_the_word_and_the_token(self):
        self.allow()
        pet, client = self.pet(), self.client()
        self.assertIn(f'href="/t/{PETS}/{pet}/erase"', client.get(f"/t/{PETS}/{pet}", base_url=BASE).get_data(as_text=True))
        page = plain(client.get(f"/t/{PETS}/{pet}/erase", base_url=BASE))
        for words in ("This cannot be undone.", "The details in 4 history entries of this record.",
                      "Older backups may still hold it", "Restoring one of those backups brings this record's details "
                      "back", str(self.data / "backups"), "Type ERASE to go ahead"):
            self.assertIn(words, page)
        for typed in ("", "erase", "yes"):
            refused = client.post(f"/t/{PETS}/{pet}/erase", data={"_csrf": client.csrf, "typed": typed}, base_url=BASE)
            self.assertEqual(refused.status_code, 422)
            self.assertIn("Nothing was erased.", plain(refused))
        self.assertEqual(client.post(f"/t/{PETS}/{pet}/erase", data={"typed": "ERASE"}, base_url=BASE).status_code, 400)
        self.assertIn(SECRETS[1], self.dump())
        done = client.post(f"/t/{PETS}/{pet}/erase", data={"_csrf": client.csrf, "typed": "ERASE"}, base_url=BASE)
        self.assertEqual((done.status_code, done.headers["Location"]), (303, f"/t/{PETS}/{pet}"))
        page = plain(client.get(f"/t/{PETS}/{pet}", base_url=BASE))
        self.assertIn("Erased for good on", page)
        self.assertIn("You changed: Erased", page)
        self.assertNotIn("Restore it", page)
        again = client.post(f"/t/{PETS}/{pet}/erase", data={"_csrf": client.csrf, "typed": "ERASE"}, base_url=BASE)
        self.assertEqual(again.status_code, 409)
        self.assertIn("already erased for good", plain(again))

    def test_a_record_that_is_not_deleted_is_refused_and_has_no_button(self):
        self.allow()
        pet, client = self.pet(delete=False), self.client()
        self.assertNotIn("Erase for good", plain(client.get(f"/t/{PETS}/{pet}", base_url=BASE)))
        response = client.post(f"/t/{PETS}/{pet}/erase", data={"_csrf": client.csrf, "typed": "ERASE"}, base_url=BASE)
        self.assertEqual(response.status_code, 409)
        self.assertIn("Only a deleted record can be erased for good", plain(response))
        self.assertEqual(self.store.get(PETS, pet)["breed"], SECRETS[1])
        self.assertEqual(client.get(f"/t/{PETS}/999/erase", base_url=BASE).status_code, 404)

    def test_a_list_agreed_to_be_shared_with_another_computer_is_refused(self):
        self.allow()
        share_as_before_0306(self.conn, self.report.loaded)
        sync_sharing.apply(self.conn, self.registry, {n: "local" for n in sync_sharing.unanswered(self.conn, self.registry)})
        pet = self.pet()
        health = self.store.create(TREATMENTS, {"pet": self.store.create(PETS, {"name": "Biscuit", "species": "dog"}),
                                                "name": "Drops", "kind": "flea"})
        self.store.delete(TREATMENTS, health)
        sync_consent.record(self.conn, self.registry, "User 2's laptop", "User 1")
        with self.assertRaises(erase.EraseRefused) as caught:
            erase.erase(self.store, PETS, pet, "ERASE")
        self.assertIn("Erasing on every computer at once comes later", str(caught.exception))
        self.assertIn(SECRETS[1], self.dump())
        erase.erase(self.store, TREATMENTS, health, "ERASE")  # a list kept here was never part of that yes


class EffectTests(EraseTestCase):
    def setUp(self):
        super().setUp()
        self.allow()

    def test_every_value_is_gone_and_who_when_and_the_erase_line_stay(self):
        share_as_before_0306(self.conn, self.report.loaded)  # so the change log holds its values too
        pet = self.pet()
        self.assertIn(SECRETS[1], " ".join(r[0] for r in self.conn.execute("SELECT patch FROM core__sync_changes")))
        before = [(r["id"], r["at"], r["actor"], r["action"]) for r in self.history_rows(PETS, pet)]
        self.assertTrue(erase.erase(self.store, PETS, pet, "ERASE"))
        self.assertGone(*SECRETS)
        rows = self.history_rows(PETS, pet)
        self.assertEqual([(r["id"], r["at"], r["actor"], r["action"]) for r in rows[:-1]], before)
        for row in rows[:-1]:
            for side in (row["before"], row["after"]):
                self.assertIn(side, (None, json.dumps(erase.MARK)))
        self.assertEqual((rows[-1]["action"], rows[-1]["actor"], rows[-1]["before"]), (erase.ACTION, "person", None))
        self.assertEqual(json.loads(rows[-1]["after"]), {"_erased": True, "entries": 4})
        row = dict(self.conn.execute(f"SELECT * FROM {PETS} WHERE id = ?", (pet,)).fetchone())
        self.assertEqual(row["name"], "Erased record")
        self.assertTrue(row["deleted_at"] and row["global_id"])
        self.assertEqual([k for k in self.registry[PETS].table.columns if row.get(k) is not None], ["name"])
        self.assertTrue(db.integrity_ok(self.conn))

    def test_only_that_record_changes_and_counts_stay_as_they_were(self):
        other = self.store.create(PETS, {"name": "Biscuit", "species": "dog", "notes": "keeps this"})
        pet = self.pet()
        kept, line = self.store.get(PETS, other), [tuple(r) for r in self.history_rows(PETS, other)]
        erase.erase(self.store, PETS, pet, "ERASE")
        self.assertEqual(self.store.count(PETS), 1)
        self.assertEqual(self.store.get(PETS, other), kept)
        self.assertEqual([tuple(r) for r in self.history_rows(PETS, other)], line)

    def test_it_can_never_be_brought_back(self):
        pet, client = self.pet(), self.client()
        erase.erase(self.store, PETS, pet, "ERASE")
        with self.assertRaises(ValidationError):
            self.store.restore(PETS, pet)
        response = client.post(f"/t/{PETS}/{pet}/restore", data={"_csrf": client.csrf}, base_url=BASE)
        self.assertEqual(response.status_code, 409)
        self.assertIn("Erased for good on", plain(response))

    def test_ordinary_delete_and_restore_are_unchanged(self):
        pet = self.pet()
        self.store.restore(PETS, pet)
        self.assertEqual(self.store.get(PETS, pet)["notes"], SECRETS[2])
        self.assertEqual([r["action"] for r in self.history_rows(PETS, pet)],
                         ["create", "update", "update", "delete", "restore"])

    def test_a_record_linked_from_another_shows_as_an_erased_record(self):
        place = self.store.create(PLACES, {"name": SECRETS[0]})
        doc = self.store.create(DOCS, {"name": "House insurance", "kind": "insurance", "copies": [place]})
        self.store.delete(PLACES, place)
        client = self.client()
        self.assertIn('1 link from another record, which will say "Erased record"',
                      plain(client.get(f"/t/{PLACES}/{place}/erase", base_url=BASE)))
        erase.erase(self.store, PLACES, place, "ERASE")
        column = self.registry[DOCS].table.columns["copies"]
        self.assertEqual(display.Formatter(self.store).text(self.registry[DOCS], column, [place]), "Erased record")
        page = plain(client.get(f"/t/{DOCS}/{doc}", base_url=BASE))
        self.assertIn("Erased record", page)
        self.assertGone(SECRETS[0])

    def test_what_was_deleted_with_it_is_named_keeps_its_details_and_cannot_come_back_alone(self):
        pet = self.pet(delete=False)
        care = self.store.create(TREATMENTS, {"pet": pet, "name": "Worm tablets", "kind": "worming"})
        self.store.delete(PETS, pet)
        self.assertEqual([(i.name, n) for i, n in erase.plan(self.store, PETS, pet).with_it], [(TREATMENTS, care)])
        self.assertIn("Worm tablets", plain(self.client().get(f"/t/{PETS}/{pet}/erase", base_url=BASE)))
        erase.erase(self.store, PETS, pet, "ERASE")
        self.assertIn("Worm tablets", self.dump())
        with self.assertRaises(ValidationError) as caught:
            self.store.restore(TREATMENTS, care)
        self.assertIn("was erased for good", str(caught.exception.problems))

    def test_an_erased_part_stays_erased_when_what_it_was_deleted_with_comes_back(self):
        pet = self.pet(delete=False)
        care = self.store.create(TREATMENTS, {"pet": pet, "name": "Worm tablets", "kind": "worming"})
        self.store.delete(PETS, pet)
        erase.erase(self.store, TREATMENTS, care, "ERASE")
        self.store.restore(PETS, pet)
        self.assertEqual(self.store.get(PETS, pet)["name"], SECRETS[0])
        with self.assertRaises(RecordNotFound):
            self.store.get(TREATMENTS, care)

    def test_nothing_comes_back_attached_to_an_erased_record_three_levels_down(self):
        pet = self.pet(delete=False)
        care, other = (self.store.create(TREATMENTS, {"pet": pet, "name": n, "kind": "worming"})
                       for n in ("Worm tablets", "Drops"))
        given, kept = (self.store.create(GIVEN, {"treatment": t, "given_on": "2026-01-05"}) for t in (care, other))
        self.store.delete(PETS, pet)
        erase.erase(self.store, TREATMENTS, care, "ERASE")
        self.store.restore(PETS, pet)
        self.assertEqual(self.store.get(GIVEN, kept)["treatment"], other)
        self.assertEqual((self.store.count(TREATMENTS), self.store.count(GIVEN)), (1, 1))
        with self.assertRaises(RecordNotFound):
            self.store.get(GIVEN, given)
        with self.assertRaises(ValidationError):
            self.store.restore(GIVEN, given)
        self.assertEqual([r["action"] for r in self.history_rows(GIVEN, given)], ["create", "delete"])

    def test_the_answers_a_button_kept_for_the_record_it_made_go_too(self):
        pet = self.store.create(PETS, {"name": "Biscuit", "species": "dog"})
        care = self.store.create(TREATMENTS, {"pet": pet, "name": "Drops", "kind": "flea"})
        done = actions.complete(self.store, TREATMENTS, care, "given", {"given_on": "2026-01-05", "notes": SECRETS[2]},
                                actions.revision(self.store, self.registry[TREATMENTS], care), OP, next_choice="none")
        self.store.delete(GIVEN, done["added"])
        erase.erase(self.store, GIVEN, done["added"], "ERASE")
        self.assertGone(SECRETS[2])
        page = plain(self.client().get(f"/t/{TREATMENTS}/{care}", base_url=BASE))
        self.assertIn("added Erased record", page)

    def test_the_suggestion_it_came_from_and_one_still_waiting_lose_their_values(self):
        proposals.stage_import(self.conn, "pets.csv", [(2, PETS, {"name": SECRETS[0], "species": "cat",
                                                               "breed": SECRETS[1]})])
        number = self.conn.execute("SELECT id FROM core__proposals").fetchone()[0]
        _, pet = proposals.accept(self.conn, self.registry, number)
        self.conn.execute("INSERT INTO core__proposals (batch_id, position, table_name, values_json, status, record_id, "
                          "created_at, entry_kind, target_revision, before_json) SELECT batch_id, 9, table_name, ?, "
                          "'pending', ?, created_at, 'change', 1, ? FROM core__proposals WHERE id = ?",
                          (json.dumps({"notes": SECRETS[2]}), pet, json.dumps({"notes": None}), number))
        self.store.delete(PETS, pet)
        erase.erase(self.store, PETS, pet, "ERASE")
        self.assertGone(*SECRETS)
        self.assertEqual([r[0] for r in self.conn.execute("SELECT status FROM core__proposals ORDER BY id")],
                         ["accepted", "rejected"])
        self.assertEqual(self.client().get("/review", base_url=BASE).status_code, 200)

    def test_a_stock_items_name_on_the_shopping_list_goes_too(self):
        item = self.store.create(ITEMS, {"name": SECRETS[0], "category": "pantry", "unit": "tins"})
        shopping._insert(self.conn, item, SECRETS[0], None, None)
        self.store.delete(ITEMS, item)
        erase.erase(self.store, ITEMS, item, "ERASE")
        self.assertGone(SECRETS[0])
        self.assertEqual(self.client().get("/shopping", base_url=BASE).status_code, 200)

    def test_a_tidied_detail_kept_for_undo_goes_and_its_undo_is_refused(self):
        card = "4111 1111 1111 1111"
        pet = self.store.create(PETS, {"name": "Biscuit", "species": "dog"})
        self.conn.execute(f"UPDATE {PETS} SET notes = ? WHERE id = ?", (f"{SECRETS[2]} {card}", pet))
        line = tidy.apply(self.store, tidy.find(self.store)[0], tidy.LAST4)
        self.store.delete(PETS, pet)
        erase.erase(self.store, PETS, pet, "ERASE")
        self.assertGone(SECRETS[2], card)
        with self.assertRaises(tidy.TidyRefused):
            tidy.undo(self.store, line)
        self.assertEqual(self.client().get("/tidy", base_url=BASE).status_code, 200)
        tidy.forget(self.store)

    def test_nothing_of_it_is_in_an_export_made_afterwards(self):
        pet = self.pet()
        erase.erase(self.store, PETS, pet, "ERASE")
        data = export.build(self.conn, self.registry, __version__, include_deleted=True, include_health=True)
        with zipfile.ZipFile(io.BytesIO(data)) as bundle:
            text = "\n".join(bundle.read(n).decode("utf-8-sig") for n in bundle.namelist())
        self.assertIn("Erased record", text)
        for word in SECRETS:
            self.assertNotIn(word, text)

    def test_a_private_record_is_erased_from_its_page_without_showing_it(self):
        person = self.store.create(PEOPLE, {"name": "Rosa Garcia"})
        info = self.store.create(INFO, {"person": person, "kind": "allergy", "detail": SECRETS[2]})
        self.store.delete(INFO, info)
        page = self.client().get(f"/t/{INFO}/{info}/erase", base_url=BASE).get_data(as_text=True)
        self.assertNotIn(SECRETS[2], page)
        erase.erase(self.store, INFO, info, "ERASE")
        self.assertGone(SECRETS[2])

    def test_a_person_named_in_who_uses_dashboard_plus_is_told_that_list_is_kept_apart(self):
        person = self.store.create(PEOPLE, {"name": "Rosa Garcia"})
        self.store.delete(PEOPLE, person)
        self.assertFalse(erase.plan(self.store, PEOPLE, person).on_the_list)
        users.ensure_owner(self.conn)
        self.conn.execute("UPDATE core__users SET people_global_id = (SELECT global_id FROM people__people "
                          "WHERE id = ?)", (person,))
        self.assertTrue(erase.plan(self.store, PEOPLE, person).on_the_list)
        self.assertIn("Who uses Dashboard Plus", plain(self.client().get(f"/t/{PEOPLE}/{person}/erase", base_url=BASE)))

    def test_a_record_with_no_history_lines_of_its_own_can_be_erased(self):
        pet = self.pet()
        self.conn.execute("DELETE FROM core__audit WHERE table_name = ? AND record_id = ?", (PETS, pet))
        self.assertEqual(erase.plan(self.store, PETS, pet).entries, 0)
        erase.erase(self.store, PETS, pet, "ERASE")
        self.assertGone(*SECRETS)
        self.assertEqual([r["action"] for r in self.history_rows(PETS, pet)], [erase.ACTION])

    def test_a_failure_part_way_changes_nothing(self):
        pet = self.pet()
        before = self.dump()
        with mock.patch.object(erase, "_scrub_change_log", side_effect=RuntimeError("stopped")):
            with self.assertRaises(RuntimeError):
                erase.erase(self.store, PETS, pet, "ERASE")
        self.assertEqual(self.dump(), before)

    def test_if_the_data_file_cannot_be_tidied_the_erase_stands_and_the_page_says_so(self):
        pet, client = self.pet(), self.client()
        with mock.patch.object(erase, "_compact", return_value=False):
            done = client.post(f"/t/{PETS}/{pet}/erase", data={"_csrf": client.csrf, "typed": "ERASE"}, base_url=BASE)
        self.assertIn("may still hold traces", plain(client.get(done.headers["Location"], base_url=BASE)))
        self.assertNotIn(SECRETS[1], self.dump())
        busy = mock.Mock(execute=mock.Mock(side_effect=sqlite3.OperationalError("database is locked")))
        self.assertFalse(erase._compact(busy))


class OwnStockOutTests(food.StockTestCase):
    def test_the_stock_out_of_an_erased_feeding_cannot_come_back_on_its_own(self):
        self.choose()
        entry, _ = self.take()
        move = self.records.get(food.FEED, entry)["stock_out"]
        self.records.delete(food.FEED, entry)
        erase.set_allowed(self.conn, "on")
        erase.erase(self.records, food.FEED, entry, "ERASE")
        with self.assertRaises(ValidationError) as caught:
            self.records.restore(food.MOVES, move)
        self.assertIn("deleted with was erased for good", str(caught.exception.problems))
        self.assertEqual(self.left(), 2)
