"""Tests for what the household said shown on its charts (decision 0228): a Yes shows under the note on the record's weight chart and in the note's mark, with a link to When it changed; Take back keeps it as a No that is never asked again, Undo the same day puts the Yes back, a later day says nothing; and the back address stays on this program."""
import re
from datetime import date, timedelta

import test_chart_related_0224 as related  # first: it sets up the path; imported whole so its tests run once
from test_chart_analysis_0215 import BASE
from dashboard.core import records
from dashboard.web import chart_noticed

SAID = "You said this may be related to a change in food put out around 21/10/26."


class ShownTests(related.RelatedTests):
    def setUp(self):
        super().setUp()
        store = records.Records(self.conn, self.registry)
        for day, weight in (("2026-09-20", "4.1"), ("2026-10-18", "4.2"), ("2026-11-15", "4.0")):
            store.create("pets__weigh_ins", {"pet": self.new_pet, "day": day, "weight": weight})
        self.addCleanup(self.conn.execute, "DELETE FROM pets__weigh_ins WHERE pet = ?", (self.new_pet,))
        self.page = f"/t/pets__pets/{self.new_pet}"

    def press(self, what: str, back: str | None = None, shift: str | None = None):
        page = self.get(self.page)
        token = re.search(r'name="_csrf" value="([^"]+)"', page).group(1)
        return self.client.post(f"/analysis/related/{what}", base_url=BASE, data={
            "_csrf": token, "shift": shift or self.shift, "note": f"pets__chart_notes:{self.note}",
            "back": self.page if back is None else back, "anchor": "pet-weight-note-1"})

    def test_a_yes_shows_under_the_note_and_in_its_mark_with_a_link(self):
        self.assertNotIn("You said this may be related", self.text(self.get(self.page)))
        self.answer("yes")
        page = self.get(self.page)
        words = self.text(page)
        self.assertIn(f"“Smaller bowl” · Open {SAID} See when it changed · Take back".replace("“", "").replace("”", ""),
                      words.replace("“", "").replace("”", ""))
        self.assertIn("/analysis/when-it-changed?first=" + FOOD_ESC(self.new_pet), page)
        self.assertIn("You said it may be related to a change in food put out around 21/10/26.", page)  # the mark
        self.assertIn("A note says what you wrote down, not why a reading changed.", words)
        for word in ("because", "caused", "due to", "explains"):
            self.assertNotIn(word, words)

    def test_take_back_keeps_a_no_undo_puts_the_yes_back_and_a_later_day_says_nothing(self):
        self.answer("yes")
        reply = self.press("take-back")
        self.assertEqual((reply.status_code, reply.headers["Location"]), (303, f"{self.page}#pet-weight-note-1"))
        words = self.text(self.get(self.page))
        self.assertNotIn(SAID, words)
        self.assertIn("You took back that this may be related to a change in food put out around 21/10/26. Undo",
                      words)
        self.assertEqual(chart_noticed.related_yes(self.conn, self.shift), set())
        self.assertNotIn(related.QUESTION, self.text(self.get()))  # kept as their No: never asked again
        self.press("put-back")
        self.assertIn(SAID, self.text(self.get(self.page)))
        self.assertEqual(chart_noticed.related_yes(self.conn, self.shift), {f"pets__chart_notes:{self.note}"})
        self.press("take-back")
        later = date(2026, 11, 21) + timedelta(days=1)
        config = self.client.application.config
        self.addCleanup(config.__setitem__, "TODAY", config["TODAY"])
        config["TODAY"] = lambda: later
        words = self.text(self.get(self.page))
        self.assertNotIn("You took back", words)
        self.assertNotIn(SAID, words)

    def test_only_a_standing_yes_can_be_taken_back_and_undo_only_undoes_a_take_back(self):
        self.press("take-back")  # no Yes yet
        self.assertEqual(chart_noticed.said_related(self.conn), {})
        self.answer("no")
        self.press("put-back")  # the newest answer is a No from the question, not a take back
        self.assertEqual(chart_noticed.related_yes(self.conn, self.shift), set())
        self.press("take-back", shift=f"{FOOD}:{self.new_pet}@2026-01-01")
        self.assertEqual(chart_noticed.said_related(self.conn), {})

    def test_the_back_address_stays_on_this_program(self):
        self.answer("yes")
        for back, lands in (("https://example.com/x", "/#pet-weight-note-1"),
                            ("//example.com", "/#pet-weight-note-1"),
                            ("/\\example.com", "/#pet-weight-note-1"),
                            (f"{self.page}?range=all", f"{self.page}?range=all#pet-weight-note-1")):
            reply = self.press("take-back", back=back)
            self.assertEqual(reply.headers["Location"], lands)
            self.press("put-back")


FOOD = "bars.pet_feeding__servings.food"


def FOOD_ESC(pet: int) -> str:
    return f"{FOOD}%3A{pet}"


for _name in [n for n in dir(related.RelatedTests) if n.startswith("test_")]:
    setattr(ShownTests, _name, None)  # the questions' own tests run once, in test_chart_related_0224
