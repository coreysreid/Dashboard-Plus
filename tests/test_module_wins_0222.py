"""Tests for What our records did (decision 0222): a person writes each win, helpers cannot, amounts are never added across units, Month by month counts wins, and bars count them per month or week (0280)."""
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, helpers, modules, outcomes, proposals, records, settings, startup
from dashboard.web.app import create_app

PORT = 5222
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 11)
WINS = "wins__wins"


class WinsModuleTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        shutil.copytree(ROOT / "modules" / "wins", self.tmp / "modules" / "wins")
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "GB")  # dates typed day first

    def client(self):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: TODAY
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def text(self, client, path):
        response = client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        page = response.get_data(as_text=True)
        page = re.sub(r"<style>.*?</style>", " ", page, flags=re.S)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page)).replace("&#39;", "'")

    def rows(self):
        return [dict(r) for r in self.conn.execute(f"SELECT * FROM {WINS} ORDER BY id")]

    def test_module_loads_on_its_own_and_takes_no_suggestions(self):
        self.assertEqual(self.report.module_problems, {})
        module = modules.load_module(ROOT / "modules" / "wins")
        self.assertEqual(module.requires, [])
        self.assertFalse(module.tables["wins"].suggestions)

    def test_a_person_adds_a_win_from_its_own_screen(self):
        client = self.client()
        self.assertIn("Add a win", self.text(client, f"/t/{WINS}"))
        reply = client.post(f"/t/{WINS}/new", data={"_csrf": client.csrf, "day": "02/12/26", "kind": "waste_avoided",
                                                     "what": "Used the soup kits before their use-by date",
                                                     "amount": "12.50", "unit": "AUD"}, base_url=BASE)
        self.assertIn(reply.status_code, (302, 303), reply.get_data(as_text=True)[:400])
        rows = self.rows()
        self.assertEqual([(r["day"], r["kind"], r["unit"]) for r in rows], [("2026-12-02", "waste_avoided", "AUD")])
        self.assertIn("Used the soup kits before their use-by date", self.text(client, f"/t/{WINS}"))

    def test_an_amount_is_optional_and_never_below_zero(self):
        client = self.client()
        reply = client.post(f"/t/{WINS}/new", data={"_csrf": client.csrf, "day": "02/12/26", "kind": "caught_early",
                                                     "what": "Noticed the cat eating less"}, base_url=BASE)
        self.assertIn(reply.status_code, (302, 303))
        refused = client.post(f"/t/{WINS}/new", data={"_csrf": client.csrf, "day": "02/12/26", "kind": "money_saved",
                                                       "what": "A guess", "amount": "-5"}, base_url=BASE)
        self.assertEqual(refused.status_code, 422)
        self.assertEqual(len(self.rows()), 1)

    def test_a_helper_cannot_write_a_win(self):
        helper, _key = helpers.issue(self.conn, self.data, "Kitchen helper", "suggest", ["wins"])
        with self.assertRaises(proposals.ProposalError) as refused:
            proposals.submit(self.conn, self.registry, helper, {"request_key": "w1", "why": "I think so", "entries": [
                {"table": WINS, "values": {"day": "2026-12-02", "kind": "money_saved", "what": "A helper's guess"}}]})
        self.assertIn(helpers.NOT_SUGGESTED, str(refused.exception.problems))
        self.assertEqual(self.rows(), [])

    def test_month_by_month_counts_wins_only_once_every_win_is_in(self):
        for day in ("2026-11-03", "2026-11-20"):
            self.store.create(WINS, {"day": day, "kind": "time_saved", "what": "Found the spare key in the list"})
        measure = outcomes.find(self.registry, f"{WINS}.wins")
        self.assertIsNotNone(measure)
        self.assertIsNone(outcomes.months(self.conn, measure, date(2026, 11, 1), TODAY, shown=1)[0].count)
        outcomes.say(self.conn, measure.key, "2026-11-01", "2026-11-30", TODAY)
        self.assertEqual(outcomes.months(self.conn, measure, date(2026, 11, 1), TODAY, shown=1)[0].count, 2)
        self.assertIn("Wins written down", self.text(self.client(), "/outcomes"))

    def test_the_help_says_never_to_guess_and_units_never_add_up(self):
        labels = modules.load_module(ROOT / "modules" / "wins").labels["tables"]["wins"]["columns"]
        self.assertIn("Never a guess", labels["amount"]["help"])
        self.assertIn("never added together", labels["unit"]["help"])

    def test_bars_count_the_wins_written_down_per_month_and_add_no_amounts(self):
        client = self.client()
        for day, kind in (("02/12/26", "waste_avoided"), ("05/12/26", "money_saved"), ("10/11/26", "time_saved")):
            client.post(f"/t/{WINS}/new", data={"_csrf": client.csrf, "day": day, "kind": kind, "what": "Used it",
                                                 "amount": "4", "unit": "AUD"}, base_url=BASE)
        self.assertIn("Wins written down per month", self.text(client, f"/t/{WINS}"))
        page = self.text(client, f"/bars/{WINS}/written")
        self.assertIn("3 wins recorded", page)
        self.assertIn("November 2026: 1", page)
        self.assertIn("December 2026 (so far): 2", page)
        self.assertIn("how much each one saved is not added up", page)
        self.assertNotIn("8 AUD", page)
        self.assertIn("Wins written down per week", self.text(client, f"/bars/{WINS}/written?by=week"))
