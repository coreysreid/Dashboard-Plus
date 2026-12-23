"""Tests for Smoothed over N days (decision 0355): the moving average skips empty days and needs half its window, the chart names its line and the table matches, only the same measures as Compare two measures are offered."""
import re
import unittest
from datetime import date, timedelta

from test_chart_analysis_0215 import BASE, FOOD, WEIGHT, _Household  # first: it sets up the path
from dashboard.core import analysis
from dashboard.web import charts

START = date(2026, 3, 1)


def _on(values: dict[int, float]) -> dict[date, float]:
    return {START + timedelta(days=i): v for i, v in values.items()}


class ArithmeticTests(unittest.TestCase):
    def test_a_full_window_is_its_plain_average(self):
        found = analysis.moving_average(_on({i: float(i) for i in range(10)}), 7)
        self.assertAlmostEqual(found[START + timedelta(days=9)], 6.0)  # days 3 to 9
        self.assertAlmostEqual(found[START + timedelta(days=6)], 3.0)  # days 0 to 6

    def test_an_empty_day_is_skipped_never_counted_as_zero(self):
        values = _on({0: 10.0, 1: 10.0, 2: 10.0, 4: 10.0, 5: 10.0, 6: 10.0})  # day 3 has nothing
        found = analysis.moving_average(values, 7)
        self.assertAlmostEqual(found[START + timedelta(days=6)], 10.0)  # six days averaged, not seven with a 0

    def test_a_window_needs_at_least_half_its_days(self):
        values = _on({0: 5.0, 1: 5.0, 2: 5.0, 3: 5.0, 20: 8.0})
        found = analysis.moving_average(values, 7)
        self.assertIn(START + timedelta(days=3), found)  # 4 of 7 is more than half
        self.assertNotIn(START + timedelta(days=20), found)  # 1 of 7 is not
        self.assertNotIn(START + timedelta(days=0), analysis.moving_average(_on({0: 1.0}), 7))
        self.assertIn(START, analysis.moving_average(_on({0: 1.0, 1: 3.0}), 2))  # 1 of 2 is exactly half

    def test_choices_are_a_short_fixed_list(self):
        self.assertEqual(analysis.SMOOTH_CHOICES, (7, 14, 30))


class ChartTests(unittest.TestCase):
    def test_the_line_is_named_on_the_chart_and_under_the_dots(self):
        dots = [charts.Dot(START + timedelta(days=i), float(i % 4), f"day {i}", f"#r{i}") for i in range(10)]
        smooth = [(d.day, 1.5) for d in dots]
        svg = str(charts.dot_chart("c", "t", "d", dots, "Day", "g", str, average=(smooth, "Smoothed over 7 days", 7)))
        self.assertIn("chart-smoothed", svg)
        self.assertRegex(svg, r"chart-smoothed-label[^>]*>Smoothed over 7 days</text>")
        self.assertNotIn("chart-smoothed", str(charts.dot_chart("c", "t", "d", dots, "Day", "g", str)))


class PageTests(_Household):
    def smooth(self, query: str, status: int = 200) -> str:
        response = self.client.get("/analysis/smoothed" + query, base_url=BASE)
        self.assertEqual(response.status_code, status)
        return response.get_data(as_text=True)

    def test_the_page_says_how_many_days_and_matches_its_table(self):
        page = self.smooth(f"?first={FOOD}:{self.pet}&days=30&range=all")
        words = self.text(page)
        self.assertIn("Smoothed over 30 days", words)
        self.assertRegex(words, r"at least 15 of its 30 days have a value")
        self.assertIn("never counted as 0", words)
        self.assertIn("chart-smoothed-label", page)
        rows = re.findall(r'<tr id="(analysis-smooth-row-\d+)"', page)
        self.assertGreater(len(rows), 20)
        for row in rows[:3] + rows[-3:]:
            self.assertIn(f'href="#{row}"', page)  # a dot goes to its row

    def test_too_few_days_say_so_and_draw_no_line(self):
        page = self.smooth(f"?first={WEIGHT}:{self.pet}&days=30&range=all")
        self.assertIn("Not enough days to draw a line smoothed over 30 days yet", self.text(page))
        self.assertNotIn("<svg", page.split("<main", 1)[1])

    def test_an_unlisted_window_falls_back_to_seven_days(self):
        self.assertIn("Smoothed over 7 days", self.text(self.smooth(f"?first={WEIGHT}:{self.pet}&days=5&range=all")))

    def test_only_measures_compare_offers_are_chosen(self):
        page = self.smooth("")
        offered = {m.key for m in analysis.measures(self.registry)}
        values = set(re.findall(r'<option value="(bars\.[^":]+|dots\.[^":]+):', page))
        self.assertIn(FOOD, values)
        self.assertTrue(values <= offered)
        self.assertNotIn("dots.vehicle_running__odometer", values)
        self.assertIn("Choose something to look at", self.text(self.smooth("?first=money.nothing:", 400)))
        self.assertNotIn("analysis-headline", page)

    def test_linked_from_going_up_or_down(self):
        trend = self.client.get("/analysis/up-or-down", base_url=BASE).get_data(as_text=True)
        self.assertIn('<a href="/analysis/smoothed">Smoothed</a>', trend)


if __name__ == "__main__":
    unittest.main()
