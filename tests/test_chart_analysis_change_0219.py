"""Tests for When it changed (decision 0219): Pettitt's test for one shift, a week on each side before a shift is named, the page's words and months, notes near the shift listed without a reason, and "every entry is in" coming back to this page."""
import re
import unittest
from datetime import date, timedelta

from test_chart_analysis_0215 import BASE, BINS, FOOD, WEIGHT, _Household  # first: it sets up the path
from dashboard.core import analysis, records

START = date(2026, 3, 1)


def _days(values: list[float]) -> analysis.Series:
    return analysis.Series(values={START + timedelta(days=i): v for i, v in enumerate(values)}, unit="g")


class ArithmeticTests(unittest.TestCase):
    def test_a_clean_step_is_found_on_its_first_day(self):
        found = analysis.change_point(_days([10, 11] * 10 + [15, 16] * 10))
        self.assertEqual(found.day, START + timedelta(days=20))
        self.assertTrue(found.clear and found.up)
        self.assertLess(found.p, 0.001)

    def test_pettitt_matches_its_formula(self):
        # Ranks 1..6 rising: U at k = 3 is 2 x (1 + 2 + 3) - 3 x 7 = -9, so K = 9 and p = 2 exp(-6 x 81 / (216 + 36)).
        k, p = analysis.pettitt([1, 2, 3, 4, 5, 6])
        self.assertEqual(k, 3)
        self.assertAlmostEqual(p, min(1.0, 2 * 2.718281828459045 ** (-486 / 252)), places=9)

    def test_no_shift_and_nothing_that_changes(self):
        self.assertFalse(analysis.change_point(_days([10, 12, 11, 13] * 10)).clear)
        self.assertIsNone(analysis.change_point(_days([4] * 30)))
        self.assertIsNone(analysis.change_point(_days([1, 2] * 9)))  # 18 days: below the minimum

    def test_a_shift_at_the_edge_is_never_named(self):
        found = analysis.change_point(_days([10, 11] * 15 + [40] * 3))
        self.assertLess(len(found.after), analysis.CHANGE_SIDE_MINIMUM)
        self.assertFalse(found.clear)


class PageTests(_Household):
    def change(self, query: str, status: int = 200) -> str:
        response = self.client.get("/analysis/when-it-changed" + query, base_url=BASE)
        self.assertEqual(response.status_code, status)
        return response.get_data(as_text=True)

    def test_the_other_analysis_pages_link_here(self):
        self.assertIn('<a href="/analysis/when-it-changed">When it changed</a>', self.page(""))
        week = self.client.get("/analysis/days-of-the-week", base_url=BASE).get_data(as_text=True)
        self.assertIn('<a href="/analysis/when-it-changed">When it changed</a>', week)
        self.assertNotIn("analysis-headline", self.change(""))

    def test_a_shift_is_named_with_its_day_and_the_middle_value_each_side(self):
        page = self.change(f"?first={FOOD}:{self.pet}&range=all")
        words = self.text(page)
        self.assertRegex(words, r"“[^”]*Food put out” shifted (up|down) around \d+ \w+ \d{4}: a middle value of "
                                r"[\d.]+ g over \d+ days before, and [\d.]+ g over \d+ days from then\.")
        self.assertIn("It can't say why", words)
        for word in ("because", "caused", "due to"):
            self.assertNotIn(word, words.split("It can't say why")[0])
        marks = re.findall(r'<a href="#(analysis-change-\d{4}-\d{2})" class="chart-mark"', page)
        self.assertGreater(len(marks), 12)
        for anchor in marks:
            self.assertIn(f'<tr id="{anchor}">', page)
        self.assertEqual(words.count("(the shift was found in this month)"), 1)

    def test_too_few_days_and_no_clear_shift(self):
        words = self.text(self.change(f"?first={WEIGHT}:{self.pet}&range=3m"))
        self.assertRegex(words, r"Not enough days to look for a shift yet: \d+ days? (has|have) a value\. At least 20 "
                                r"are needed, so \d+ more\.")
        self.assertNotIn('class="chart-mark"', self.change(f"?first={WEIGHT}:{self.pet}&range=3m"))
        self.assertIn("No clear shift in", self.text(self.change(f"?first={FOOD}:{self.pet}&range=3m")))
        self.assertIn("Nothing to compare yet", self.text(self.change(f"?first={BINS}:{self.routine}&range=all")))
        self.assertIn("Choose something to look at", self.text(self.change("?first=nope", status=400)))

    def test_a_note_near_the_shift_is_listed_without_a_reason(self):
        found = self._shift()
        store = records.Records(self.conn, self.registry)
        store.create("pets__chart_notes", {"pet": self.pet, "from_day": (found.day - timedelta(days=2)).isoformat(),
                                           "note": "Started the new food"})
        store.create("pets__chart_notes", {"pet": self.pet, "from_day": (found.day - timedelta(days=60)).isoformat(),
                                           "note": "Long ago"})
        self.addCleanup(lambda: (self.conn.execute("DELETE FROM pets__chart_notes"), self.conn.commit()))
        words = self.text(self.change(f"?first={FOOD}:{self.pet}&range=all"))
        near = words.split("Your notes within a week of that day")[1]
        self.assertIn("“Started the new food”", near)
        self.assertIn("A note says what you wrote down, not why the level shifted.", near)
        self.assertNotIn("Long ago", words)

    def _shift(self) -> analysis.Change:
        food = analysis.find(self.registry, FOOD)
        return analysis.change_point(analysis.series(self.conn, food, self.pet, date(1900, 1, 1), date(2026, 11, 21)))

    def test_every_entry_is_in_comes_back_here(self):
        query = f"?first={BINS}:{self.routine}&range=1y"
        token = re.search(r'name="_csrf" value="([^"]+)"', self.change(query)).group(1)
        form = {"_csrf": token, "look": "change", "first": f"{BINS}:{self.routine}", "range": "1y", "which": "first"}
        said = self.client.post("/analysis/say", data={**form, "since": "01/06/2026", "through": "31/10/2026"},
                                base_url=BASE)
        self.assertTrue(said.headers["Location"].startswith("/analysis/when-it-changed?"))
        self.addCleanup(lambda: (self.conn.execute("DELETE FROM core__complete_through"), self.conn.commit()))
        bad = self.client.post("/analysis/say", data={**form, "since": "31/10/2026", "through": "01/06/2026"},
                               base_url=BASE)
        self.assertEqual(bad.status_code, 400)
        self.assertIn('<h1 id="top">When it changed</h1>', bad.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
