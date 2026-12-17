"""Tests for Noticed in your records on Home (decision 0225): a card only while there is a shift to ask about, its lines link to the page, it says a note will be asked about, it never gives a reason, and Arrange Home can hide it."""
import re
from datetime import date, timedelta

from test_chart_analysis_0215 import BASE, _Household  # first: it sets up the path
from dashboard.core import records, settings
from dashboard.web import chart_noticed

SHIFT = date(2026, 10, 21)  # 31 days before the example's today, 21/11/26


class HomeNoticedTests(_Household):
    def home(self) -> str:
        response = self.client.get("/", base_url=BASE)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    @staticmethod
    def words(html: str) -> str:
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).replace("&#39;", "'")

    def card(self, page: str) -> str:
        start = page.find('id="noticed"')
        return "" if start < 0 else page[start:page.index("</section>", start)]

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
        for key in (chart_noticed.SET_ASIDE, chart_noticed.RELATED, chart_noticed.MUTED, "home.layout"):
            self.conn.execute("DELETE FROM core__settings WHERE key = ?", (key,))
        self.conn.commit()

    def test_a_shift_puts_a_card_on_home_that_links_to_it(self):
        card = self.card(self.home())
        words = self.words(card)
        self.assertIn("1 shift to look at", words)
        self.assertIn("Pepper: Food put out", words)
        self.assertIn("shifted around 21/10/26", words)
        self.assertIn('href="/analysis/noticed#noticed-1"', card)
        for word in ("because", "caused", "due to"):
            self.assertNotIn(word, words)

    def test_a_note_near_it_says_it_will_be_asked_about(self):
        records.Records(self.conn, self.registry).create(
            "pets__chart_notes", {"pet": self.new_pet, "from_day": "2026-10-19", "note": "Smaller bowl"})
        self.assertIn("asks about your note", self.words(self.card(self.home())))

    def test_no_card_once_set_aside(self):
        settings.put(self.conn, chart_noticed.SET_ASIDE, [f"bars.pet_feeding__servings.food:{self.new_pet}@2026-10-21"])
        self.assertEqual(self.card(self.home()), "")

    def test_arrange_home_lists_it_with_the_other_cards(self):
        page = self.client.get("/?mode=arrange", base_url=BASE).get_data(as_text=True)
        self.assertRegex(page, r'data-card="noticed"')
