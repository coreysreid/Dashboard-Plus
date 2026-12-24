"""Tests for decision 0385: a pet's plan kept apart from the doses given, a past start with a plain warning, Pets off until chosen, one Go back by visit dismissed at a time, the correlation number beside its words, and region numbers on the emergency sheet."""
import re
import shutil
from datetime import date, timedelta
from unittest import mock

from support import ROOT, TempDirTestCase, freeze_today, pets_before_0385
from dashboard.core import analysis, confirm, db, modules, pack_layers, records, settings, startup
from dashboard.web import chart_analysis, chart_scatter
from dashboard.web.app import create_app
from test_pet_treatment_plan_0347 import LOG, MARKS, PLANS, SECRET, PetPlanCase
from test_sheets_country_packs_layers_0363 import STATE, make_folder

PORT = 5385
BASE = f"http://127.0.0.1:{PORT}"
TREATMENTS, GIVEN = "pets__treatments", "pets__given"
REAL_LOAD = modules.load_module  # read before a test's own setUp chooses the pet modules (support.pets_chosen)


class Case(TempDirTestCase):
    MODULES = ("people", "pets")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.open()

    def open(self):
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.store = records.Records(self.conn, records.build_registry(self.report.loaded))

    def web(self, done=True):
        settings.put(self.conn, "setup.done", done)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        return self.client

    def post(self, path, **data):
        return self.client.post(path, base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], **data})

    def text(self, path):
        reply = self.client.get(path, base_url=BASE)
        self.assertEqual(reply.status_code, 200, path)
        return reply.get_data(as_text=True)


def ago(days):
    return (date.today() - timedelta(days=days)).isoformat()


class PlanAndDoseTests(Case):
    def setUp(self):
        super().setUp()
        self.rex = self.store.create("pets__pets", {"name": "Rex", "species": "dog"})
        self.plan = self.store.create(TREATMENTS, {"pet": self.rex, "name": "Invented tablets", "kind": "medicine",
                                                   "dose": "1 tablet", "every_days": 30, "plan_from": ago(60)})

    def given(self, **values):
        return self.store.create(GIVEN, {"treatment": self.plan, "given_on": ago(10), **values})

    def test_changing_the_plan_changes_no_dose_and_giving_a_dose_changes_no_plan(self):
        dose = self.given()
        before = self.store.get(GIVEN, dose)
        self.assertEqual((before["what"], before["dose"]), ("Invented tablets", "1 tablet"))
        plan = self.store.get(TREATMENTS, self.plan)
        self.assertEqual((plan["name"], plan["dose"], plan["every_days"], plan["plan_from"]),
                         ("Invented tablets", "1 tablet", 30, ago(60)))
        self.store.update(TREATMENTS, self.plan, {"name": "Stronger tablets", "dose": "2 tablets", "plan_from": ago(20)})
        self.assertEqual(self.store.get(GIVEN, dose), before)  # not one field of it, its time of change included
        self.assertEqual(len(self.store.history(GIVEN, dose)), 1)
        self.assertEqual(self.store.get(GIVEN, self.given(given_on=ago(0)))["dose"], "2 tablets")
        self.assertIn("1 tablet", str(self.store.history(TREATMENTS, self.plan)))  # the earlier plan is in History

    def test_what_a_person_typed_wins_and_a_dose_before_the_plan_copies_no_amount(self):
        self.assertEqual(self.store.get(GIVEN, self.given(dose="half a tablet"))["dose"], "half a tablet")
        early = self.store.get(GIVEN, self.given(given_on=ago(90)))
        self.assertEqual((early["what"], early["dose"]), ("Invented tablets", None))

    def test_a_plan_starts_today_unless_said_and_one_with_no_first_day_copies_no_older_amount(self):
        plan = self.store.create(TREATMENTS, {"pet": self.rex, "name": "Invented chew", "kind": "flea", "dose": "1 chew"})
        self.assertEqual(self.store.get(TREATMENTS, plan)["plan_from"], ago(0))
        self.conn.execute(f"UPDATE {TREATMENTS} SET plan_from = NULL WHERE id = ?", (plan,))  # as from an older data file
        self.assertIsNone(self.store.get(GIVEN, self.given(treatment=plan, given_on="2020-01-05"))["dose"])
        self.assertEqual(self.store.get(GIVEN, self.given(treatment=plan, given_on=ago(-1)))["dose"], "1 chew")

    def test_a_dose_put_on_the_wrong_plan_and_moved_takes_the_right_ones_words(self):
        other = self.store.create(TREATMENTS, {"pet": self.rex, "name": "Invented drops", "kind": "medicine", "dose": "3 drops",
                                                 "plan_from": ago(60)})
        dose = self.given()
        self.store.update(GIVEN, dose, {"treatment": other, "given_on": ago(10), "dose": "1 tablet"})
        moved = self.store.get(GIVEN, dose)
        self.assertEqual((moved["what"], moved["dose"]), ("Invented drops", "3 drops"))
        self.store.update(GIVEN, dose, {"dose": "4 drops"})  # a person may still correct the dose itself
        self.assertEqual(self.store.get(GIVEN, dose)["dose"], "4 drops")

    def test_the_timeline_keeps_the_name_the_dose_had(self):
        self.given()
        self.store.update(TREATMENTS, self.plan, {"name": "Renamed plan"})
        self.web()
        self.assertIn("Invented tablets", self.text(f"/timeline/pets__pets/{self.rex}"))

    def form(self, **changed):
        return {"pet": self.rex, "name": "Invented tablets", "kind": "medicine", "dose": "1 tablet", "every_days": "30",
                "plan_from": self.shown(60), "next_due": "", "notes": "", **changed}

    def shown(self, days):
        from dashboard.core import dates
        return dates.show(ago(days), dates.household_style(self.conn))

    def test_a_past_start_asks_first_saves_nothing_until_answered_then_saves(self):
        self.web()
        path = f"/t/{TREATMENTS}/{self.plan}"
        page = self.post(path, **self.form(dose="2 tablets", plan_from=self.shown(5))).get_data(as_text=True)
        self.assertIn("Doses already given stay exactly as they were recorded", page)
        self.assertIn("Save the plan", page)
        self.assertEqual(self.store.get(TREATMENTS, self.plan)["dose"], "1 tablet")
        token = re.search(r'name="_confirm" value="([^"]+)"', page).group(1)
        self.assertEqual(self.post(path, **self.form(dose="2 tablets", plan_from=self.shown(5)), _confirm=token).status_code, 302)
        saved = self.store.get(TREATMENTS, self.plan)
        self.assertEqual((saved["dose"], saved["plan_from"]), ("2 tablets", ago(5)))

    def test_only_a_change_to_a_plan_that_started_earlier_is_asked_about(self):
        info = self.store.registry[TREATMENTS]
        saved = self.store.get(TREATMENTS, self.plan)
        ask = lambda **new: [w.key for w in confirm.warnings(self.conn, info, {**saved, **new}, self.plan)]  # noqa: E731
        self.assertEqual(ask(), [])
        self.assertEqual(ask(notes="with food"), [])
        self.assertEqual(ask(dose="2 tablets"), ["past_start"])  # the plan's old first day would cover the change
        self.assertEqual(ask(dose="2 tablets", plan_from=ago(0)), [])
        self.assertEqual(ask(dose="2 tablets", plan_from=None), [])
        self.assertEqual(confirm.warnings(self.conn, info, saved, None), [])  # a new plan

    def test_record_it_given_asks_for_the_dose_and_leaves_the_plan_alone(self):
        self.web()
        page = self.text(f"/t/{TREATMENTS}/{self.plan}/do/given")
        self.assertIn('name="dose"', page)
        self.assertIn("Leave blank to copy the plan", page)


class UpgradeTests(TempDirTestCase):
    def test_an_older_data_file_keeps_every_dose_and_guesses_no_amount(self):
        for name in ("people", "pets"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        pets_before_0385(self.tmp / "modules" / "pets")
        report = startup.prepare(self.tmp / "data", self.tmp / "modules")
        self.assertEqual(report.module_problems, {})
        conn = db.connect(self.tmp / "data" / "dashboard.db")
        store = records.Records(conn, records.build_registry(report.loaded))
        rex = store.create("pets__pets", {"name": "Rex", "species": "dog"})
        plan = store.create(TREATMENTS, {"pet": rex, "name": "Invented tablets", "kind": "medicine", "dose": "1 tablet"})
        dose = store.create(GIVEN, {"treatment": plan, "given_on": "2026-10-01", "notes": "with food"})
        history = store.history(GIVEN, dose)
        conn.close()
        shutil.rmtree(self.tmp / "modules" / "pets")
        shutil.copytree(ROOT / "modules" / "pets", self.tmp / "modules" / "pets")
        report = startup.prepare(self.tmp / "data", self.tmp / "modules")
        self.assertEqual(report.module_problems, {})
        conn = db.connect(self.tmp / "data" / "dashboard.db")
        self.addCleanup(conn.close)
        store = records.Records(conn, records.build_registry(report.loaded))
        after = store.get(GIVEN, dose)
        self.assertEqual((after["what"], after["dose"], after["given_on"], after["notes"]),
                         ("Invented tablets", None, "2026-10-01", "with food"))
        self.assertEqual(store.get(TREATMENTS, plan)["dose"], "1 tablet")
        self.assertIsNone(store.get(TREATMENTS, plan)["plan_from"])
        self.assertEqual(store.history(GIVEN, dose), history)
        self.assertIn("pets", settings.enabled_modules(conn))  # a household that had Pets on keeps it on


class PetPlanPastTests(PetPlanCase):
    def change(self, status=200, **data):
        fields = {"from": "20/11/26", "times": "7:00 am", "days": "", "amount": "", "unit": "", "window": ""}
        reply = self.web.post(f"/plan/{PLANS}/{self.plan_id}/change", base_url=BASE.replace("5385", "5147"),
                              data={"_csrf": self.web.csrf, **fields, **data})
        self.assertEqual(reply.status_code, status)
        return reply.get_data(as_text=True)

    def rows(self):
        return [tuple(r) for r in self.conn.execute(f"SELECT times, starts, ends FROM {PLANS} WHERE deleted_at IS NULL ORDER BY id")]

    def test_a_past_start_warns_then_changes_the_plan_and_no_dose_or_mark(self):
        self.records.update(PLANS, self.plan_id, {"starts": "2026-11-10"})
        dose = self.entry("2026-11-19T08:10:00")
        mark = self.records.create(MARKS, {"plan": self.plan_id, "planned_for": "2026-11-18T08:00", "mark": "missed"})
        before = self.records.get(LOG, dose), self.records.get(MARKS, mark), self.rows()
        page = self.change(**{"from": "18/11/26"})
        self.assertIn("Treatments already recorded are not changed", page)
        self.assertNotIn(SECRET, page)
        self.assertEqual(self.rows(), before[2])  # nothing saved by the first press
        day = re.search(r'name="confirm_past" value="([^"]+)"', page).group(1)
        self.assertIn("Changed.", self.change(**{"from": "18/11/26", "confirm_past": day}))
        self.assertEqual(self.rows(), [("8:00 am, 8:00 pm", "2026-11-10", "2026-11-17"), ("7:00 am", "2026-11-18", "2026-11-21")])
        self.assertEqual((self.records.get(LOG, dose), self.records.get(MARKS, mark)), before[:2])

    def test_a_yes_for_one_day_is_not_a_yes_for_another(self):
        self.records.update(PLANS, self.plan_id, {"starts": "2026-11-10"})
        self.assertIn("data-plan-past", self.change(**{"from": "17/11/26", "confirm_past": "2026-11-18"}))
        self.assertEqual(len(self.rows()), 1)

    def test_today_or_later_is_not_asked_about(self):
        self.assertNotIn("data-plan-past", self.change())
        self.assertEqual(len(self.rows()), 2)


class OffUntilChosenTests(Case):
    MODULES = ("people", "pets", "pet_feeding", "pet_treatment_plan")

    def setUp(self):
        self.real = mock.patch.object(modules, "load_module", REAL_LOAD)
        super().setUp()

    def open(self):
        self.real.start()  # the real start, not the one support.pets_chosen gives other tests
        self.addCleanup(self.real.stop)
        super().open()

    def answers(self, **more):
        return self.post("/setup", name_1="Maria", modules=["people"], **more)

    def test_the_pet_modules_start_off_and_setup_asks(self):
        self.assertEqual(settings.enabled_modules(self.conn), {"people"})
        self.web(done=False)
        page = self.text("/setup")
        self.assertIn("The Pets list is off until you choose it", page)
        self.assertIn('name="pet_1"', page)
        self.assertNotRegex(page, r'value="pets" checked')

    def test_naming_no_pet_leaves_pets_off(self):
        self.web(done=False)
        self.assertLess(self.answers().status_code, 400)
        self.assertEqual(settings.enabled_modules(self.conn), {"people"})
        self.assertEqual(self.client.get("/t/pets__pets", base_url=BASE).status_code, 404)

    def test_naming_a_pet_switches_pets_on_and_saves_it(self):
        self.web(done=False)
        self.answers(pet_1="Rex", pet_kind_1="dog")
        self.assertEqual(settings.enabled_modules(self.conn), {"people", "pets"})
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT name, species FROM pets__pets")], [("Rex", "dog")])
        self.assertIn("Rex", self.text("/t/pets__pets"))


class CorrelationTests(TempDirTestCase):
    def test_the_number_has_two_places_and_never_a_minus_zero(self):
        self.assertEqual([analysis.number_words(r) for r in (0.618, -0.45, -0.001, 1.0)], ["0.62", "-0.45", "0.00", "1.00"])

    def lag(self, rho, clear):
        lag = analysis.Lag(0, [None] * 24)
        lag.rho = lag.r = rho
        lag.p = lag.adjusted = 0.001 if clear else 0.9
        return lag

    def test_compare_two_measures_says_the_words_and_the_number_and_no_cause(self):
        found = chart_analysis.headline("“A”", "“B”", self.lag(0.62, True), 24)
        self.assertIn("a strong association (correlation 0.62) over 24 days", found)
        none = chart_analysis.headline("“A”", "“B”", self.lag(0.12, False), 24)
        self.assertIn("No clear association", none)
        self.assertIn("(correlation 0.12)", none)
        for words in (found, none):
            self.assertNotRegex(words, r"(?i)because|caused?|due to|leads to")
        self.assertNotIn("correlation", chart_analysis.headline("“A”", "“B”", None, 4))

    def test_the_scatter_plot_keeps_its_words_beside_the_number(self):
        words, _ = chart_scatter.closeness([float(n) for n in range(12)], [float(n) for n in range(12)])
        self.assertEqual(words, "Across 12 days they move closely (correlation 1.00).")


class SheetTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.today = freeze_today(self, date(2026, 12, 24))
        shutil.copytree(ROOT / "modules" / "people", self.tmp / "modules" / "people")
        self.report = startup.prepare(self.tmp / "data", self.tmp / "modules")
        self.conn = db.connect(self.tmp / "data" / "dashboard.db")
        self.addCleanup(self.conn.close)
        for key, value in (("setup.done", True), ("household.country", "Exampleland")):
            settings.put(self.conn, key, value)
        self.folder = make_folder(self.tmp)

    def block(self, today=date(2026, 12, 24)):
        app = create_app("t", lambda: None, self.report, data_dir=self.tmp / "data", session_key="k")
        app.config.update(PORT=PORT, TODAY=lambda: today, PACK_FOLDER=self.folder)
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        page = client.get("/sheet/people/emergency", base_url=BASE).get_data(as_text=True)
        return re.search(r'<div class="sheet-pack" data-sheet-pack>(.*?)</div>', page, re.S).group(1)

    def test_with_no_region_only_the_national_number_prints(self):
        block = self.block()
        self.assertIn("<strong>100</strong>", block)
        self.assertNotIn("data-sheet-layer", block)
        self.assertNotIn("Northvale", block)

    def test_a_chosen_region_prints_after_the_national_number_with_source_and_check_date(self):
        settings.put(self.conn, pack_layers.REGION_KEY, "Northvale")
        block = self.block()
        self.assertLess(block.index("<strong>100</strong>"), block.index("<strong>133</strong> (Northvale state helpline)"))
        self.assertIn("example.com</a>, checked 20/11/26", block)
        self.assertIn("Check this again by 16/02/27.", block)
        self.assertNotIn("Southmere", block)
        self.assertNotIn("Draft", block)
        self.assertIn("Due for a re-check.", self.block(date(2027, 2, 17)))

    def test_a_draft_layer_says_so_and_an_ordinary_phone_number_is_kept_as_written(self):
        text = STATE.format(area="Eastby", number="555 0100", slug="eastby").replace('layer = "state"', 'layer = "state"\nstatus = "Draft: check before relying on it"')
        (self.folder / "states" / "eastby.toml").write_text(text, encoding="utf-8")
        settings.put(self.conn, pack_layers.REGION_KEY, "Eastby")
        self.assertEqual(pack_layers.load_all(self.folder)[1], ())
        block = self.block()
        self.assertIn("<strong>555 0100</strong>", block)
        self.assertIn("Draft: check before relying on it.", block)

    def test_a_layer_with_another_status_is_left_out_whole(self):
        path = self.folder / "states" / "northvale.toml"
        path.write_text(path.read_text(encoding="utf-8").replace('layer = "state"', 'layer = "state"\nstatus = "fine"'), encoding="utf-8")
        self.assertEqual(len(pack_layers.load_all(self.folder)[1]), 1)

    def test_the_source_check_reads_layer_files(self):
        import check_sources
        root = self.tmp / "root"
        shutil.copytree(self.folder, root / "src" / "dashboard" / "packs")
        self.assertIn("northvale.toml", [p.name for p in check_sources.source_files(root)])
