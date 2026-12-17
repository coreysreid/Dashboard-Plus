"""Tests for the Nguyen example household (decision 0192): the same file every run, no real places, loads cleanly, years of records on a chart and a timeline."""
import contextlib
import io
import re
import shutil
import sqlite3
import tempfile
import tomllib
import unittest
from datetime import date, timedelta
from pathlib import Path

from support import EXAMPLE_HOUSEHOLDS, ROOT, freeze_today
from dashboard.core import settings, startup
import load_example
import make_demo_household

TODAY = date(2026, 11, 20)
BASE = "http://127.0.0.1:5199"
# Australian states and territories, their short forms and their capital cities: none may appear (decision 0192).
PLACES = ("New South Wales", "Victoria", "Queensland", "South Australia", "Western Australia", "Tasmania",
          "Northern Territory", "Australian Capital Territory", "Jervis Bay", "Sydney", "Melbourne", "Brisbane",
          "Adelaide", "Perth", "Hobart", "Darwin", "Canberra")
SHORT_FORMS = ("NSW", "VIC", "Vic", "QLD", "Qld", "SA", "WA", "TAS", "Tas", "NT", "ACT")


def plain(page: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))


class GeneratorTests(unittest.TestCase):
    def test_the_same_file_comes_out_every_run_and_matches_the_one_in_examples(self):
        first, second = make_demo_household.build(), make_demo_household.build()
        self.assertEqual(first, second)
        self.assertEqual(make_demo_household.OUT.read_text(encoding="utf-8"), first,
                         "examples/households/nguyen.toml is out of date: run tools/make_demo_household.py")
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(make_demo_household.main(["--check"]), 0)
        self.assertIn("up to date", said.getvalue())

    def test_no_state_territory_or_capital_city_is_named(self):
        text = make_demo_household.build()
        for place in PLACES:
            self.assertNotIn(place.lower(), text.lower(), place)
        for short in SHORT_FORMS:
            self.assertIsNone(re.search(rf"\b{short}\b", text), short)
        self.assertNotIn("region", tomllib.loads(text)["setup"])

    def test_phones_are_from_the_fiction_list_and_emails_use_example_com(self):
        text = make_demo_household.build()
        phones = set(re.findall(r'phone = "([^"]+)"', text))
        self.assertTrue(phones)
        self.assertLessEqual(phones, set(make_demo_household.FICTION_PHONES))
        emails = re.findall(r"[\w.+-]+@[\w.-]+", text)
        self.assertTrue(emails)
        self.assertTrue(all(e.endswith("@example.com") for e in emails), emails)

    def test_it_is_one_of_the_example_households(self):
        self.assertIn("nguyen", EXAMPLE_HOUSEHOLDS)
        self.assertEqual(load_example.household_path("nguyen"), make_demo_household.OUT)


class LoadedTests(unittest.TestCase):
    """One load for the whole class: it is the largest example (about 3,600 records)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="dashboard-nguyen-"))
        cls.data = cls.tmp / "nguyen"
        cls.added = load_example.load("nguyen", cls.data, today=TODAY)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        freeze_today(self, TODAY)
        self.conn = sqlite3.connect(self.data / "dashboard.db")
        self.conn.row_factory = sqlite3.Row
        self.addCleanup(self.conn.close)

    def one(self, sql, *params):
        return self.conn.execute(sql, params).fetchone()[0]

    def client(self):
        from dashboard.web.app import create_app
        report = startup.prepare(self.data, ROOT / "modules")
        self.assertEqual(report.module_problems, {})
        app = create_app("t", lambda: None, report, data_dir=self.data, session_key="k")
        app.config.update(PORT=5199, TODAY=lambda: TODAY)
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        return client

    def test_every_row_loads_with_the_modules_it_chose_and_no_region(self):
        text = make_demo_household.OUT.read_text(encoding="utf-8")
        self.assertEqual(self.added, text.count("[["))
        chosen = tomllib.loads(text)["setup"]["modules"]
        self.assertEqual(sorted(settings.enabled_modules(self.conn)), sorted(chosen))
        self.assertEqual(settings.get(self.conn, "household.country"), "Australia")
        self.assertIsNone(settings.get(self.conn, "household.region"))
        for table, at_least in (("person_visits__visits", 20), ("medicine_plan__plans", 2),
                                ("medicine_doses__doses", 600), ("pet_feeding__servings", 1900)):
            self.assertGreaterEqual(self.one(f"SELECT COUNT(*) FROM {table}"), at_least, table)

    def test_biscuits_latest_weight_is_inside_the_range_the_household_set(self):
        pet = self.conn.execute("SELECT id, weight_below, weight_above FROM pets__pets WHERE name = 'Biscuit'").fetchone()
        latest = self.one("SELECT weight FROM pets__weigh_ins WHERE pet = ? ORDER BY day DESC LIMIT 1", pet["id"])
        self.assertTrue(pet["weight_below"] < latest < pet["weight_above"], latest)

    def test_the_weight_chart_spans_years(self):
        biscuit = self.one("SELECT id FROM pets__pets WHERE name = 'Biscuit'")
        page = plain(self.client().get(f"/charts/pets__weigh_ins?subject={biscuit}", base_url=BASE)
                     .get_data(as_text=True))
        self.assertIn("49 weigh-ins recorded", page)
        found = re.search(r"all dates \((\d\d)/(\d\d)/(\d\d) to (\d\d)/(\d\d)/(\d\d)\)", page)
        self.assertIsNotNone(found, page[:400])
        day, month, year, *_ = found.groups()
        first = date(2000 + int(year), int(month), int(day))
        self.assertLessEqual(first, TODAY - timedelta(days=3 * 365))

    def test_the_meter_readings_span_years_and_only_go_up(self):
        """Decision 0246: about four years of monthly electricity readings, drawn on the service's page."""
        rows = self.conn.execute("SELECT reading, unit FROM utilities__readings ORDER BY read_on").fetchall()
        self.assertGreaterEqual(len(rows), 45)
        self.assertEqual({r["unit"] for r in rows}, {"kwh"})
        values = [r["reading"] for r in rows]
        self.assertEqual(values, sorted(values))
        power = self.one("SELECT id FROM utilities__services WHERE name = 'Home electricity'")
        page = plain(self.client().get(f"/t/utilities__services/{power}", base_url=BASE).get_data(as_text=True))
        self.assertIn(f"{len(rows)} meter readings recorded", page)
        self.assertIn("kWh a day on average over those 30 days, not the amount on any one day.", page)

    def test_the_timeline_pages_back_years_through_weigh_ins_and_visits(self):
        biscuit = self.one("SELECT id FROM pets__pets WHERE name = 'Biscuit'")
        client = self.client()
        before = (TODAY - timedelta(days=3 * 365)).replace(day=1)
        page = plain(client.get(f"/timeline/pets__pets/{biscuit}?before={before.isoformat()}", base_url=BASE)
                     .get_data(as_text=True))
        self.assertIn("◆ Weigh-in", page)
        self.assertIn("A gap only means nothing was recorded", page)
        years = [int(y) for y in re.findall(r"\b(?:January|February|March|April|May|June|July|August|September|"
                                            r"October|November|December) (\d{4})\b", page)]
        self.assertTrue(years and max(years) <= TODAY.year - 3, years)
        bao = self.one("SELECT id FROM people__people WHERE name = 'Bao Nguyen'")
        page = plain(client.get(f"/timeline/people__people/{bao}?before={(TODAY - timedelta(days=700)).isoformat()}",
                                base_url=BASE).get_data(as_text=True))
        self.assertIn("1 visit recorded on", page)  # a private health list: counted until Show
        self.assertNotIn("Regular check-up", page)


if __name__ == "__main__":
    unittest.main()
