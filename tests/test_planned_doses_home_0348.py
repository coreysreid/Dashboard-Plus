"""Tests for decision 0348: an optional line on Home counting today's planned doses not yet recorded, with no names, nothing when zero, off until chosen."""
from support import TempDirTestCase
from test_module_medicine_doses import SECRET
from test_module_medicine_plan import PlanCase, body

PET_PLANS = "pet_treatment_plan__plans"


class HomeCountCase(PlanCase):
    MODULES = ("people", "medicine_doses", "medicine_plan", "pets", "pet_treatment_plan")

    def setUp(self):
        super().setUp()
        self.biscuit = self.records.create("pets__pets", {"name": "Biscuit", "species": "dog"})
        self.tablet = self.records.create("pets__treatments", {"pet": self.biscuit, "name": "Invented worming QZX348",
                                                               "kind": "worming"})

    def home(self):
        return body(self.page("/", self.client()))

    def choose(self, value="on"):
        from dashboard.core import settings
        settings.put(self.conn, "household.plan_count", value)


class PlannedDosesOnHomeTests(HomeCountCase):
    def test_it_is_off_until_chosen(self):
        self.assertNotIn("planned dose", self.home())
        self.assertNotIn('data-card="planned-doses"', self.home())

    def test_a_calm_line_with_a_number_and_a_link_and_no_names(self):
        self.choose()
        text = self.home()  # 20 November, 12:00: the 8:00 am time has passed, the 8:00 pm one is ahead
        card = text[text.index('data-card="planned-doses"'):]
        card = card[:card.index("</section>")]
        self.assertIn("2 planned doses today, not recorded yet", card)
        self.assertIn('href="/t/medicine_plan__plans"', card)
        for words in (SECRET, "Rosa", "Garcia", "spoonful", "8:00", "1.5", "Biscuit", "QZX348"):
            self.assertNotIn(words, card)
        self.assertNotRegex(card, r"(?i)missed|overdue|late|forgot")

    def test_pets_are_counted_too_and_a_recorded_or_marked_time_is_not(self):
        self.choose()
        self.records.create(PET_PLANS, {"pet": self.biscuit, "treatment": self.tablet, "times": "9:00 am",
                                        "starts": "2026-11-20", "ends": "2026-11-20"})
        self.assertIn("3 planned doses today, not recorded yet", self.home())
        self.dose(at="2026-11-20T08:05:00")  # meets the person's 8:00 am
        self.assertIn("2 planned doses today, not recorded yet", self.home())

    def test_one_dose_says_dose_and_zero_shows_nothing(self):
        self.choose()
        self.records.update("medicine_plan__plans", self.plan_id, {"times": "8:00 pm"})
        self.assertIn("1 planned dose today, not recorded yet", self.home())
        self.records.update("medicine_plan__plans", self.plan_id, {"starts": "2026-11-25", "ends": ""})
        text = self.home()
        self.assertNotIn("planned dose", text)
        self.assertNotIn('data-card="planned-doses"', text)

    def test_the_choice_is_on_settings_and_saves(self):
        page = self.page("/settings/home", self.client())
        self.assertIn("Planned doses on Home", page)
        self.assertIn("Off: Home says nothing about planned doses", page)

    def test_the_choice_saves_from_settings_and_only_on_or_off_is_accepted(self):
        from dashboard.core import settings
        web = self.client()
        modules = list(self.MODULES)
        reply = web.post("/settings", base_url="http://127.0.0.1:5147", data={
            "_csrf": web.csrf, "modules": modules, "week_starts": "monday", "plan_count": "on"})
        self.assertIn(reply.status_code, (200, 302))
        self.assertEqual(settings.household_choice(self.conn, "plan_count"), "on")
        reply = web.post("/settings", base_url="http://127.0.0.1:5147", data={
            "_csrf": web.csrf, "modules": modules, "week_starts": "monday", "plan_count": "sometimes"})
        self.assertEqual(settings.household_choice(self.conn, "plan_count"), "on")
        self.assertIn("Choose on or off.", reply.get_data(as_text=True))


class HomeWithNothingLoadedTests(TempDirTestCase):
    def test_home_opens_when_no_modules_are_installed(self):
        """Home drawn with no records loaded: the planned-doses count is simply absent, not an error."""
        from dashboard.core import db, settings, startup
        from dashboard.web.app import create_app
        (self.tmp / "modules").mkdir()
        report = startup.prepare(self.tmp / "data", self.tmp / "modules")
        conn = db.connect(self.tmp / "data" / "dashboard.db")
        self.addCleanup(conn.close)
        settings.put(conn, "setup.done", True)
        app = create_app("t", lambda: None, report, data_dir=self.tmp / "data", session_key="k")
        app.config["PORT"] = 5348
        client = app.test_client()
        base = "http://127.0.0.1:5348"
        client.get("/?key=k", base_url=base)
        self.assertEqual(client.get("/", base_url=base).status_code, 200)
