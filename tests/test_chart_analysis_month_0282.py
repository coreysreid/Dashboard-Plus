"""Tests for Months of the year (decision 0282): days grouped by month of the year across years, nothing said below 3 days from 2 different years in every month, the page's words, bars that go to their rows, and links from the other Analysis pages."""
import re
import unittest
from datetime import date, timedelta

from test_chart_analysis_0215 import BASE, WEIGHT, _Household  # first: it sets up the path
from dashboard.core import analysis, records


def _years(first: date, days: int, level) -> analysis.Series:
    """One value a day from `first` for `days` days, `level(day)` each, with a small wobble so ranks differ."""
    return analysis.Series(values={first + timedelta(days=i): level(first + timedelta(days=i)) + (i % 5) * 0.01
                                   for i in range(days)}, unit="kg")


class GroupingTests(unittest.TestCase):
    def test_days_fall_in_their_month_of_the_year_with_their_years(self):
        found = analysis.by_month_of_year(_years(date(2024, 12, 30), 5, lambda d: 1.0))
        self.assertEqual([m.name for m in found.months][:2], ["January", "February"])
        self.assertEqual((len(found.months[0].values), found.months[0].years), (3, {2025}))
        self.assertEqual(found.months[11].years, {2024})

    def test_one_year_of_every_day_is_not_tested(self):
        found = analysis.by_month_of_year(_years(date(2025, 1, 1), 365, lambda d: d.month))
        self.assertEqual(len(found.short), 12)  # each month has its days from one year only
        self.assertFalse(found.tested)

    def test_a_steady_season_over_two_years_is_clear_and_a_flat_one_is_not(self):
        summer = _years(date(2024, 1, 1), 731, lambda d: 5.0 if d.month in (12, 1, 2) else 4.0)
        found = analysis.by_month_of_year(summer)
        self.assertEqual(found.short, [])
        self.assertTrue(found.clear)
        self.assertIn(max(found.months, key=lambda m: m.mean).name, ("December", "January", "February"))
        flat = analysis.Series(values={date(2024, 1, 1) + timedelta(days=i): float(i % 7) for i in range(731)})
        self.assertFalse(analysis.by_month_of_year(flat).clear)


class PageTests(_Household):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from dashboard.core import db
        conn = db.connect(cls.data / "dashboard.db")
        store = records.Records(conn, cls.registry)
        cls.second = store.create("pets__pets", {"name": "Test pet two"})
        for i in range(0, 760, 9):  # a weigh-in every 9 days for just over two years
            day = date(2024, 10, 1) + timedelta(days=i)
            store.create("pets__weigh_ins", {"pet": cls.second, "day": day.isoformat(),
                                             "weight": f"{5.5 if day.month in (6, 7, 8) else 5.0 + (i % 4) * 0.01}"})
        conn.close()

    def month(self, query: str, status: int = 200) -> str:
        response = self.client.get("/analysis/months-of-the-year" + query, base_url=BASE)
        self.assertEqual(response.status_code, status)
        return response.get_data(as_text=True)

    def test_the_other_pages_link_here_and_nothing_is_said_before_a_choice(self):
        self.assertIn('<a href="/analysis/months-of-the-year">Months of the year</a>', self.page(""))
        week = self.client.get("/analysis/days-of-the-week", base_url=BASE).get_data(as_text=True)
        self.assertIn('<a href="/analysis/months-of-the-year">Months of the year</a>', week)
        page = self.month("")
        self.assertIn('value="all" checked', page)  # all dates unless fewer are chosen
        self.assertNotIn("analysis-headline", page)

    def test_two_years_of_weigh_ins_by_month_with_bars_and_table(self):
        page = self.month(f"?first={WEIGHT}:{self.second}")
        words = self.text(page)
        self.assertRegex(words, r"“[^”]*Weight” tended to differ by month of the year over \d+ days: highest on "
                                r"average in (June|July|August) \(5\.5 kg\) and lowest in \w+ \(5 kg\)")
        self.assertIn("It can't say why", words)
        for word in ("because", "caused", "leads to"):
            self.assertNotIn(word, words.split("It can't say why")[0])
        marks = re.findall(r'<a href="#(analysis-month-\w+)" class="chart-mark"', page)
        self.assertEqual(len(marks), 12)
        for anchor in marks:
            self.assertIn(f'<tr id="{anchor}">', page)

    def test_one_year_is_not_enough_and_says_so(self):
        words = self.text(self.month(f"?first={WEIGHT}:{self.second}&range=1y"))
        self.assertIn("Not enough days to compare the months of the year yet: each month needs at least 3 days with a "
                      "value, from at least 2 different years, and 12 months do not have them.", words)
        self.assertNotIn('class="chart-mark"', self.month(f"?first={WEIGHT}:{self.second}&range=1y"))

    def test_an_unknown_measure_is_refused(self):
        self.assertIn("Choose something to look at", self.text(self.month("?first=dots.nope:1", status=400)))


if __name__ == "__main__":
    unittest.main()
