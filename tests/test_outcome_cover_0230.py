"""Tests for Days of cover today on What your records did (decision 0230): today's drinking water beside the aim on every month's page, the working one link away, the household's own words when the people count is missing, no part without Stock, and no judgement words."""
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, records, settings, startup
from dashboard.web.app import create_app

PORT = 5230
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 11)


class CoverTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)

    def start(self, names):
        for name in names:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        data = self.tmp / "data"
        report = startup.prepare(data, self.tmp / "modules")
        self.conn = db.connect(data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.store = records.Records(self.conn, records.build_registry(report.loaded))
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: TODAY
        self.client = app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def text(self, path="/outcomes/month"):
        response = self.client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        main = page[page.index("<main"):page.index("</main>")]
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'")
        return page, re.sub(r" ([:.,;)])", r"\1", text)

    def water(self, litres):
        self.store.create("stock__items", {"name": "Water casks", "category": "water", "unit": "litres",
                                           "drinking": True, "quantity": litres})

    def test_todays_water_is_shown_beside_the_aim_on_every_month(self):
        self.start(("people", "stock", "pets"))
        settings.put(self.conn, "household.people", 2)
        self.store.create("pets__pets", {"name": "Rex", "species": "dog"})
        self.water(14)
        for month in ("2026-11", "2026-08"):
            page, text = self.text(f"/outcomes/month?month={month}")
            self.assertIn("Days of cover today Drinking water: about 2 days for 2 people and 1 pet; the aim is 3 days.",
                          text)
            self.assertIn("This is today's figure on every month's page, because past totals are not kept.", text)
            self.assertIn('href="/supplies/stock__items">Drinking water</a>', page)
            for word in ("short", "enough", "only", "good", "bad", "should", "better", "worse"):
                self.assertNotIn(f" {word} ", text.lower()[text.index("Days of cover today"):
                                                           text.index("Entries this month")])

    def test_a_missing_people_count_says_what_to_do(self):
        self.start(("people", "stock"))
        self.water(10)
        _, text = self.text()
        self.assertIn("Drinking water: Tell the program how many people live here to work out days of cover.", text)

    def test_no_part_without_a_supply(self):
        self.start(("people", "wins"))
        _, text = self.text()
        self.assertNotIn("Days of cover today", text)
