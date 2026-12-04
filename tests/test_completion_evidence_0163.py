"""Decision 0163: completion evidence and reminders agree in Home care, Routines, Medical and Pets, with Undo and backdated entries."""
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import actions, db, evidence, modules, records, settings, startup, watch
from dashboard.web.app import create_app

PORT = 5163
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 11, 19)
JOBS, WORK = "home_care__jobs", "home_care__work_done"
ROUTINES, TIMES = "routines__routines", "routines__times"
KITS, CHECKS = "medical__kits", "medical__kit_checks"
TREATMENTS, GIVEN = "pets__treatments", "pets__given"


class CompletionEvidenceTests(TempDirTestCase):
    MODULES = ("people", "stock", "home_layout", "home_care", "routines", "medical", "pets")

    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)

    def complete(self, table, record_id, key, answers, **choice):
        info = self.registry[table]
        return actions.complete(self.store, table, record_id, key, answers,
                                actions.revision(self.store, info, record_id), actions.new_operation(),
                                today=TODAY, **choice)

    def notes(self, table, record_id):
        info = self.registry[table]
        return evidence.check(self.store, info, self.store.get(table, record_id))

    def client(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        return client

    # ----- Home care: a typed Last done is kept, and says when no Work done backs it -----------------------
    def test_a_typed_last_done_reads_not_confirmed_until_an_entry_backs_it(self):
        job = self.store.create(JOBS, {"name": "Invented boiler check", "kind": "other", "last_done": "2026-11-10"})
        self.assertEqual(self.notes(JOBS, job)["last_done"],
                         ("not confirmed", "Not confirmed: no Work done entry on this day."))
        # a backdated Work done entry for that very day backs it, and changes no job dates
        entry = self.store.create(WORK, {"job": job, "done_on": "2026-11-10"})
        self.assertEqual(self.notes(JOBS, job), {})
        self.assertEqual(self.store.get(JOBS, job)["last_done"], "2026-11-10")
        # deleting that entry brings the words back; nothing about the job changed
        self.store.delete(WORK, entry)
        self.assertIn("last_done", self.notes(JOBS, job))

    def test_mark_done_confirms_and_undo_puts_back_the_unconfirmed_date(self):
        job = self.store.create(JOBS, {"name": "Invented boiler check", "kind": "other", "last_done": "2026-11-10",
                                       "next_due": "2026-11-12"})
        result = self.complete(JOBS, job, "done", {"done_on": "2026-11-19"}, next_choice="none")
        self.assertEqual(self.notes(JOBS, job), {})
        actions.undo(self.store, JOBS, job, result["operation"])
        self.assertEqual(self.store.get(JOBS, job)["last_done"], "2026-11-10")
        self.assertIn("last_done", self.notes(JOBS, job))

    def test_a_later_entry_than_last_done_is_named(self):
        job = self.store.create(JOBS, {"name": "Invented boiler check", "kind": "other"})
        self.complete(JOBS, job, "done", {"done_on": "2026-11-01"}, next_choice="none")
        self.store.create(WORK, {"job": job, "done_on": "2026-11-15"})  # added by hand: no job dates change
        short, words = self.notes(JOBS, job)["last_done"]
        self.assertEqual(short, "a later entry is recorded")
        self.assertIn("Work done has a later entry, on 15/11/26.", words)
        self.assertNotIn("Not confirmed", words)

    def test_the_record_page_and_the_list_say_it_in_calm_words(self):
        job = self.store.create(JOBS, {"name": "Invented boiler check", "kind": "other", "last_done": "2026-11-10"})
        client = self.client()
        page = client.get(f"/t/{JOBS}/{job}", base_url=BASE).get_data(as_text=True)
        self.assertIn("Not confirmed: no Work done entry on this day.", page)
        grid = client.get(f"/t/{JOBS}", base_url=BASE).get_data(as_text=True)
        self.assertIn("(not confirmed)", grid)
        self.store.create(WORK, {"job": job, "done_on": "2026-11-10"})
        self.assertNotIn("not confirmed", client.get(f"/t/{JOBS}", base_url=BASE).get_data(as_text=True))
        form = client.get(f"/t/{JOBS}/{job}?mode=edit", base_url=BASE).get_data(as_text=True)
        self.assertIn("with no Work done entry on that day, it shows as not confirmed", form)

    # ----- Routines: only a Done entry backs Last done, never a skip ------------------------------------
    def test_a_routine_skip_does_not_confirm_last_done(self):
        routine = self.store.create(ROUTINES, {"name": "Water Example seedlings", "last_done": "2026-11-18",
                                               "next_due": "2026-11-18"})
        self.assertIn("last_done", self.notes(ROUTINES, routine))
        self.store.create(TIMES, {"routine": routine, "outcome": "skipped", "done_on": "2026-11-18"})
        self.assertIn("last_done", self.notes(ROUTINES, routine))
        self.store.create(TIMES, {"routine": routine, "outcome": "done", "done_on": "2026-11-18"})
        self.assertEqual(self.notes(ROUTINES, routine), {})

    # ----- Medical: Record a check moves the kit's reminder in one save, and Undo moves it back ---------
    def test_record_a_check_updates_the_kit_reminder_and_undo_restores_it(self):
        kit = self.store.create(KITS, {"name": "Hall kit", "kept": "home", "next_check": "2026-11-20"})
        due = lambda: [i.name for i in watch.expiring(self.conn, self.registry, TODAY) if i.table == KITS]  # noqa: E731
        self.assertEqual(due(), ["Hall kit"])
        result = self.complete(KITS, kit, "check", {"checked_on": "2026-11-19"}, next_choice="date",
                               next_date="2027-05-19")
        saved = self.store.get(KITS, kit)
        self.assertEqual((saved["last_checked"], saved["next_check"]), ("2026-11-19", "2027-05-19"))
        self.assertEqual(self.store.get(CHECKS, result["added"])["next_check"], "2027-05-19")
        self.assertEqual(due(), [])
        self.assertEqual(self.notes(KITS, kit), {})
        actions.undo(self.store, KITS, kit, result["operation"])
        saved = self.store.get(KITS, kit)
        self.assertEqual((saved["last_checked"], saved["next_check"]), (None, "2026-11-20"))
        self.assertEqual(due(), ["Hall kit"])

    def test_an_older_kit_check_added_by_hand_changes_no_kit_dates(self):
        kit = self.store.create(KITS, {"name": "Hall kit", "kept": "home", "last_checked": "2026-10-01",
                                       "next_check": "2027-04-01"})
        self.store.create(CHECKS, {"kit": kit, "checked_on": "2026-09-01"})
        saved = self.store.get(KITS, kit)
        self.assertEqual((saved["last_checked"], saved["next_check"]), ("2026-10-01", "2027-04-01"))
        self.assertIn("Not confirmed: no Kit checks entry", self.notes(KITS, kit)["last_checked"][1])

    # ----- Pets: Record it given asks for the next date; the household's own interval is only offered ----
    def pet_treatment(self, **values):
        pet = self.store.create("pets__pets", {"name": "Example Rex", "species": "dog"})
        return self.store.create(TREATMENTS, {"pet": pet, "name": "Monthly flea chew", "kind": "flea", **values})

    def test_record_it_given_offers_every_days_and_clears_the_old_warning(self):
        treatment = self.pet_treatment(every_days=30, next_due="2026-11-18")
        due = lambda: [i.name for i in watch.expiring(self.conn, self.registry, TODAY) if i.table == TREATMENTS]  # noqa: E731
        self.assertEqual(len(due()), 1)
        action = actions.declared(self.registry[TREATMENTS], "given")
        self.assertEqual(actions.offer(action, self.store.get(TREATMENTS, treatment), "2026-11-19"), "2026-12-19")
        result = self.complete(TREATMENTS, treatment, "given", {"given_on": "2026-11-19"}, next_choice="repeat")
        self.assertEqual(self.store.get(TREATMENTS, treatment)["next_due"], "2026-12-19")
        self.assertEqual(self.store.get(GIVEN, result["added"])["given_on"], "2026-11-19")
        self.assertEqual(due(), [])
        actions.undo(self.store, TREATMENTS, treatment, result["operation"])
        self.assertEqual(self.store.get(TREATMENTS, treatment)["next_due"], "2026-11-18")
        self.assertEqual(self.store.count(GIVEN), 0)

    def test_an_irregular_treatment_can_be_left_with_no_next_date(self):
        treatment = self.pet_treatment(next_due="2026-11-18")
        with self.assertRaises(records.ValidationError):  # no interval: the repeat is not offered
            self.complete(TREATMENTS, treatment, "given", {"given_on": "2026-11-19"}, next_choice="repeat")
        self.complete(TREATMENTS, treatment, "given", {"given_on": "2026-11-19"}, next_choice="none")
        self.assertIsNone(self.store.get(TREATMENTS, treatment)["next_due"])

    def test_a_backdated_given_entry_added_by_hand_changes_no_dates(self):
        treatment = self.pet_treatment(every_days=30, next_due="2026-12-01")
        self.store.create(GIVEN, {"treatment": treatment, "given_on": "2026-10-01"})
        self.assertEqual(self.store.get(TREATMENTS, treatment)["next_due"], "2026-12-01")

    def test_the_treatment_page_offers_record_it_given(self):
        treatment = self.pet_treatment(every_days=30, next_due="2026-11-18")
        client = self.client()
        page = client.get(f"/t/{TREATMENTS}/{treatment}", base_url=BASE).get_data(as_text=True)
        self.assertIn(f'href="/t/{TREATMENTS}/{treatment}/do/given"', page)
        form = client.get(f"/t/{TREATMENTS}/{treatment}/do/given", base_url=BASE).get_data(as_text=True)
        self.assertIn("When is it due again?", form)
        self.assertIn('data-repeat-unit="days"', form)


class DeclarationTests(TempDirTestCase):
    """The two small additions to an action's next date are checked when a module loads."""

    def problems(self, next_date: str) -> list[str]:
        tables = f'''
[tables.things]
title = "Things"
columns.name = {{ type = "text", required = true }}
columns.every_days = {{ type = "integer" }}
columns.unit = {{ type = "choice", choices = ["days", "weeks"] }}
columns.next_due = {{ type = "date" }}

[[tables.things.actions]]
key = "done"
label = "Mark done"
done = "Done on {{done_on}}."
adds = {{ table = "log", link = "thing", ask = ["done_on"] }}
latest = {{ date = "done_on" }}
next_date = {next_date}

[tables.log]
title = "Log"
columns.thing = {{ type = "link", to = "things", required = true }}
columns.done_on = {{ type = "date", required = true }}
columns.planned = {{ type = "date" }}
'''
        folder = self.make_module(tables=tables, labels="")
        try:
            modules.load_module(folder)
        except modules.ModuleError as error:
            return error.problems
        return []

    def test_every_is_a_fixed_unit_used_instead_of_a_unit_column(self):
        good = '{ into = "next_due", question = "When again?", repeat = { count = "every_days", every = "days" } }'
        self.assertEqual(self.problems(good), [])
        both = ('{ into = "next_due", question = "When again?", repeat = { count = "every_days", every = "days", '
                'unit = "unit" } }')
        self.assertTrue(any("'every'" in p for p in self.problems(both)))
        wrong = '{ into = "next_due", question = "When again?", repeat = { count = "every_days", every = "fortnights" } }'
        self.assertTrue(any("'every'" in p for p in self.problems(wrong)))

    def test_also_into_names_a_date_column_of_the_added_record(self):
        good = '{ into = "next_due", question = "When again?", also_into = "planned" }'
        self.assertEqual(self.problems(good), [])
        asked = '{ into = "next_due", question = "When again?", also_into = "done_on" }'
        self.assertTrue(any("also_into" in p for p in self.problems(asked)))
