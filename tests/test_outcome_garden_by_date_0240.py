"""Tests for garden jobs done by their Due on date on What your records did (decision 0240): done jobs set against the date chosen, open jobs and jobs with no Due on never counted, and no judgement words."""
import shutil

import test_outcome_done_by_date_0238 as done_by  # first: it sets up the path
from support import ROOT
from dashboard.core import outcomes

JOBS = "garden__jobs"


class GardenByDateTests(done_by.DoneByDateTests):
    def garden(self):
        shutil.copytree(ROOT / "modules" / "garden", self.tmp / "modules" / "garden", dirs_exist_ok=True)
        self.start(())

    def job(self, title, due, done_on=None):
        values = {"title": title, "due_on": due}
        if done_on:
            values.update(done=True, done_on=done_on)
        return self.store.create(JOBS, values)

    def test_done_jobs_are_set_against_their_due_on_date(self):
        self.garden()
        self.job("Sow beans", "2026-11-10", "2026-11-08")
        self.job("Stake tomatoes", "2026-11-15", "2026-11-18")
        self.job("Mulch beds", None, "2026-11-20")
        self.job("Turn compost", "2026-11-12")  # not done: never counted
        text = self.section("Garden jobs done by their Due on date", self.text("/outcomes/month?month=2026-11"))
        self.assertIn("1 of 2 jobs done on or before the Due on date you chose; 1 job done after it.", text)
        self.assertIn("1 job done had no Due on date, so it is not counted either way.", text)
        self.assertIn("(18 November 2026, due on 15 November 2026: after it)", text)
        self.assertNotIn("Turn compost", text)
        for word in done_by.JUDGEMENT:
            self.assertNotIn(word, text.lower())
        self.assertIn("garden__jobs.done_by_due", [m.key for m in outcomes.in_time_rules(self.registry)])
