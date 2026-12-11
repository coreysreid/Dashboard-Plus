"""Tests for suggestions waiting on Review beside a month (decision 0190): said beside the month they would fall in, counted or not, never added to its number, and gone once accepted or rejected."""
from test_outcomes_month_by_month_0185 import BASE, GARDEN, MOVES, NOT_COUNTED, STOCK, TODAY, OutcomesTestCase
from dashboard.core import outcomes, proposals


class WaitingTests(OutcomesTestCase):
    def suggest(self, *rows):
        batch = proposals.stage_import(self.conn, "made-up.csv", [(n + 2, table, values)
                                                                    for n, (table, values) in enumerate(rows)])
        return [r["id"] for r in self.conn.execute("SELECT id FROM core__proposals WHERE batch_id = ? ORDER BY id",
                                                   (batch,))]

    def thrown(self, day, reason="thrown_away"):
        return (MOVES, {"item": self.item, "reason": reason, "amount": 1, "happened_on": day})

    def test_waiting_suggestions_are_said_beside_their_month_and_never_counted(self):
        self.move("2026-10-02")
        self.suggest(self.thrown("2026-10-03"), self.thrown("2026-10-04", "expired"), self.thrown("2026-10-05", "used"),
                     self.thrown("2026-09-05"))
        outcomes.say(self.conn, STOCK, "2026-10-01", "2026-10-31", TODAY)
        october = self.month(2026, 10)
        self.assertEqual((october.count, october.waiting), (1, 2))
        text = self.text()
        self.assertIn("October 2026: 1 entry", text)
        self.assertIn("2 suggestions waiting on Review are not counted", text)
        self.assertIn(f"September 2026: {NOT_COUNTED} · 1 suggestion waiting on Review is not counted", text)

    def test_the_note_links_to_review(self):
        self.suggest(self.thrown("2026-10-03"))
        page = self.client().get("/outcomes", base_url=BASE).get_data(as_text=True)
        self.assertIn('<a href="/review">1 suggestion waiting on Review is not counted</a>', page)

    def test_accepted_suggestions_count_and_rejected_ones_go(self):
        keep, drop = self.suggest(self.thrown("2026-10-03"), self.thrown("2026-10-04"))
        outcomes.say(self.conn, STOCK, "2026-10-01", "2026-10-31", TODAY)
        self.assertEqual((self.month(2026, 10).count, self.month(2026, 10).waiting), (0, 2))
        proposals.accept(self.conn, self.registry, keep)
        proposals.reject(self.conn, drop)
        self.assertEqual((self.month(2026, 10).count, self.month(2026, 10).waiting), (1, 0))

    def test_a_garden_job_suggested_not_done_is_not_said(self):
        self.suggest((GARDEN, {"title": "Sow beans", "done": False, "done_on": "2026-10-05"}),
                     (GARDEN, {"title": "Weed the onions", "done": True, "done_on": "2026-10-06"}))
        self.assertEqual(self.month(2026, 10, key=f"{GARDEN}.done").waiting, 1)

    def test_how_worked_out_says_it_too(self):
        self.suggest(self.thrown("2026-10-03"))
        text = self.text(path=f"/outcomes/{STOCK}/2026-10")
        self.assertIn("1 suggestion waiting on Review is not counted . A suggestion counts only once you accept it on "
                      "Review.", text)
