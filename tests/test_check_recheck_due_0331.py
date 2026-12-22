"""Tests for decision 0331: "Due for a re-check" beside a readiness question or seasonal checklist item whose source was checked over a year ago, and a Stock catalogue with pack sizes but no retailer links."""
import csv
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import check_sources  # noqa: E402
from support import ROOT, TempDirTestCase  # noqa: E402
from dashboard.core import db, settings, startup  # noqa: E402
from dashboard.core.country_packs import source_due  # noqa: E402
from dashboard.web.app import create_app  # noqa: E402

PORT = 5331
BASE = f"http://127.0.0.1:{PORT}"
WORDS = "Due for a re-check"
QUESTION = "/questions/readiness/fire-upper-floor"  # its source was checked 2026-11-16
SEASONAL_FIRST = date(2026, 11, 17)  # every seasonal source was checked on this day
CATALOGUE = ROOT / "modules" / "stock" / "catalogue.csv"


class SourceDueTests(TempDirTestCase):
    def test_the_one_year_line(self):
        self.assertFalse(source_due("2026-11-16", date(2027, 11, 16)))
        self.assertTrue(source_due("2026-11-16", date(2027, 11, 17)))
        self.assertFalse(source_due("2026-11-16", date(2026, 12, 22)))

    def test_leap_day_and_bad_dates(self):
        self.assertFalse(source_due("2028-02-29", date(2029, 3, 1)))
        self.assertTrue(source_due("2028-02-29", date(2029, 3, 2)))
        for bad in (None, "", "soon", "2026-13-01"):
            self.assertFalse(source_due(bad, date(2040, 1, 1)))


class PagesTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        for name in ("people", "stock", "home_layout", "medical", "pets", "readiness", "routines"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.storeys", 2)
        settings.put(self.conn, "household.country", "Australia")

    def page(self, path, today):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: today
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        response = client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)

    def test_question_page_and_list(self):
        for path in (QUESTION, "/questions/readiness"):
            self.assertNotIn(WORDS, self.page(path, date(2027, 11, 16)), path)
        self.assertIn(WORDS, self.page(QUESTION, date(2027, 11, 17)))
        self.assertIn(WORDS, self.page("/questions/readiness", date(2027, 11, 17)))

    def test_seasonal_page(self):
        self.assertNotIn(WORDS, self.page("/to-do/seasonal", date(2027, 11, 17)))
        self.assertIn(WORDS, self.page("/to-do/seasonal", date(2027, 11, 18)))


class DataTests(TempDirTestCase):
    def test_every_item_has_a_check_date(self):
        sources, problems = check_sources.collect(ROOT)
        self.assertEqual(problems, [])
        for where in ("modules/readiness/prompts.toml", "modules/routines/seasonal.toml"):
            found = [s for s in sources if s.where.startswith(where)]
            self.assertTrue(found, where)
            self.assertTrue(all(s.checked for s in found))

    def test_catalogue_has_no_retailer_links_and_keeps_pack_sizes(self):
        with CATALOGUE.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        for row in rows:
            for column, cell in row.items():
                if column != "shelf_life_source":  # an official or maker page for how long it keeps, not a shop
                    self.assertNotIn("://", cell or "", f"{row['key']} {column}")
            self.assertNotIn("tesco", row["shelf_life_source"])
        sizes = {r["key"]: r["typical_sizes"] for r in rows if r["typical_sizes"]}
        self.assertEqual(sizes["pasta"], "500 g")
        self.assertEqual(sizes["spaghetti"], "16 oz|32 oz")
        self.assertEqual(sizes["baked_beans"], "420 g|415 g")
        self.assertGreater(len(sizes), 10)
