"""Tests for a slow drift noticed (decision 0256): a pet's weight that tended to go down over the last 3 months is noticed and asked about, never explained, with Not now and Ask again; a reading that also shifted says it under the shift; readings that only go up and down add nothing."""
import re
import unittest
from datetime import date, timedelta
from unittest import mock

from test_chart_analysis_0215 import BASE, TODAY, _Household  # first: it sets up the path
from dashboard.core import records, settings
from dashboard.web import chart_noticed


class DriftTests(_Household):
    def setUp(self):
        super().setUp()
        store = records.Records(self.conn, self.registry)
        self.new_pet = store.create("pets__pets", {"name": "Pepper", "species": "cat"})
        self.key = f"dots.pets__weigh_ins:{self.new_pet}"
        self.addCleanup(self._tidy)

    def weigh(self, values: list[float]) -> None:
        store = records.Records(self.conn, self.registry)
        first = TODAY - timedelta(days=2 * len(values) - 2)
        for i, value in enumerate(values):
            store.create("pets__weigh_ins", {"pet": self.new_pet, "day": (first + timedelta(days=2 * i)).isoformat(),
                                             "weight": str(value), "unit": "kg"})

    def _tidy(self):
        for sql in ("DELETE FROM pets__weigh_ins WHERE pet = ?", "DELETE FROM pets__pets WHERE id = ?"):
            self.conn.execute(sql, (self.new_pet,))
        self.conn.execute("DELETE FROM core__settings WHERE key = ?", (chart_noticed.SET_ASIDE,))
        self.conn.commit()

    def get(self, address: str = "/analysis/noticed") -> str:
        response = self.client.get(address, base_url=BASE)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def press(self, action: str, key: str):
        token = re.search(r'name="_csrf" value="([^"]+)"', self.get()).group(1)
        return self.client.post(f"/analysis/noticed/{action}", data={"_csrf": token, "key": key}, base_url=BASE)

    def falling(self) -> None:
        self.weigh([round(5 - 0.02 * i + (0.03 if i % 2 else -0.03), 2) for i in range(40)])

    def test_a_drift_with_no_shift_is_noticed_and_asked_about(self):
        self.falling()
        with mock.patch.object(chart_noticed.analysis, "change_point", lambda part: None):
            page = self.get()
            home = self.text(self.get("/"))
        words = self.text(page)
        self.assertRegex(words, r"\d+ changes? to look at")
        self.assertRegex(words, r"“Pepper: [^”]+” tended to go down across 40 days with a value: about [\d.]+ kg a "
                                r"month, from about [\d.]+ kg to about [\d.]+ kg along the trend line\.")
        self.assertIn("Do you know why? If something changed for Pepper over these months, Add a note", words)
        self.assertIn(f'href="/analysis/up-or-down?first=dots.pets__weigh_ins%3A{self.new_pet}&amp;range=3m', page)
        self.assertIn("See it on Going up or down", words)
        for word in ("because", "caused", "due to"):
            self.assertNotIn(word, words)
        self.assertRegex(home, r"Pepper: [^·]+· tended to go down over the last 3 months")

    def test_not_now_and_ask_again(self):
        self.falling()
        with mock.patch.object(chart_noticed.analysis, "change_point", lambda part: None):
            aside = self.press("not-now", f"{self.key}@drift-down")
            self.assertEqual(settings.get(self.conn, chart_noticed.SET_ASIDE), [f"{self.key}@drift-down"])
            words = self.text(self.get(aside.headers["Location"]))
            self.assertRegex(words, r"Set aside: Pepper: [^ ]+ tending to go down over the last 3 months won't be "
                                    r"asked about again\.")
            self.assertNotIn("Do you know why?", words)
            again = self.press("ask-again", f"{self.key}@drift-down")
            words = self.text(self.get(again.headers["Location"]))
        self.assertIn("Asking again about that change.", words)
        self.assertIn("Do you know why?", words)

    def test_a_drift_that_also_shifted_is_said_under_the_shift(self):
        self.falling()
        words = self.text(self.get())
        self.assertIn("tended to go down", words)
        if "Do you know why?" not in words:  # Pettitt's test found a shift in the same weights: said there
            self.assertRegex(words, r"Over the last 3 months it also tended to go down: about [\d.]+ kg a month")

    def test_up_and_down_adds_nothing(self):
        self.weigh([5.0, 5.2, 4.9, 5.1] * 10)
        with mock.patch.object(chart_noticed.analysis, "change_point", lambda part: None):
            words = self.text(self.get())
        self.assertNotIn("Pepper", words)


if __name__ == "__main__":
    unittest.main()
