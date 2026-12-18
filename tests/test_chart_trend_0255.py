"""Tests for the direction under a chart (decision 0255): a pet's weight that tended to go down says so under its chart with a link to Going up or down, readings that only go up and down say nothing, and a record's own page never adds it."""
import re
import unittest
from datetime import timedelta

from test_chart_analysis_0215 import BASE, TODAY, WEIGHT, _Household  # first: it sets up the path
from dashboard.core import records


class ChartTrendTests(_Household):
    def weigh(self, values: list[float]) -> None:
        store = records.Records(self.conn, self.registry)
        first = TODAY - timedelta(days=len(values) * 2)
        for i, value in enumerate(values):
            store.create("pets__weigh_ins", {"pet": self.pet, "day": (first + timedelta(days=i * 2)).isoformat(),
                                             "weight": str(value), "unit": "kg"})
        self.addCleanup(lambda: (self.conn.execute("DELETE FROM pets__weigh_ins WHERE day >= ?",
                                                   (first.isoformat(),)), self.conn.commit()))

    def chart(self, query: str) -> str:
        response = self.client.get(f"/charts/pets__weigh_ins?subject={self.pet}{query}", base_url=BASE)
        self.assertEqual(response.status_code, 200)
        return self.text(response.get_data(as_text=True))

    def test_a_steady_fall_is_said_under_the_chart(self):
        self.weigh([round(6 - 0.02 * i + (0.05 if i % 2 else -0.05), 2) for i in range(40)])
        words = self.chart("&range=3m")
        self.assertRegex(words, r"Across the \d+ days with a reading here, it tended to go down: about [\d.]+ kg a "
                                r"month, from about [\d.]+ kg to about [\d.]+ kg along the trend line\. See Going up "
                                r"or down")
        page = self.client.get(f"/charts/pets__weigh_ins?subject={self.pet}&range=3m",
                               base_url=BASE).get_data(as_text=True)
        self.assertIn(f'href="/analysis/up-or-down?first={WEIGHT}%3A{self.pet}&amp;range=3m"', page)
        for word in ("because", "caused", "will carry on"):
            self.assertNotIn(word, words.split("Across the")[1].split("See Going up or down")[0])

    def test_up_and_down_says_nothing(self):
        self.weigh([5.0, 5.2, 4.9, 5.1] * 10)
        self.assertNotIn("tended to go", self.chart("&range=3m"))

    def test_too_few_readings_say_nothing(self):
        self.weigh([6 - 0.05 * i for i in range(10)])
        self.assertNotIn("tended to go", self.chart("&range=3m"))

    def test_a_record_page_never_adds_it(self):
        self.weigh([round(6 - 0.02 * i, 2) for i in range(40)])
        page = self.client.get(f"/t/pets__pets/{self.pet}", base_url=BASE).get_data(as_text=True)
        self.assertIsNone(re.search(r"tended to go", page))


if __name__ == "__main__":
    unittest.main()
