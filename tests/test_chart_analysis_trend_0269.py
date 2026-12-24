"""Tests for Going up or down (decision 0269): the Mann-Kendall test and the Theil-Sen line, four weeks of days before a direction is named, the page's words and months, and "every entry is in" coming back to this page."""
import re
import unittest
from datetime import date, timedelta

from test_chart_analysis_0215 import BASE, BINS, FOOD, WEIGHT, _Household  # first: it sets up the path
from dashboard.core import analysis
from dashboard.web.chart_analysis import about, look_links

START = date(2026, 3, 1)


def _days(values: list[float], step: int = 1) -> analysis.Series:
    return analysis.Series(values={START + timedelta(days=i * step): v for i, v in enumerate(values)}, unit="g")


class ArithmeticTests(unittest.TestCase):
    def test_a_steady_rise_is_clear_with_its_rate_a_day(self):
        found = analysis.trend(_days([100 + 0.5 * i + (1 if i % 2 else -1) for i in range(40)]))
        self.assertTrue(found.clear and found.up)
        self.assertAlmostEqual(found.per_day, 0.5, delta=0.1)
        self.assertEqual((found.days, found.span), (40, 40))
        self.assertLess(found.start, found.end)

    def test_mann_kendall_matches_its_formula(self):
        # 1, 2, 3, 4: every one of the 6 pairs rises, so S = 6; the variance is 4 x 3 x 13 / 18 = 26 / 3.
        s, p = analysis.mann_kendall([1, 2, 3, 4])
        self.assertEqual(s, 6)
        self.assertAlmostEqual(p, analysis.normal_p(5 / (26 / 3) ** 0.5), places=12)
        # Ties take their share off the variance: 1, 1, 2 has S = 2 and (3 x 2 x 11 - 2 x 1 x 9) / 18 = 8 / 3.
        s, p = analysis.mann_kendall([1, 1, 2])
        self.assertEqual(s, 2)
        self.assertAlmostEqual(p, analysis.normal_p(1 / (8 / 3) ** 0.5), places=12)
        self.assertIsNone(analysis.mann_kendall([3, 3, 3]))

    def test_a_few_odd_days_barely_move_the_line(self):
        values = [float(i) for i in range(30)]
        values[5] = 500.0
        values[20] = -300.0
        slope, intercept = analysis.theil_sen([(i, v) for i, v in enumerate(values)])
        self.assertAlmostEqual(slope, 1.0, delta=0.05)
        self.assertAlmostEqual(intercept, 0.0, delta=1)

    def test_real_dates_set_the_rate(self):
        found = analysis.trend(_days([float(i) for i in range(25)], step=7))  # one a week: 1/7 a day
        self.assertAlmostEqual(found.per_day, 1 / 7, places=9)
        self.assertEqual(found.span, 24 * 7 + 1)

    def test_no_direction_too_few_or_too_short(self):
        self.assertFalse(analysis.trend(_days([10, 12, 11, 13] * 10)).clear)
        self.assertIsNone(analysis.trend(_days([4] * 30)))
        self.assertIsNone(analysis.trend(_days(list(range(19)))))
        short = analysis.trend(_days(list(range(25))))  # a clear rise, but over 25 days only
        self.assertLess(short.p, analysis.ALPHA)
        self.assertFalse(short.clear)

    def test_numbers_are_about_three_figures(self):
        self.assertEqual([about(v) for v in (0, 0.012345, 0.00012345, 1.2345, 123.45, 12345.6)],
                         ["0", "0.0123", "0.0001", "1.23", "123", "12346"])


class PageTests(_Household):
    def trend(self, query: str, status: int = 200) -> str:
        response = self.client.get("/analysis/up-or-down" + query, base_url=BASE)
        self.assertEqual(response.status_code, status)
        return response.get_data(as_text=True)

    def test_linked_from_when_it_changed_and_under_a_chart(self):
        change = self.client.get("/analysis/when-it-changed", base_url=BASE).get_data(as_text=True)
        self.assertIn('<a href="/analysis/up-or-down">Going up or down</a>', change)
        links = look_links(self.registry, FOOD, self.pet)
        self.assertIn({"words": "Going up or down", "part": "trends", "href": f"/analysis/up-or-down?first={FOOD}%3A{self.pet}"},
                      links)
        self.assertNotIn("analysis-headline", self.trend(""))

    def test_the_sentence_and_the_months(self):
        page = self.trend(f"?first={FOOD}:{self.pet}&range=all")
        words = self.text(page)
        self.assertRegex(words, r"(“[^”]*Food put out” tended to go (up|down) across \d+ days with a value: about [\d.]+ g a "
                                r"(week|month), from about [\d.]+ g to about [\d.]+ g along the trend line\.|No clear "
                                r"direction in “[^”]*Food put out” over \d+ days)")
        self.assertIn("It can't say why, or that it will carry on", words)
        for word in ("because", "caused", "due to"):
            self.assertNotIn(word, words.split("It can't say why")[0])
        marks = re.findall(r'<a href="#(analysis-trend-\d{4}-\d{2})" class="chart-mark"', page)
        self.assertGreater(len(marks), 12)
        for anchor in marks:
            self.assertIn(f'<tr id="{anchor}">', page)
        self.assertIn(f'href="/analysis/when-it-changed?first={FOOD}%3A{self.pet}&amp;range=all"', page)

    def test_too_few_days_and_nothing_that_changes(self):
        words = self.text(self.trend(f"?first={WEIGHT}:{self.pet}&range=3m"))
        self.assertRegex(words, r"Not enough days to look for a direction yet: \d+ days? (has|have) a value\. At "
                                r"least 20 are needed, so \d+ more\.")
        self.assertIn("Nothing to compare yet", self.text(self.trend(f"?first={BINS}:{self.routine}&range=all")))
        self.assertIn("Choose something to look at", self.text(self.trend("?first=nope", status=400)))

    def test_every_entry_is_in_comes_back_here(self):
        query = f"?first={BINS}:{self.routine}&range=1y"
        token = re.search(r'name="_csrf" value="([^"]+)"', self.trend(query)).group(1)
        form = {"_csrf": token, "look": "trend", "first": f"{BINS}:{self.routine}", "range": "1y", "which": "first"}
        said = self.client.post("/analysis/say", data={**form, "since": "01/06/2026", "through": "31/10/2026"},
                                base_url=BASE)
        self.assertTrue(said.headers["Location"].startswith("/analysis/up-or-down?"))
        self.addCleanup(lambda: (self.conn.execute("DELETE FROM core__complete_through"), self.conn.commit()))
        bad = self.client.post("/analysis/say", data={**form, "since": "31/10/2026", "through": "01/06/2026"},
                               base_url=BASE)
        self.assertEqual(bad.status_code, 400)
        self.assertIn('<h1 id="top">Going up or down</h1>', bad.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
