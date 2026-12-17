"""Tests for Noticed in your records (decision 0221): a clear recent shift is asked about with the real numbers and never a reason, old shifts are not, a note near one is asked about instead (decision 0224), the count checked is said, and Not now, Ask again and Undo."""
import re
import unittest
from datetime import date, timedelta

from test_chart_analysis_0215 import BASE, _Household  # first: it sets up the path
from dashboard.core import records, settings
from dashboard.web import chart_noticed

SHIFT = date(2026, 10, 21)  # 31 days before the example's today, 21/11/26


class NoticedTests(_Household):
    def get(self, address: str = "/analysis/noticed") -> str:
        response = self.client.get(address, base_url=BASE)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def press(self, action: str, key: str):
        token = re.search(r'name="_csrf" value="([^"]+)"', self.get()).group(1)
        return self.client.post(f"/analysis/noticed/{action}", data={"_csrf": token, "key": key}, base_url=BASE)

    def setUp(self):
        super().setUp()
        store = records.Records(self.conn, self.registry)
        self.new_pet = store.create("pets__pets", {"name": "Pepper", "species": "cat"})
        day = SHIFT - timedelta(days=59)
        while day < date(2026, 11, 21):
            amount = (100 if day < SHIFT else 60) + day.day % 3
            store.create("pet_feeding__servings", {"pet": self.new_pet, "given_at": f"{day.isoformat()}T08:00",
                                                   "food": "Dry food", "amount": str(amount), "unit": "g"})
            day += timedelta(days=1)
        self.addCleanup(self._tidy)

    def _tidy(self):
        for sql in ("DELETE FROM pet_feeding__servings WHERE pet = ?", "DELETE FROM pets__chart_notes WHERE pet = ?",
                    "DELETE FROM pets__pets WHERE id = ?"):
            self.conn.execute(sql, (self.new_pet,))
        for key in (chart_noticed.SET_ASIDE, chart_noticed.RELATED, chart_noticed.MUTED):
            self.conn.execute("DELETE FROM core__settings WHERE key = ?", (key,))
        self.conn.commit()

    def test_a_clear_recent_shift_is_asked_about_with_its_numbers(self):
        page = self.get()
        words = self.text(page)
        self.assertRegex(words, r"\d+ shifts? to look at, from \d+ things checked over the last year\.")
        self.assertRegex(words, r"“Pepper: Food put out” shifted down around 21 October 2026: a middle value of "
                                r"101 g over \d+ days before, and 61 g over 31 days from then\.")
        self.assertIn("Do you know what happened around 21/10/26?", words)
        self.assertIn(f'href="/t/pets__chart_notes/new?pet={self.new_pet}&amp;from_day=2026-10-21"', page)
        self.assertIn("/analysis/when-it-changed?first=bars.pet_feeding__servings.food%3A", page)
        self.assertRegex(words, r"allowing for checking all \d+")
        for word in ("because", "caused", "due to"):
            self.assertNotIn(word, words)
        # The example household's own food shift is in 2025: too old to be asked about.
        self.assertEqual(words.count("shifted"), 1)

    def test_a_note_near_the_shift_is_asked_about_instead(self):
        records.Records(self.conn, self.registry).create(
            "pets__chart_notes", {"pet": self.new_pet, "from_day": "2026-10-19", "note": "Smaller bowl"})
        words = self.text(self.get())
        self.assertIn("Your note on 19/10/26 says “Smaller bowl”. Could they be related?", words)
        self.assertNotIn("Do you know what happened", words)

    def test_not_now_ask_again_and_undo(self):
        key = f"bars.pet_feeding__servings.food:{self.new_pet}@2026-10-21"
        aside = self.press("not-now", key)
        self.assertEqual(aside.status_code, 303)
        self.assertEqual(settings.get(self.conn, chart_noticed.SET_ASIDE), [key])
        words = self.text(self.get(aside.headers["Location"]))
        self.assertIn("Set aside: Pepper: Food put out around 21/10/26 won't be asked about again.", words)
        self.assertIn("You set these aside", words)
        self.assertIn("data-noticed-undo", self.get(aside.headers["Location"]))
        self.assertNotIn("shifted down", words)
        again = self.press("ask-again", key)
        self.assertEqual(settings.get(self.conn, chart_noticed.SET_ASIDE), [])
        self.assertIn("shifted down", self.text(self.get(again.headers["Location"])))

    def test_only_a_shift_on_the_page_can_be_set_aside(self):
        stale = self.press("not-now", "bars.pet_feeding__servings.food:999@2026-10-21")
        self.assertIn("done=stale", stale.headers["Location"])
        self.assertIsNone(settings.get(self.conn, chart_noticed.SET_ASIDE))
        self.assertIn("Nothing was saved", self.text(self.get(stale.headers["Location"])))

    def test_home_and_when_it_changed_link_here(self):
        self.assertIn('<a href="/analysis/noticed">Noticed in your records</a>', self.get("/"))
        self.assertIn('<a href="/analysis/noticed">Noticed in your records</a>', self.get("/analysis/when-it-changed"))


if __name__ == "__main__":
    unittest.main()
