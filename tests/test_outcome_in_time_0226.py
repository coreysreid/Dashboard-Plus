"""Tests for Used by its use-by date on What your records did (decision 0226): each Stock out marked used set against its batch's use-by date, after it said apart, no date never counted, other months and reasons left out, entries listed, and a bad declaration refused."""
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, outcomes, records, settings, startup
from dashboard.web.app import create_app

PORT = 5226
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 11)
MOVES, LOTS = "stock__movements", "stock__lots"
JUDGEMENT = ("score", "streak", "target", "goal", "improv", "well done", "great", "good job", "better", "worse",
             "failed", "missed")


class UsedInTimeTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        self.start(("people", "stock"))

    def start(self, names, change=None):
        for name in names:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name, dirs_exist_ok=True)
        if change:
            path = self.tmp / "modules" / "stock" / "tables.toml"
            path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        if self.report.module_problems:
            return
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "GB")
        self.item = self.store.create("stock__items", {"name": "Tinned tomatoes", "category": "pantry", "unit": "tins"})
        self.store.create(MOVES, {"item": self.item, "reason": "bought", "amount": 6, "happened_on": "2026-10-01",
                                  "expires": "2026-11-20"})
        self.store.create(MOVES, {"item": self.item, "reason": "bought", "amount": 3, "happened_on": "2026-10-01"})
        lots = {r["expires"]: r["id"] for r in self.conn.execute(f"SELECT id, expires FROM {LOTS}")}
        self.dated, self.undated = lots["2026-11-20"], lots[None]

    def used(self, day, lot, reason="used"):
        return self.store.create(MOVES, {"item": self.item, "reason": reason, "amount": 1, "happened_on": day,
                                         "lot": lot})

    def text(self, path="/outcomes/month"):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: TODAY
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        response = client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        page = response.get_data(as_text=True)
        main = page[page.index("<main"):page.index("</main>")]
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'")
        return re.sub(r" ([:.,;)])", r"\1", text)

    def test_each_use_is_set_against_its_batch_use_by_date(self):
        self.used("2026-11-05", self.dated)
        self.used("2026-11-20", self.dated)  # on the day counts as by it
        self.used("2026-11-25", self.dated)
        self.used("2026-11-10", self.undated)
        text = self.text()
        self.assertIn("Worked out from your records", text)
        self.assertIn("2 of 3 entries on or before the use-by date of the batch it came from; 1 entry after it.",
                      text)
        self.assertIn("1 entry had no use-by date, so it is not counted either way.", text)
        for word in JUDGEMENT:
            self.assertNotIn(word, text.lower())

    def test_other_months_other_reasons_and_deleted_entries_are_left_out(self):
        self.used("2026-10-15", self.dated)
        self.used("2026-11-12", self.dated, reason="thrown_away")
        gone = self.used("2026-11-06", self.dated)
        self.store.delete(MOVES, gone)
        measure = outcomes.in_time_rules(self.registry)[0]
        parts = outcomes.in_time(self.conn, self.registry, measure, date(2026, 11, 1), date(2026, 11, 30))
        self.assertEqual({k: len(v) for k, v in parts.items()}, {"in_time": 0, "after": 0, "no_date": 0})
        self.assertIn("No entries in November 2026 with a use-by date to set against.", self.text())
        self.assertIn("1 of 1 entry on or before", self.text("/outcomes/month?month=2026-10"))

    def test_the_entries_are_listed_with_their_dates(self):
        self.used("2026-11-05", self.dated)
        self.used("2026-11-25", self.dated)
        self.used("2026-11-10", self.undated)
        text = self.text()
        self.assertIn("Show the entries", text)
        self.assertIn("(5 November 2026, use by 20 November 2026)", text)
        self.assertIn("(25 November 2026, use by 20 November 2026: after it)", text)
        self.assertIn("(10 November 2026, no use-by date)", text)
        self.assertLess(text.index("5 November 2026, use"), text.index("10 November 2026, no"))

    def test_without_stock_there_is_no_section(self):
        self.assertEqual([m.key for m in outcomes.in_time_rules({k: v for k, v in self.registry.items()
                                                                 if not k.startswith("stock__")})], [])

    def test_a_by_that_is_not_a_date_is_refused(self):
        self.start((), change=lambda s: s.replace('by = { link = "lot", date = "expires" }',
                                                  'by = { link = "lot", date = "notes" }'))
        problems = " ".join(p for ps in self.report.module_problems.values() for p in ps)
        self.assertIn("in_time: 'by' must name a date column", problems)
