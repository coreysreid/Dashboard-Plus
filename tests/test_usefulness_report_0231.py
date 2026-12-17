"""Tests for the Usefulness report (decision 0231): counts of the household's answers only, the page showing every line the file holds, the file saved only on a press with the token, and no names, notes or records in it."""
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, outcomes, records, settings, startup
from dashboard.web import chart_noticed
from dashboard.web.app import create_app
from dashboard.web.outcome_month import USEFUL

PORT = 5231
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 11)


class UsefulnessTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        for name in ("people", "pets", "wins"):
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

    def page(self):
        response = self.client.get("/settings/usefulness", base_url=BASE)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def answer(self):
        settings.put(self.conn, USEFUL, {"2026-10": "yes", "2026-11": "no", "2026-09": "yes"})
        settings.put(self.conn, outcomes.ASKED, {"pets__vet_visits:1": {"answer": "yes", "on": "2026-12-01"},
                                                 "pets__vet_visits:2": {"answer": "no", "on": "2026-12-02"}})
        settings.put(self.conn, chart_noticed.RELATED, [
            {"shift": "dots.pets__weights:1@2026-11-02", "note": "pets__notes:4", "answer": "not_sure", "on": "2026-11-05"},
            {"shift": "dots.pets__weights:1@2026-11-02", "note": "pets__notes:4", "answer": "yes", "on": "2026-12-06"},
            {"shift": "dots.pets__weights:2@2026-10-02", "note": "pets__notes:7", "answer": "nonsense", "on": "2026-10-09"}])
        settings.put(self.conn, chart_noticed.MUTED, ["dots.pets__weights|pets__notes"])
        settings.put(self.conn, chart_noticed.SET_ASIDE, ["a", "b"])

    def test_the_page_lists_every_count_the_file_holds(self):
        self.answer()
        page = self.page()
        for line in ("Was this page useful? on What your records did: 2 yes, 1 no",
                     "Did your records help?: 1 yes, 1 not this time",
                     "Could they be related?: 1 yes, 0 no, 0 not sure, 1 that doesn&#39;t make sense",
                     "Measures no longer asked about with a notes list: 1",
                     "Shifts set aside with Not now: 2",
                     "Noticed in your records waiting now: 0",
                     "Share of Could they be related? questions answered: 100%"):
            self.assertIn(line, page)
        self.assertIn('href="/settings/usefulness"', self.client.get("/settings", base_url=BASE).get_data(as_text=True))

    def test_the_file_is_the_same_lines_and_only_on_a_press(self):
        self.answer()
        token = re.search(r'name="_csrf" value="([^"]+)"', self.page()).group(1)
        self.assertNotEqual(self.client.post("/settings/usefulness", base_url=BASE, data={}).status_code, 200)
        reply = self.client.post("/settings/usefulness", base_url=BASE, data={"_csrf": token})
        self.assertEqual(reply.status_code, 200)
        self.assertIn('attachment; filename="dashboard-plus-usefulness-2026-12-11.txt"',
                      reply.headers["Content-Disposition"])
        text = reply.get_data(as_text=True)
        self.assertTrue(text.startswith("Dashboard Plus usefulness report (counts only"))
        self.assertIn("Could they be related?: 1 yes, 0 no, 0 not sure, 1 that doesn't make sense", text)
        for private in ("pets__", "weights", "2026-11", "2026-10", "vet_visits", "@"):
            self.assertNotIn(private, text)

    def test_nothing_answered_says_so(self):
        page = self.page()
        self.assertIn("Was this page useful? on What your records did: 0 yes, 0 no", page)
        self.assertIn("Share of Could they be related? questions answered: none asked yet", page)
