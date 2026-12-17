"""Tests for What your records did (decision 0223): last month by default, wins with totals only within a unit, counts against the month before only when both are whole, "collecting a baseline" when only this month is (decision 0232), no judgement words, and Was this useful kept as one answer a month."""
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, outcomes, records, settings, startup
from dashboard.web import outcome_month
from dashboard.web.app import create_app

PORT = 5223
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 11)
WINS, MOVES = "wins__wins", "stock__movements"
THROWN = "stock__movements.thrown_away"
JUDGEMENT = ("score", "streak", "target", "goal", "improv", "well done", "great", "good job", "better", "worse",
             "failed", "missed")


class MonthScreenTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        for name in ("people", "stock", "wins"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "GB")
        self.item = self.store.create("stock__items", {"name": "Tinned tomatoes", "category": "pantry", "unit": "tins"})
        self.store.create(MOVES, {"item": self.item, "reason": "bought", "amount": 12, "happened_on": "2026-08-01"})

    def win(self, day, what, amount=None, unit=None, kind="money_saved"):
        return self.store.create(WINS, {"day": day, "kind": kind, "what": what, "amount": amount, "unit": unit})

    def thrown(self, day):
        self.store.create(MOVES, {"item": self.item, "reason": "thrown_away", "amount": 1, "happened_on": day})

    def client(self):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: TODAY
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def text(self, client=None, path="/outcomes/month"):
        response = (client or self.client()).get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        page = response.get_data(as_text=True)
        main = page[page.index("<main"):page.index("</main>")] if "<main" in page else page
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'")
        return re.sub(r" ([:.,;])", r"\1", text)

    def test_it_opens_on_last_month_and_lists_its_wins_only(self):
        self.win("2026-11-04", "Used the soup kits before their use-by date", 12.5, "AUD", "waste_avoided")
        self.win("2026-10-30", "An October win")
        self.win("2026-12-02", "A December win")
        text = self.text()
        self.assertIn("What your records did: November 2026", text)
        self.assertIn("Used the soup kits before their use-by date", text)
        self.assertIn("Waste avoided", text)
        self.assertNotIn("An October win", text)
        self.assertNotIn("A December win", text)
        self.assertIn("A December win", self.text(path="/outcomes/month?month=2026-12"))
        self.assertIn("November 2026", self.text(path="/outcomes/month?month=2027-05"))  # never after this month

    def test_amounts_are_added_only_within_the_same_unit(self):
        self.win("2026-11-04", "Soup kits used", 12.5, "AUD")
        self.win("2026-11-09", "Spare filter found", 30, "aud")
        self.win("2026-11-12", "Found the key quickly", 20, "minutes", "time_saved")
        self.win("2026-11-20", "No unit given", 5)
        text = self.text()
        self.assertIn("Together: 42.5 AUD across 2 wins", text)
        self.assertNotIn("minutes across", text)  # one win alone is not a total
        self.assertEqual(outcome_month.totals([{"amount": 5, "unit": None}, {"amount": 6, "unit": ""}]), [])

    def test_no_wins_says_so_without_judging(self):
        text = self.text()
        self.assertIn("No wins written down for November 2026", text)
        for word in JUDGEMENT:
            self.assertNotIn(word, text.lower())

    def test_counts_say_not_counted_then_the_month_before(self):
        self.assertIn("Thrown away or expired: Not counted yet", self.text())
        for day in ("2026-10-03", "2026-10-20", "2026-11-05"):
            self.thrown(day)
        outcomes.say(self.conn, THROWN, "2026-10-01", "2026-11-30", TODAY)
        text = self.text()
        self.assertIn("1 entry, 1 fewer than October 2026 (2 entries)", text)
        december = self.text(path="/outcomes/month?month=2026-12")
        self.assertNotIn("than November", december)

    def test_a_counted_month_without_the_month_before_is_collecting_a_baseline(self):
        self.thrown("2026-11-05")
        outcomes.say(self.conn, THROWN, "2026-11-01", "2026-11-30", TODAY)
        text = self.text()
        self.assertIn("Thrown away or expired: 1 entry, collecting a baseline: October 2026 is not counted, so there "
                      "is nothing to set it beside.", text)
        self.assertNotIn("collecting a baseline", self.text(path="/outcomes/month?month=2026-12"))
        self.assertNotIn("collecting a baseline", self.text(path="/outcomes/month?month=2026-10"))

    def test_was_this_useful_keeps_one_answer_a_month(self):
        client = self.client()
        reply = client.post("/outcomes/month/useful", data={"_csrf": client.csrf, "month": "2026-11", "answer": "yes"},
                            base_url=BASE)
        self.assertEqual(reply.status_code, 303)
        client.post("/outcomes/month/useful", data={"_csrf": client.csrf, "month": "2026-11", "answer": "no"},
                    base_url=BASE)
        client.post("/outcomes/month/useful", data={"_csrf": client.csrf, "month": "2026-11", "answer": "maybe"},
                    base_url=BASE)
        client.post("/outcomes/month/useful", data={"_csrf": client.csrf, "month": "2031-01", "answer": "yes"},
                    base_url=BASE)
        self.assertEqual(settings.get(self.conn, outcome_month.USEFUL), {"2026-11": "no"})
        self.assertIn("You said no for November 2026", self.text(client))
        self.assertEqual(client.post("/outcomes/month/useful", data={"month": "2026-11", "answer": "yes"},
                                     base_url=BASE).status_code, 400)  # no form token

    def test_home_and_month_by_month_link_here(self):
        client = self.client()
        self.assertIn('href="/outcomes/month"', client.get("/", base_url=BASE).get_data(as_text=True))
        self.assertIn('href="/outcomes/month"', client.get("/outcomes", base_url=BASE).get_data(as_text=True))
