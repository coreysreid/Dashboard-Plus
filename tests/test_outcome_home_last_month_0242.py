"""Tests for Last month in your records on Home (decision 0242): in the first two weeks of a month, last month's worked-out figures as "3 of 4 jobs done" under each title, linking to What your records did, only when there is a figure, and no judgement words."""
import re
from datetime import date

import test_outcome_done_by_date_0238 as done_by  # first: it sets up the path
from dashboard.web import outcome_month

BASE, TODAY = done_by.BASE, done_by.TODAY


class LastMonthOnHomeTests(done_by.DoneByDateTests):
    def card(self):
        page = self.client.get("/", base_url=BASE).get_data(as_text=True)
        if "Last month in your records" not in page:
            return None
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))
        start = text.index("Last month in your records")
        return page, text[start:text.index("never calls a month good or bad", start)]

    def test_last_months_figures_show_early_in_the_month(self):
        self.work("2026-11-05", "2026-11-10")
        self.work("2026-11-20", "2026-11-10")
        page, text = self.card()
        self.assertIn("What your records did in November 2026", text)
        self.assertIn("Home care jobs done by the date you chose: 1 of 2 jobs done", text)
        self.assertIn('href="/outcomes/month?month=2026-11#in-time-h"', page)
        for word in done_by.JUDGEMENT:
            self.assertNotIn(word, text.lower())

    def test_no_card_without_a_figure_or_after_two_weeks(self):
        self.work("2026-11-25")  # no date to set against: no figure
        self.assertIsNone(self.card())
        self.work("2026-11-05", "2026-11-10")
        self.assertIsNotNone(self.card())
        self.assertIsNone(outcome_month.last_month(self.conn, self.registry, date(2026, 12, 15)))
        self.assertIsNotNone(outcome_month.last_month(self.conn, self.registry, date(2026, 12, 14)))
