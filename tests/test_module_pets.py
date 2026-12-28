"""Tests for the Pets module: it loads beside People, counts pets for water, asks about vets and shows what is due, and vet visits counted per month (decision 0286)."""
import re
import shutil
from datetime import date, timedelta

from support import ROOT, TempDirTestCase
from dashboard.core import db, modules, records, settings, startup, watch
from dashboard.web.app import create_app

PORT = 5128
BASE = f"http://127.0.0.1:{PORT}"


class PetsModuleTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        for name in ("people", "pets", "stock"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.records = records.Records(self.conn, self.registry)

    def client(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        return client

    def test_module_loads_without_problems(self):
        self.assertEqual(self.report.module_problems, {})
        self.assertIn("pets", self.report.modules)

    def test_pets_recorded_count_towards_days_of_water(self):
        settings.put(self.conn, "household.pets", 5)  # the number from setup no longer counts once Pets is on
        self.records.create("pets__pets", {"name": "Rex", "species": "dog"})
        self.assertEqual(watch.household(self.conn, self.registry).pets, 1)

    def test_asks_for_the_vet_and_the_vets_phone(self):
        pet = self.records.create("pets__pets", {"name": "Rex", "species": "dog"})
        messages = lambda: [g.message for g in watch.gaps(self.conn, self.registry) if "vet" in g.message]  # noqa: E731
        self.assertEqual(messages(), ["Who is Rex's vet? Their vet is not filled in yet."])
        vet = self.records.create("people__people", {"name": "Riverside Vet Clinic"})
        self.records.update("pets__pets", pet, {"vet": vet})
        self.assertEqual(messages(), ["What number would you call for Riverside Vet Clinic, Rex's vet? Neither Phone nor Other phone is saved."])
        self.records.update("people__people", vet, {"phone": "555 0150"})
        self.assertEqual(messages(), [])

    def test_vet_other_phone_closes_gap_and_prints(self):
        pet = self.records.create("pets__pets", {"name": "Example pet", "species": "dog"})
        vet = self.records.create("people__people", {"name": "Example clinic", "other_phone": "555 0197"})
        self.records.update("pets__pets", pet, {"vet": vet})
        self.assertFalse(any("vet" in gap.message for gap in watch.gaps(self.conn, self.registry)))
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        self.assertIn("555 0197", client.post("/sheet/pets/pets", base_url=BASE, data={
            "_csrf": app.config["CSRF_TOKEN"], "version": "redacted"}).get_data(as_text=True))
        self.records.update("people__people", vet, {"other_phone": None})
        self.assertTrue(any("Neither Phone nor Other phone" in gap.message
                            for gap in watch.gaps(self.conn, self.registry)))

    def test_treatments_and_vaccinations_show_as_due(self):
        today = date.today()
        pet = self.records.create("pets__pets", {"name": "Rex", "species": "dog",
                                                 "vaccinations_due": (today - timedelta(days=2)).isoformat()})
        self.records.create("pets__treatments", {"pet": pet, "name": "Flea chew", "kind": "flea",
                                                 "next_due": (today + timedelta(days=3)).isoformat()})
        details = {i.name: i.detail for i in watch.expiring(self.conn, self.registry, today)}
        self.assertTrue(details["Rex"].startswith("vaccinations overdue since"))
        self.assertTrue(details["Flea chew"].startswith("due "))
        self.assertIn("(in 3 days)", details["Flea chew"])

    def test_pet_details_sheet_prints(self):
        vet = self.records.create("people__people", {"name": "Riverside Vet Clinic", "phone": "555 0150"})
        self.records.create("pets__pets", {"name": "Rex", "species": "dog", "microchip": "900000000123456",
                                           "vet": vet})
        client = self.client()
        token = client.application.config["CSRF_TOKEN"]
        choice = client.get("/sheet/pets/pets", base_url=BASE).get_data(as_text=True)
        self.assertIn("Microchip number", choice)  # named, and only read when the detailed sheet is asked for (0409)
        self.assertNotIn("900000000123456", choice)
        page = client.post("/sheet/pets/pets", base_url=BASE, data={"_csrf": token, "version": "redacted"}).get_data(as_text=True)
        self.assertNotIn("900000000123456", page)
        self.assertIn("Riverside Vet Clinic", page)
        page = client.post("/sheet/pets/pets", base_url=BASE, data={"_csrf": token, "version": "detailed", "confirm": "yes"}).get_data(as_text=True)
        self.assertIn("900000000123456", page)
        self.assertIn("Riverside Vet Clinic", page)

    def test_setup_asks_for_each_pets_name_and_kind(self):
        client = self.client()
        settings.put(self.conn, "setup.done", False)
        page = client.get("/setup", base_url=BASE).get_data(as_text=True)
        self.assertIn('name="pet_1"', page)
        self.assertNotIn('name="pets"', page)  # no bare count when Pets is on
        app_csrf = client.application.config["CSRF_TOKEN"]
        client.post("/setup", data={"_csrf": app_csrf, "name_1": "Person A", "pet_1": "Rex", "pet_kind_1": "dog",
                                    "pet_2": "Whiskers", "pet_kind_2": "cat",
                                    "modules": ["people", "pets", "stock"]}, base_url=BASE)
        rows = self.conn.execute("SELECT name, species FROM pets__pets ORDER BY name").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("Rex", "dog"), ("Whiskers", "cat")])
        self.assertEqual(settings.get(self.conn, "household.pets"), 2)

    def test_a_gap_naming_a_column_people_lacks_is_explained(self):
        folder = self.tmp / "modules" / "pets"
        text = (folder / "tables.toml").read_text(encoding="utf-8").replace('"vet.other_phone"', '"vet.fax"')
        (folder / "tables.toml").write_text(text, encoding="utf-8")
        _, failures = modules.discover(self.tmp / "modules")
        self.assertIn("'vet.fax' names a missing or private column", " ".join(failures["pets"]))

    def test_missing_all_refuses_mixed_links_and_private_phone(self):
        folder = self.tmp / "modules" / "pets"
        source = (folder / "tables.toml").read_text(encoding="utf-8")
        (folder / "tables.toml").write_text(
            source.replace('"vet.other_phone"', '"owner.other_phone"'), encoding="utf-8")
        _, failures = modules.discover(self.tmp / "modules")
        self.assertIn("two or more different linked columns of one record", " ".join(failures["pets"]))
        (folder / "tables.toml").write_text(
            source.replace('"vet.other_phone"', '"vet.address"'), encoding="utf-8")
        people = self.tmp / "modules" / "people" / "tables.toml"
        text = people.read_text(encoding="utf-8")
        people.write_text(text.replace('columns.address = { type = "longtext" }',
                                       'columns.address = { type = "longtext", sensitive = true }'), encoding="utf-8")
        _, failures = modules.discover(self.tmp / "modules")
        self.assertIn("'vet.address' names a missing or private column", " ".join(failures["pets"]))

    def test_migration_matches_its_description(self):
        from dashboard.core.schema import next_migration_sql
        self.assertIsNone(next_migration_sql(modules.load_module(ROOT / "modules" / "pets")))

    def test_a_treatment_page_shows_the_days_it_was_given_on_a_calendar_and_as_bars(self):
        """Decision 0249: a mark on each day it was given, never a missed day, kept off Things to do's Calendar,
        and the times given per month with the same values in words."""
        import re
        today = date.today()
        rex = self.records.create("pets__pets", {"name": "Rex", "species": "dog"})
        flea = self.records.create("pets__treatments", {"pet": rex, "name": "Flea and tick", "kind": "flea",
                                                        "next_due": (today + timedelta(days=10)).isoformat()})
        worm = self.records.create("pets__treatments", {"pet": rex, "name": "Worming tablet", "kind": "worming"})
        for days in (0, 33, 63):  # today's is always in the month the calendar opens on
            self.records.create("pets__given", {"treatment": flea, "given_on": (today - timedelta(days=days)).isoformat()})
        self.records.create("pets__given", {"treatment": worm, "given_on": today.isoformat()})
        client = self.client()
        page = client.get(f"/t/pets__treatments/{flea}", base_url=BASE).get_data(as_text=True)
        words = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))
        self.assertIn("Times given calendar", words)
        self.assertIn("1 time given recorded", words)
        self.assertIn("It does not mean anything was missed", words)
        self.assertIn("Give again by Due", words)  # the date stays in the summary, not on the calendar
        self.assertIn("Times given per month", words)
        self.assertIn("3 times given recorded", words)
        self.assertNotIn("missed dose", words)
        calendar = client.get(f"/calendar/pets__given?subject={flea}", base_url=BASE)
        self.assertEqual(calendar.status_code, 200)
        bars = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", client.get(
            f"/bars/pets__given/given?subject={worm}&by=month", base_url=BASE).get_data(as_text=True)))
        self.assertIn("1 time given recorded", bars)  # each treatment counts only its own times
        self.assertNotIn("Times given", client.get("/to-do/calendar", base_url=BASE).get_data(as_text=True))

    def test_vet_visits_are_counted_per_month_on_the_pets_page_never_why_or_what_it_cost(self):
        rex = self.records.create("pets__pets", {"name": "Rex", "species": "dog"})
        for day in ("2026-10-03", "2026-11-02", "2026-11-28"):
            self.records.create("pets__vet_visits", {"pet": rex, "day": day, "reason": "Sore paw", "cost": "85.00",
                                                     "notes": "Rest for a week"})
        client = self.client()
        self.assertIn(f"/bars/pets__vet_visits/visits?subject={rex}",
                      client.get(f"/t/pets__pets/{rex}", base_url=BASE).get_data(as_text=True))
        page = client.get(f"/bars/pets__vet_visits/visits?subject={rex}&end=2026-11-30", base_url=BASE).get_data(as_text=True)
        words = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", " ", page, flags=re.S)))
        self.assertIn("3 vet visits recorded", words)
        self.assertIn("November 2026: 2", words)
        for private in ("Sore paw", "85", "Rest for a week"):
            self.assertNotIn(private, words.split("Vet visits per month")[1])
