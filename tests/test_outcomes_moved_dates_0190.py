"""Tests for dates moved after the household's word (decision 0190): an entry moved into a counted month is named as moved here, one moved out is said beside the month it left and on its How worked out page, and a first date is never called a move."""
from test_outcomes_how_worked_out_0190 import said_earlier
from test_outcomes_month_by_month_0185 import GARDEN, MOVES, STOCK, OutcomesTestCase
from dashboard.core import outcomes


class MovedDateTests(OutcomesTestCase):
    def setUp(self):
        super().setUp()
        self.entry = self.move("2026-10-03")

    def test_moving_a_date_out_of_a_counted_month_is_said_beside_it(self):
        said_earlier(self, "2026-09-01", "2026-11-30")
        self.store.update(MOVES, self.entry, {"happened_on": "2026-11-05"})
        october, november = self.month(2026, 10), self.month(2026, 11)
        self.assertEqual((october.count, october.moved_out, october.changed), (0, 1, 0))
        self.assertEqual((november.count, november.moved_in, november.changed), (1, 1, 1))
        text = self.text()
        self.assertIn("October 2026: 0 entries How worked out", text)
        self.assertIn("October 2026 · 1 entry moved to another month after you said this", text)
        self.assertIn("November 2026: 1 entry How worked out", text)
        self.assertIn("November 2026 · 1 added, changed or deleted after you said this (1 moved here from another "
                      "month)", text)

    def test_how_worked_out_names_both_sides_of_the_move(self):
        said_earlier(self, "2026-09-01", "2026-11-30")
        self.store.update(MOVES, self.entry, {"happened_on": "2026-11-05"})
        october = self.text(path=f"/outcomes/{STOCK}/2026-10")
        self.assertIn("moved to another month after you said this. Now dated 5 November 2026.", october)
        november = self.text(path=f"/outcomes/{STOCK}/2026-11")
        self.assertIn("5 November 2026 · Date moved here after you said this", november)

    def test_a_move_inside_the_same_month_is_a_change_not_a_move(self):
        said_earlier(self, "2026-10-01", "2026-10-31")
        self.store.update(MOVES, self.entry, {"happened_on": "2026-10-09"})
        october = self.month(2026, 10)
        self.assertEqual((october.changed, october.moved_in, october.moved_out), (1, 0, 0))

    def test_moved_there_and_back_again_is_not_a_move(self):
        said_earlier(self, "2026-10-01", "2026-11-30")
        self.store.update(MOVES, self.entry, {"happened_on": "2026-11-05"})
        self.store.update(MOVES, self.entry, {"happened_on": "2026-10-03"})
        self.assertEqual((self.month(2026, 10).moved_out, self.month(2026, 11).moved_in), (0, 0))

    def test_a_move_before_the_households_word_is_not_flagged(self):
        self.store.update(MOVES, self.entry, {"happened_on": "2026-11-05"})
        said_earlier(self, "2026-09-01", "2026-11-30")
        self.assertEqual((self.month(2026, 10).moved_out, self.month(2026, 11).moved_in), (0, 0))
        self.assertNotIn("moved", self.text())

    def test_a_month_not_counted_says_nothing_of_moves(self):
        said_earlier(self, "2026-11-01", "2026-11-30")
        self.store.update(MOVES, self.entry, {"happened_on": "2026-11-05"})
        october = self.month(2026, 10)
        self.assertFalse(october.counted)
        self.assertEqual(october.moved_out, 0)
        self.assertEqual(self.month(2026, 11).moved_in, 1)

    def test_a_garden_job_first_marked_done_is_added_not_moved(self):
        job = self.store.create(GARDEN, {"title": "Weed the onions", "done": False})
        said_earlier(self, "2026-10-01", "2026-10-31", key=f"{GARDEN}.done")
        self.store.update(GARDEN, job, {"done": True, "done_on": "2026-10-05"})
        october = self.month(2026, 10, key=f"{GARDEN}.done")
        self.assertEqual((october.count, october.changed, october.moved_in), (1, 1, 0))

    def test_an_entry_of_another_kind_moved_is_not_said(self):
        used = self.move("2026-10-04", reason="used")
        said_earlier(self, "2026-10-01", "2026-11-30")
        self.store.update(MOVES, used, {"happened_on": "2026-11-05"})
        self.assertEqual(outcomes.date_moves(self.conn, self.measure, "2026-01-01T00:00:00+00:00"), {})
