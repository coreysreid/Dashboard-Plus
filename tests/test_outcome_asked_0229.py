"""Tests for "Did your records help?" (decision 0229): a vet visit in the month is asked about by its kind, pet and day only, Yes is kept and opens Add a win on that day with nothing else filled, Not this time is kept, Ask again brings it back, only an entry on the page can be answered, no question without What our records did, and a bad declaration is refused."""
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, outcomes, records, settings, startup
from dashboard.web.app import create_app

PORT = 5229
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 11)
VISITS = "pets__vet_visits"
QUESTION = "A vet visit for Rex on 12 November 2026. Did your records help?"


class AskedTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        self.start("full", ("people", "pets", "wins"))

    def start(self, place, names, change=None):
        home = self.tmp / place
        for name in names:
            shutil.copytree(ROOT / "modules" / name, home / "modules" / name)
        if change:
            path = home / "modules" / "pets" / "tables.toml"
            path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
        self.data = home / "data"
        self.report = startup.prepare(self.data, home / "modules")
        if self.report.module_problems:
            return
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "AU")
        self.pet = self.store.create("pets__pets", {"name": "Rex", "species": "dog"})
        self.visit = self.store.create(VISITS, {"pet": self.pet, "day": "2026-11-12", "reason": "Limping",
                                                "cost": "180.00"})
        self.ref = f"{VISITS}:{self.visit}"
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: TODAY
        self.client = app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def page(self, path="/outcomes/month"):
        response = self.client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)

    def text(self, path="/outcomes/month"):
        page = self.page(path)
        main = page[page.index("<main"):page.index("</main>")]
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'")
        return re.sub(r" ([:.,;)])", r"\1", text)

    def press(self, answer, ref=None, month="2026-11", path="/outcomes/month/helped"):
        token = re.search(r'name="_csrf" value="([^"]+)"', self.page()).group(1)
        return self.client.post(path, base_url=BASE, data={"_csrf": token, "month": month, "ref": ref or self.ref,
                                                            "answer": answer})

    def test_a_visit_is_asked_about_by_its_kind_pet_and_day_only(self):
        text = self.text()
        self.assertIn("Did your records help?", text)
        self.assertIn(QUESTION, text)
        self.assertIn("Yes, write it down", text)
        self.assertNotIn("Limping", text)
        self.assertNotIn("180", text)
        for word in ("better", "worse", "should", "failed", "wasted", "because"):
            self.assertNotIn(word, text.lower())
        self.assertNotIn(QUESTION, self.text("/outcomes/month?month=2026-10"))

    def test_yes_is_kept_and_opens_add_a_win_on_that_day_with_nothing_else_filled(self):
        reply = self.press("yes")
        self.assertEqual((reply.status_code, reply.headers["Location"]), (303, "/t/wins__wins/new?day=2026-11-12"))
        self.assertEqual(outcomes.asked(self.conn)[self.ref]["answer"], "yes")
        form = self.page(reply.headers["Location"])
        self.assertIn('name="day" aria-describedby="f-day-help" value="12/11/26"', form)
        self.assertNotIn("Limping", form)
        text = self.text()
        self.assertNotIn(QUESTION, text)
        self.assertIn("A vet visit for Rex on 12 November 2026: yes, they helped. Ask again", text)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM wins__wins").fetchone()[0], 0)  # nothing written

    def test_not_this_time_is_kept_and_ask_again_brings_it_back(self):
        reply = self.press("no")
        self.assertTrue(reply.headers["Location"].endswith("done=asked#helped"))
        text = self.text(reply.headers["Location"])
        self.assertIn("Saved: not this time.", text)
        self.assertIn("A vet visit for Rex on 12 November 2026: not this time. Ask again", text)
        self.assertNotIn(QUESTION, text)
        self.press(None, path="/outcomes/month/helped/again")
        self.assertIn(QUESTION, self.text())
        self.assertEqual(outcomes.asked(self.conn), {})

    def test_only_an_entry_asked_about_on_that_months_page_can_be_answered(self):
        self.press("yes", month="2026-10")
        self.press("maybe")
        self.press("yes", ref=f"{VISITS}:9999")
        gone = self.store.create(VISITS, {"pet": self.pet, "day": "2026-11-20", "reason": "Check-up"})
        self.store.delete(VISITS, gone)
        self.press("yes", ref=f"{VISITS}:{gone}")
        self.assertEqual(outcomes.asked(self.conn), {})

    def test_no_question_without_what_our_records_did(self):
        self.start("no-wins", ("people", "pets"))
        self.assertNotIn("Did your records help?", self.text())

    def test_a_private_or_badly_declared_ask_is_refused(self):
        self.start("bad", ("people", "pets"), change=lambda s: s.replace('ask_win = { when = "day"', 'ask_win = { when = "reason"'))
        problems = " ".join(p for ps in self.report.module_problems.values() for p in ps)
        self.assertIn("ask_win: 'when' must name a date column", problems)
