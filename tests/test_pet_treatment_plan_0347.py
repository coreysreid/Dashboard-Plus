"""Tests for decision 0347: a pet's treatment plan works like the Medicine plan for people, with Not needed this time, Mark as missed and a dose window, private until Show, on the pet's page and the day list."""
import shutil
from datetime import date, datetime

from dashboard.core import daily, db, plans, records, settings, startup
from dashboard.web.app import create_app
from support import ROOT, TempDirTestCase
from test_module_medicine_doses import BASE, PORT, SYDNEY_NOON

LOG, PLANS, MARKS = "pet_treatment_plan__doses", "pet_treatment_plan__plans", "pet_treatment_plan__marks"
SECRET = "Invented tablet QZX347"
EIGHT = "2026-11-20T08:00"


class PetPlanCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        for name in ("people", "pets", "pet_treatment_plan"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.records = records.Records(self.conn, self.registry)
        self.info = self.registry[LOG]
        settings.put(self.conn, daily.ZONE_KEY, "Australia/Sydney")
        self.zone = daily.household_zone(self.conn)
        self.maria = self.records.create("people__people", {"name": "Maria Garcia", "lives_here": True})
        self.biscuit = self.records.create("pets__pets", {"name": "Biscuit", "species": "dog"})
        self.rex = self.records.create("pets__pets", {"name": "Rex", "species": "dog"})
        self.tablet = self.records.create("pets__treatments", {"pet": self.biscuit, "name": SECRET, "kind": "medicine"})
        self.rex_tablet = self.records.create("pets__treatments", {"pet": self.rex, "name": "Invented drops", "kind": "medicine"})
        self.plan_id = self.records.create(PLANS, {"pet": self.biscuit, "treatment": self.tablet, "times": "8:00 am, 8:00 pm",
                                                   "starts": "2026-11-19", "ends": "2026-11-21", "amount": "1",
                                                   "unit": "tablet"})
        self.web = self.client()

    def client(self, now=SYDNEY_NOON):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["NOW"] = lambda: now
        app.config["TODAY"] = lambda: now.astimezone(self.zone).date()
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def get(self, path, status=200):
        reply = self.web.get(path, base_url=BASE)
        self.assertEqual(reply.status_code, status, path)
        return reply.get_data(as_text=True)

    def post(self, path, status=200, **data):
        reply = self.web.post(path, base_url=BASE, data={"_csrf": self.web.csrf, **data})
        self.assertEqual(reply.status_code, status, path)
        return reply.get_data(as_text=True)

    def entry(self, at="2026-11-19T08:10:00", **values):
        return self.records.create(LOG, {"pet": self.biscuit, "treatment": self.tablet, "given_at": at, **values})

    def day(self, day="2026-11-20", show=False):
        if show:
            return self.post(f"/daily/{LOG}", subject=str(self.biscuit), day=day)
        return self.get(f"/daily/{LOG}?subject={self.biscuit}&day={day}")

    def states(self, now=datetime(2026, 11, 20, 12, 0)):
        return {p.at.strftime("%d %H:%M"): p.state for p in plans.between(
            self.conn, self.registry, self.info, self.biscuit, date(2026, 11, 20), date(2026, 11, 20), now)}


class PetPlanTests(PetPlanCase):
    def test_the_module_loads_as_a_private_health_plan(self):
        for name in (LOG, PLANS, MARKS):
            table = self.registry[name].table
            self.assertTrue(table.private and table.health and not table.suggestions, name)
        self.assertEqual(self.registry[PLANS].table.plan["log"], LOG)

    def test_only_a_pets_own_treatment_may_be_planned_or_recorded(self):
        for call in (lambda: self.records.create(PLANS, {"pet": self.biscuit, "treatment": self.rex_tablet, "times": "8:00 am",
                                                          "starts": "2026-11-19"}),
                     lambda: self.entry(treatment=self.rex_tablet)):
            with self.assertRaises(records.ValidationError) as caught:
                call()
            self.assertIn("treatment", caught.exception.problems)

    def test_a_planned_time_meets_an_entry_and_the_rest_say_not_recorded_yet(self):
        self.entry("2026-11-20T08:30:00")
        self.assertEqual(self.states(), {"20 08:00": "recorded", "20 20:00": "planned"})
        self.assertEqual(self.states(datetime(2026, 11, 20, 23, 0))["20 20:00"], "not_recorded")

    def test_the_day_page_counts_before_show_and_names_after_it(self):
        self.entry("2026-11-19T08:10:00")
        before = self.day("2026-11-20")
        main = before[before.index("<main"):before.index("</main>")]
        self.assertIn("1 planned time, not recorded yet", main)
        self.assertIn("this pet", main)
        for words in (SECRET, "Biscuit", "tablet"):
            self.assertNotIn(words, main)
        after = self.day("2026-11-20", show=True)
        self.assertRegex(after, r"8:00 am · Invented tablet QZX347 [^<]*· Not recorded yet")
        self.assertNotRegex(after, r"(?i)overdue|forgot|streak")

    def test_not_needed_and_missed_are_a_persons_own_press_with_undo(self):
        def press(do, at=EIGHT, status=200):
            return self.post(f"/daily/{LOG}/plan", status, subject=str(self.biscuit), day=at[:10], plan=str(self.plan_id), at=at, do=do)
        self.assertIn("8:00 am is marked as missed. Undo is beside it.", press("missed"))
        self.assertEqual(self.states()["20 08:00"], "missed")
        press("undo")
        self.assertEqual(self.states()["20 08:00"], "not_recorded")
        press("not_needed", "2026-11-20T20:00")
        self.assertEqual(self.states()["20 20:00"], "not_needed")
        press("undo", "2026-11-20T20:00")
        self.assertIn("has not come yet", press("missed", "2026-11-20T20:00", 409))

    def test_each_plan_has_its_own_window(self):
        self.records.update(PLANS, self.plan_id, {"window_hours": "0.5"})
        self.entry("2026-11-20T08:45:00")
        self.assertEqual(self.states()["20 08:00"], "not_recorded")
        self.records.update(PLANS, self.plan_id, {"window_hours": "1"})
        self.assertEqual(self.states()["20 08:00"], "recorded")

    def test_the_pets_page_offers_the_log_and_the_calendar_says_pet(self):
        self.entry()
        page = self.get(f"/t/pets__pets/{self.biscuit}")
        self.assertIn(f"/daily/{LOG}", page)
        self.assertNotIn(SECRET, page)
        month = self.get(f"/calendar/{LOG}?subject={self.biscuit}&month=2026-11")
        self.assertIn("Planned in this pet&#39;s treatment plan", month)
        self.assertNotIn("this person", month)
        self.assertNotIn(SECRET, month)

    def test_deleting_a_plan_deletes_its_marks_and_a_pet_without_a_plan_sees_nothing_new(self):
        self.post(f"/daily/{LOG}/plan", subject=str(self.biscuit), day="2026-11-20", plan=str(self.plan_id), at=EIGHT, do="missed")
        self.records.delete(PLANS, self.plan_id)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {MARKS} WHERE deleted_at IS NULL").fetchone()[0], 0)
        self.assertNotIn("Planned in this", self.get(f"/calendar/{LOG}?subject={self.rex}&month=2026-11"))
