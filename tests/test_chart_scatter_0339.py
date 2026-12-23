"""Tests for the Scatter plot page (decision 0339): the two choices, one dot and one table row for each day with both, the count and the caveat in words, nothing private offered, and no correlation number."""
import re
import unittest
from datetime import date

from test_chart_analysis_0215 import BASE, BINS, FOOD, TODAY, WEIGHT, _Household  # first: it sets up the path
from dashboard.core import analysis


class ScatterPageTests(_Household):
    def scatter(self, query: str, status: int = 200) -> str:
        response = self.client.get("/analysis/scatter-plot" + query, base_url=BASE)
        self.assertEqual(response.status_code, status)
        return response.get_data(as_text=True)

    def test_linked_from_analysis_and_empty_until_two_are_chosen(self):
        self.assertIn('<a href="/analysis/scatter-plot">Scatter plot</a>', self.page(""))
        words = self.text(self.scatter(""))
        self.assertIn("Show scatter plot", self.scatter(""))
        self.assertNotIn("have both", words)
        self.assertNotIn("have both", self.text(self.scatter(f"?first={FOOD}:{self.pet}")))

    def test_each_day_with_both_is_a_dot_and_a_row(self):
        page = self.scatter(f"?first={FOOD}:{self.pet}&second={WEIGHT}:{self.pet}&range=all")
        words = self.text(page)
        rows = re.findall(r'<tr id="(scatter-row-\d+)">', page)
        self.assertGreater(len(rows), 1)
        marks = re.findall(r'<a href="#(scatter-row-\d+)" class="chart-mark"', page)
        self.assertEqual(marks, rows)
        self.assertIn(f"Only {len(rows)} days have both.", words)
        self.assertIn(f"A scatter plot with {len(rows)} dots, one for each day that has both", words)
        self.assertIn("A scatter plot shows two measures that moved together. It does not show that one caused "
                      "the other.", words)
        self.assertIn("<caption", page)
        for row in re.findall(r"<tr id=\"scatter-row-\d+\">(.*?)</tr>", page, flags=re.S):
            self.assertEqual(row.count("<td"), 3)  # equal columns: the day and one value for each measure

    def test_the_dots_are_the_days_both_measures_share(self):
        conn, start = self.conn, date(1900, 1, 1)
        first = analysis.series(conn, analysis.find(self.registry, FOOD), self.pet, start, TODAY, None, set())
        second = analysis.series(conn, analysis.find(self.registry, WEIGHT), self.pet, start, TODAY, None, set())
        shared = set(first.values) & set(second.values)
        page = self.scatter(f"?first={FOOD}:{self.pet}&second={WEIGHT}:{self.pet}&range=all")
        self.assertEqual(len(re.findall(r'<tr id="scatter-row-\d+">', page)), len(shared))

    def test_no_correlation_number_and_no_cause_in_the_words(self):
        words = self.text(self.scatter(f"?first={FOOD}:{self.pet}&second={WEIGHT}:{self.pet}&range=all"))
        for word in ("rho", "Spearman", "Pearson", "correlation coefficient", "because", "due to"):
            self.assertNotIn(word, words)

    def test_one_day_and_no_days_are_worded_plainly(self):
        from dashboard.web.chart_scatter import days_words
        self.assertEqual(days_words(1), "Only 1 day has both.")
        self.assertEqual(days_words(0), "No days have both.")
        self.assertEqual(days_words(7), "Only 7 days have both.")

    def test_same_measure_twice_or_an_unknown_one_is_asked_again(self):
        same = self.text(self.scatter(f"?first={FOOD}:{self.pet}&second={FOOD}:{self.pet}", status=400))
        self.assertIn("Choose two different measures", same)
        self.assertIn("Choose a measure for across", self.text(self.scatter("?first=nope&second=nope", status=400)))

    def test_only_what_analysis_offers_is_on_offer(self):
        page = self.scatter("")
        offered = {m.key for m in analysis.measures(self.registry)}
        values = set(re.findall(r'<option value="([^":]+):', page))
        self.assertTrue(values)
        self.assertLessEqual(values, offered)
        self.assertNotIn("vet_visits", page)

    def test_a_measure_with_no_days_in_common_draws_nothing_and_says_so(self):
        page = self.scatter(f"?first={BINS}:{self.routine}&second={WEIGHT}:{self.pet}&range=3m")
        words = self.text(page)
        self.assertRegex(words, r"(Only \d+ days? ha(s|ve) both\.|No days have both\.)")
        if "No days have both." in words:
            self.assertIn("There are no days to draw", words)
            self.assertNotIn("<svg", page.split("<main", 1)[1])


if __name__ == "__main__":
    unittest.main()
