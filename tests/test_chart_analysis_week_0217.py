"""Tests for Days of the week (decision 0217): the Kruskal–Wallis arithmetic, days grouped in the household's week order, nothing said below 3 days on each day of the week, the page's words, bars that go to their rows, and "every entry is in" coming back to this page."""
import re
import unittest
from datetime import date, timedelta

from test_chart_analysis_0215 import BASE, BINS, FOOD, WEIGHT, _Household  # first: it sets up the path
from dashboard.core import analysis

MONDAY = date(2026, 6, 1)  # a Monday


def _weeks(count: int, by_weekday: dict[int, float], wobble: bool = True) -> analysis.Series:
    """`count` weeks of one value a day, each day of the week its own level, with a small wobble so ranks differ."""
    values = {}
    for week in range(count):
        for day in range(7):
            values[MONDAY + timedelta(days=7 * week + day)] = by_weekday[day] + ((week % 3) * 0.1 if wobble else 0)
    return analysis.Series(values=values, unit="g")


class ArithmeticTests(unittest.TestCase):
    def test_the_upper_gamma_matches_chi_squared(self):
        # The 5% points of chi-squared with 6, 2 and 1 degrees of freedom (published tables).
        self.assertAlmostEqual(analysis.gamma_q(3, 12.5916 / 2), 0.05, places=4)
        self.assertAlmostEqual(analysis.gamma_q(1, 5.9915 / 2), 0.05, places=4)
        self.assertAlmostEqual(analysis.gamma_q(0.5, 3.8415 / 2), 0.05, places=4)
        self.assertEqual(analysis.gamma_q(3, 0), 1.0)

    def test_kruskal_wallis_matches_a_worked_example(self):
        # Hollander and Wolfe's three groups: H = 0.7714, p = 0.680.
        h, p = analysis.kruskal_wallis([[2.9, 3.0, 2.5, 2.6, 3.2], [3.8, 2.7, 4.0, 2.4], [2.8, 3.4, 3.7, 2.2, 2.0]])
        self.assertAlmostEqual(h, 0.7714, places=4)
        self.assertAlmostEqual(p, 0.680, places=3)

    def test_every_value_the_same_is_not_tested(self):
        self.assertIsNone(analysis.kruskal_wallis([[1, 1], [1, 1, 1]]))


class GroupingTests(unittest.TestCase):
    def test_the_week_starts_on_the_households_first_day(self):
        part = _weeks(3, {d: d for d in range(7)})
        self.assertEqual([w.name for w in analysis.by_weekday(part).weekdays][:2], ["Monday", "Tuesday"])
        sunday_first = analysis.by_weekday(part, "sunday").weekdays
        self.assertEqual((sunday_first[0].name, sunday_first[-1].name), ("Sunday", "Saturday"))
        self.assertEqual(sunday_first[0].values, [6.0, 6.1, 6.2])

    def test_fewer_than_three_days_on_any_day_of_the_week_is_not_tested(self):
        part = _weeks(4, {d: d for d in range(7)})
        for week in range(2):
            del part.values[MONDAY + timedelta(days=7 * week + 1)]  # two Tuesdays left out
        found = analysis.by_weekday(part)
        self.assertEqual([w.name for w in found.short], ["Tuesday"])
        self.assertFalse(found.tested)

    def test_a_steady_weekly_pattern_is_clear_and_a_flat_one_is_not(self):
        level = {0: 100, 1: 100, 2: 100, 3: 100, 4: 100, 5: 160, 6: 120}
        found = analysis.by_weekday(_weeks(6, level))
        self.assertTrue(found.clear)
        self.assertEqual(max(found.weekdays, key=lambda w: w.mean).name, "Saturday")
        flat = analysis.Series(values={MONDAY + timedelta(days=i): float(i // 7) for i in range(42)})  # each week its own level
        self.assertFalse(analysis.by_weekday(flat).clear)

    def test_the_median_of_an_even_count(self):
        self.assertEqual(analysis.Weekday(0, [1, 5, 3, 9]).median, 4)


class PageTests(_Household):
    def week(self, query: str, status: int = 200) -> str:
        response = self.client.get("/analysis/days-of-the-week" + query, base_url=BASE)
        self.assertEqual(response.status_code, status)
        return response.get_data(as_text=True)

    def test_compare_links_here_and_nothing_is_said_before_a_choice(self):
        compare = self.page("")
        self.assertIn('<a href="/analysis/days-of-the-week">Days of the week</a>', compare)
        page = self.week("")
        self.assertIn(f'value="{FOOD}:{self.pet}"', page)
        self.assertNotIn("analysis-headline", page)

    def test_a_reading_by_day_of_the_week_with_its_bars_and_table(self):
        page = self.week(f"?first={WEIGHT}:{self.pet}&range=all")
        words = self.text(page)
        self.assertRegex(words, r"(No clear difference between the days of the week for “[^”]*Weight” over \d+ days|"
                                r"“[^”]*Weight” tended to differ by day of the week over \d+ days: highest on average "
                                r"on \w+days \([\d.]+ kg\) and lowest on \w+days)")
        self.assertIn("It can't say why", words)
        for word in ("because", "caused", "leads to"):
            self.assertNotIn(word, words.split("It can't say why")[0])
        marks = re.findall(r'<a href="#(analysis-week-\w+)" class="chart-mark"', page)
        self.assertEqual(len(marks), 7)
        for anchor in marks:
            self.assertIn(f'<tr id="{anchor}">', page)

    def test_too_few_days_says_which_day_of_the_week_is_short(self):
        words = self.text(self.week(f"?first={WEIGHT}:{self.pet}&range=3m"))
        self.assertRegex(words, r"Not enough days to compare the days of the week yet: each needs at least 3 days with "
                                r"a value, and \w+day has \d")
        self.assertIn("Not enough days", words.split("Each day of the week")[-1])
        self.assertNotIn("analysis-week-monday\" class=\"chart-mark", self.week(f"?first={WEIGHT}:{self.pet}&range=3m"))

    def test_a_count_that_is_always_one_has_nothing_to_compare(self):
        words = self.text(self.week(f"?first={BINS}:{self.routine}&range=all"))
        self.assertIn("Nothing to compare yet", words)
        self.assertIn("every entry is in", words)

    def test_an_unknown_measure_is_refused(self):
        self.assertIn("Choose something to look at", self.text(self.week("?first=bars.nope.x:1", status=400)))

    def test_every_entry_is_in_comes_back_here_and_can_be_taken_back(self):
        query = f"?first={BINS}:{self.routine}&range=1y"
        token = re.search(r'name="_csrf" value="([^"]+)"', self.week(query)).group(1)
        form = {"_csrf": token, "look": "week", "first": f"{BINS}:{self.routine}", "range": "1y", "which": "first"}
        said = self.client.post("/analysis/say", data={**form, "since": "01/06/2026", "through": "31/10/2026"},
                                base_url=BASE)
        self.assertEqual(said.status_code, 303)
        self.assertTrue(said.headers["Location"].startswith("/analysis/days-of-the-week?"))
        words = self.text(self.week(said.headers["Location"].split("/analysis/days-of-the-week")[1].split("#")[0]))
        self.assertIn("inside those dates now count as 0", words)
        self.assertNotIn("Nothing to compare yet", words)  # a 0 on empty days means there is something to compare
        row = self.conn.execute("SELECT id FROM core__complete_through ORDER BY id DESC").fetchone()[0]
        taken = self.client.post("/analysis/take-back", data={**form, "row": row}, base_url=BASE)
        self.assertTrue(taken.headers["Location"].startswith("/analysis/days-of-the-week?"))
        bad = self.client.post("/analysis/say", data={**form, "since": "31/10/2026", "through": "01/06/2026"},
                               base_url=BASE)
        self.assertEqual(bad.status_code, 400)
        self.assertIn("<h1 id=\"top\">Days of the week</h1>", bad.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
