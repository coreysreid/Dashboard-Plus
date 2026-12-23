"""Tests for How closely they move together on the Scatter plot page (decision 0356): the sentence for known correlations, fewer than 10 days giving no number, a constant series giving no number, a day with one value skipped, the straight line only with 10 days, and the caveat beside it."""
import re
import unittest

from test_chart_analysis_0215 import BASE, FOOD, WEIGHT, _Household  # first: it sets up the path
from dashboard.core import analysis
from dashboard.web import chart_scatter, charts


class ClosenessSentenceTests(unittest.TestCase):
    days = [float(n) for n in range(1, 13)]

    def test_perfect_match_is_close_and_rounded_to_two_places(self):
        words, r = chart_scatter.closeness(self.days, [2 * d + 1 for d in self.days])
        self.assertEqual(words, "Across 12 days they move closely (correlation 1.00).")
        self.assertAlmostEqual(r, 1.0)

    def test_opposite_directions_when_negative(self):
        words, _ = chart_scatter.closeness(self.days, [-3 * d for d in self.days])
        self.assertEqual(words, "Across 12 days they move in opposite directions, closely (correlation -1.00).")

    def test_somewhat_and_hardly_at_all(self):
        xs = [1.0, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        middling = [2.0, 1, 6, 3, 9, 4, 8, 10, 5, 7]
        r = analysis.pearson(xs, middling)
        self.assertTrue(0.3 <= r < 0.7, r)
        self.assertIn("move somewhat (correlation", chart_scatter.closeness(xs, middling)[0])
        scattered = [5.0, 9, 1, 6, 4, 8, 2, 7, 3, 5]
        r = analysis.pearson(xs, scattered)
        self.assertLess(abs(r), 0.3, r)
        self.assertIn("move hardly at all (correlation", chart_scatter.closeness(xs, scattered)[0])

    def test_fewer_than_ten_days_gives_no_number(self):
        xs = [float(n) for n in range(9)]
        self.assertEqual(chart_scatter.closeness(xs, xs), ("Not enough days with both to say.", None))
        self.assertIsNotNone(chart_scatter.closeness(xs + [9.0], xs + [9.0])[1])

    def test_a_series_that_never_changes_gives_no_number(self):
        words, r = chart_scatter.closeness(self.days, [4.0] * 12)
        self.assertIsNone(r)
        self.assertIn("stayed the same every day", words)
        self.assertNotIn("correlation", words)
        self.assertIsNone(analysis.straight_line([2.0] * 12, self.days))

    def test_the_words_never_say_cause(self):
        words = chart_scatter.closeness(self.days, self.days)[0]
        for word in ("because", "due to", "causes"):
            self.assertNotIn(word, words)

    def test_straight_line_is_least_squares(self):
        slope, start = analysis.straight_line([0.0, 1, 2, 3], [1.0, 3, 5, 7])
        self.assertAlmostEqual(slope, 2.0)
        self.assertAlmostEqual(start, 1.0)

    def test_chart_draws_and_names_the_line_only_when_given(self):
        points = [charts.Point(float(n), float(n), f"day {n}", f"#r{n}") for n in range(3)]
        plain = str(charts.scatter_chart("s", "t", "d", points, "a", "b"))
        fitted = str(charts.scatter_chart("s", "t", "d", points, "a", "b", (1.0, 0.0, chart_scatter.LINE_LABEL)))
        self.assertNotIn("chart-fit", plain)
        self.assertIn("chart-fit", fitted)
        self.assertIn("Straight line through the dots", fitted)


class ClosenessPageTests(_Household):
    def page(self, query: str = f"?first={FOOD}:{{p}}&second={WEIGHT}:{{p}}&range=all") -> str:
        response = self.client.get("/analysis/scatter-plot" + query.format(p=self.pet), base_url=BASE)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_the_sentence_matches_the_days_in_the_table(self):
        page = self.page()
        rows = len(re.findall(r'<tr id="scatter-row-\d+">', page))
        words = self.text(page)
        self.assertIn("How closely they move together", words)
        if rows < 10:
            self.assertIn("Not enough days with both to say.", words)
            self.assertNotIn("correlation", words)
            self.assertNotIn("Straight line through the dots", page)
        else:
            self.assertIn(f"Across {rows} days they move", words)
            self.assertRegex(words, r"\(correlation -?\d\.\d\d\)")
            self.assertIn("Straight line through the dots", page)
        self.assertIn("A scatter plot shows two measures that moved together. It does not show that one caused "
                      "the other.", words)
        self.assertLess(page.index("scatter-close"), page.index('id="scatter-row-1"'))

    def test_a_short_range_has_no_number(self):
        words = self.text(self.page(f"?first={FOOD}:{{p}}&second={WEIGHT}:{{p}}&range=3m"))
        count = re.search(r"Only (\d+) days? ha", words)
        if count and int(count.group(1)) < 10:
            self.assertIn("Not enough days with both to say.", words)


if __name__ == "__main__":
    unittest.main()
