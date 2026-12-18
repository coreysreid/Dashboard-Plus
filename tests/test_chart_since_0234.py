"""Tests for looking at the days since a linked change (decision 0234): after a Yes to "Could they be related?", Analysis offers the days since that shift on their own, When it changed links there, and a Yes taken back or never given offers nothing."""
import re

import test_chart_related_0224 as related  # first: it sets up the path; imported whole so its tests run once
from test_chart_analysis_0215 import BASE
from dashboard.web import chart_analysis

WEEK = "/analysis/days-of-the-week?first={}&range={}"
CHANGE = "/analysis/when-it-changed?first={}&range=1y"
OPTION = "Since the change you linked to a note or entry"


class SinceTests(related.RelatedTests):
    def food(self) -> str:
        return f"{related.FOOD}%3A{self.new_pet}"

    def days(self, page: str) -> int:
        return int(re.search(r"on (\d+) days?\.", self.text(page)).group(1))

    def test_nothing_is_offered_before_a_yes(self):
        page = self.get(WEEK.format(self.food(), "since"))
        self.assertNotIn(OPTION, page)
        self.assertIn("The last year:", self.text(page))  # an unknown range is the last year
        self.assertNotIn("Days of the week since this change", self.get(CHANGE.format(self.food())))

    def test_after_a_yes_the_days_since_can_be_looked_at_on_their_own(self):
        year = self.days(self.get(WEEK.format(self.food(), "1y")))
        self.answer("yes")
        change = self.get(CHANGE.format(self.food()))
        self.assertIn("Days of the week since this change", change)
        link = re.search(r'href="(/analysis/days-of-the-week\?[^"]+)">Days of the week since this change', change)
        page = self.get(link.group(1).replace("&amp;", "&"))
        words = self.text(page)
        self.assertIn(f"{OPTION} (21 October 2026)", words)
        self.assertRegex(page, r'value="since" checked')
        self.assertIn("Since 21 October 2026, when the change you linked to a note or entry began:", words)
        since = self.days(page)
        self.assertEqual(since, 31)  # 21 October to 20 November, the last feeding
        self.assertLess(since, year)
        for word in ("because", "caused", "due to", "explains"):
            self.assertNotIn(word, words)

    def test_compare_two_measures_offers_it_for_either_measure(self):
        self.answer("yes")
        first = f"{related.FOOD}:{self.new_pet}"
        other = next(c["value"] for c in chart_analysis._choices(self.conn, self.registry) if c["value"] != first)
        page = self.get(f"/analysis?first={other}&second={first}&range=since".replace(":", "%3A"))
        self.assertIn(OPTION, page)
        self.assertIn("Since 21 October 2026, when the change you linked to a note or entry began:", self.text(page))

    def test_a_yes_taken_back_offers_nothing(self):
        self.answer("yes")
        token = re.search(r'name="_csrf" value="([^"]+)"', self.get()).group(1)
        self.client.post("/analysis/related/take-back", base_url=BASE, data={
            "_csrf": token, "shift": self.shift, "note": f"pets__chart_notes:{self.note}", "back": "/"})
        self.assertNotIn(OPTION, self.get(WEEK.format(self.food(), "since")))
        self.assertNotIn("Days of the week since this change", self.get(CHANGE.format(self.food())))
