"""Tests for jobs and routines done by their date on What your records did (decision 0238): Mark done keeps the date the job had, each month's work is set against it, skips and undated work never counted, and the words named by the module."""
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import dates, db, outcomes, records, settings, startup
from dashboard.web.app import create_app

PORT = 5238
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 11)
JOBS, WORK, ROUTINES, TIMES = "home_care__jobs", "home_care__work_done", "routines__routines", "routines__times"
JUDGEMENT = ("score", "streak", "target", "goal", "improv", "well done", "great", "good job", "better", "worse",
             "failed", "missed", "late", "overdue")


class DoneByDateTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        self.start(("people", "stock", "home_layout", "home_care", "routines"))

    def start(self, names, change=None):
        for name in names:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name, dirs_exist_ok=True)
        if change:
            path = self.tmp / "modules" / "home_care" / "tables.toml"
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
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.app.config["TODAY"] = lambda: TODAY
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        self.gutters = self.store.create(JOBS, {"name": "Clean the gutters", "kind": "gutters",
                                                "next_due": "2026-11-10"})

    def text(self, path="/outcomes/month"):
        response = self.client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        page = response.get_data(as_text=True)
        main = page[page.index("<main"):page.index("</main>")]
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'")
        return re.sub(r" ([:.,;)])", r"\1", text)

    def section(self, title, text):
        start = text.index(title)
        ends = [i for i in (text.find(" Routines done by", start + 1), text.find(" Used by its", start + 1),
                            text.find(" Worked out only", start + 1)) if i > 0]
        return text[start:min(ends)]

    def work(self, day, due_by=None):
        return self.store.create(WORK, {"job": self.gutters, "done_on": day, "due_by": due_by})

    def test_mark_done_keeps_the_date_the_job_had(self):
        page = self.client.get(f"/t/{JOBS}/{self.gutters}/do/done", base_url=BASE).get_data(as_text=True)
        form = {name: re.search(rf'name="{name}" value="([^"]+)"', page).group(1) for name in ("operation", "revision")}
        style = dates.household_style(self.conn)
        response = self.client.post(f"/t/{JOBS}/{self.gutters}/do/done", base_url=BASE, data=dict(
            form, _csrf=self.app.config["CSRF_TOKEN"], done_on=dates.show("2026-12-08", style), done_by="", notes="",
            next_choice="date", next_date=dates.show("2027-06-01", style)))
        self.assertIn(response.status_code, (200, 302, 303))
        saved = [dict(r) for r in self.conn.execute(f"SELECT done_on, due_by FROM {WORK} WHERE deleted_at IS NULL")]
        self.assertEqual(saved, [{"done_on": "2026-12-08", "due_by": "2026-11-10"}])
        self.assertEqual(self.store.get(JOBS, self.gutters)["next_due"], "2027-06-01")

    def test_each_job_done_is_set_against_the_date_it_had(self):
        self.work("2026-11-05", "2026-11-10")
        self.work("2026-11-10", "2026-11-10")  # on the day counts as by it
        self.work("2026-11-20", "2026-11-10")
        self.work("2026-11-25")  # added by hand with no date
        text = self.section("Home care jobs done by the date you chose", self.text("/outcomes/month?month=2026-11"))
        self.assertIn("2 of 3 jobs done on or before the Do again by date the job had; 1 job done after it.", text)
        self.assertIn("1 job done had no Do again by date, so it is not counted either way.", text)
        self.assertIn("(20 November 2026, do again by 10 November 2026: after it)", text)
        self.assertIn("(25 November 2026, no Do again by date)", text)
        for word in JUDGEMENT:
            self.assertNotIn(word, text.lower())

    def test_skipped_routines_are_never_counted(self):
        bins = self.store.create(ROUTINES, {"name": "Put the bins out"})
        for outcome, day, planned in (("done", "2026-11-03", "2026-11-03"), ("done", "2026-11-11", "2026-11-10"),
                                      ("skipped", "2026-11-17", "2026-11-17")):
            self.store.create(TIMES, {"routine": bins, "outcome": outcome, "done_on": day, "planned_for": planned})
        text = self.section("Routines done by the planned date", self.text("/outcomes/month?month=2026-11"))
        self.assertIn("1 of 2 times done on or before the date it was planned for; 1 time done after it.", text)
        self.assertIn("(11 November 2026, planned for 10 November 2026: after it)", text)
        self.assertNotIn("17 November", text)

    def test_a_month_with_no_work_says_so_and_rules_follow_the_modules(self):
        text = self.text("/outcomes/month?month=2026-11")
        self.assertIn("No entries in November 2026 with a Do again by date to set against.", text)
        self.assertEqual(sorted(m.key for m in outcomes.in_time_rules(self.registry)),
                         ["home_care__work_done.done_by_date", "routines__times.done_by_date",
                          "stock__movements.used_in_time"])

    def test_words_are_required(self):
        self.start((), change=lambda s: s.replace(
            'words = { against = "the Do again by date the job had", date = "Do again by date", short = "do again by" }',
            'words = { against = "the date" }'))
        problems = " ".join(p for ps in self.report.module_problems.values() for p in ps)
        self.assertIn("in_time: 'words' names the date in plain words", problems)
