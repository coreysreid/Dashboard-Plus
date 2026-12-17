"""Tests for things lent out back by their Due back date (decision 0250): returned loans set against the date on the loan, loans still out and other months never counted, and no judgement words."""
import shutil

import test_outcome_done_by_date_0238 as done_by  # first: it sets up the path
from support import ROOT
from dashboard.core import outcomes

LOANS = "lent_out__loans"


class LentBackByDateTests(done_by.DoneByDateTests):
    def lent_out(self):
        shutil.copytree(ROOT / "modules" / "lent_out", self.tmp / "modules" / "lent_out", dirs_exist_ok=True)
        self.start(())
        self.sam = self.store.create("people__people", {"name": "Sam Example"})

    def loan(self, name, lent, due, returned=None):
        values = {"name": name, "borrower": self.sam, "lent_on": lent, "due_back": due}
        if returned:
            values.update(status="returned", returned_on=returned)
        return self.store.create(LOANS, values)

    def test_returned_loans_are_set_against_their_due_back_date(self):
        self.lent_out()
        self.loan("Ladder", "2026-10-20", "2026-11-10", "2026-11-09")
        self.loan("Drill", "2026-11-01", "2026-11-10", "2026-11-10")  # on the day counts as by it
        self.loan("Tent", "2026-11-02", "2026-11-12", "2026-11-19")
        self.loan("Cake tin", "2026-11-05", "2026-11-20")  # still out: never counted
        self.loan("Jigsaw", "2026-09-01", "2026-09-30", "2026-10-28")  # another month
        text = self.section("Things lent out back by their Due back date",
                            self.text("/outcomes/month?month=2026-11") + " Worked out only")
        self.assertIn("2 of 3 things returned on or before the Due back date on the loan; 1 thing returned after it.",
                      text)
        self.assertIn("(19 November 2026, due back 12 November 2026: after it)", text)
        for name in ("Cake tin", "Jigsaw"):
            self.assertNotIn(name, text)
        for word in done_by.JUDGEMENT:
            self.assertNotIn(word, text.lower())
        self.assertIn("lent_out__loans.back_by_due", [m.key for m in outcomes.in_time_rules(self.registry)])
