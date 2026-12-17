"""Tests for Could they be related (decision 0224): a note near a clear shift is asked about once, each answer is kept and does what it says, Not sure returns once after a month, That doesn't make sense mutes the pair for good, Undo, and When it changed shows a Yes."""
import re
from datetime import date, timedelta
from unittest import mock

from test_chart_analysis_0215 import BASE, _Household  # first: it sets up the path
from dashboard.core import records, settings
from dashboard.web import chart_noticed

SHIFT = date(2026, 10, 21)  # 31 days before the example's today, 21/11/26
FOOD = "bars.pet_feeding__servings.food"
QUESTION = "Could they be related?"


class RelatedTests(_Household):
    def get(self, address: str = "/analysis/noticed") -> str:
        response = self.client.get(address, base_url=BASE)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def answer(self, answer: str, note: int | None = None, shift: str | None = None):
        token = re.search(r'name="_csrf" value="([^"]+)"', self.get()).group(1)
        return self.client.post("/analysis/noticed/related", base_url=BASE, data={
            "_csrf": token, "shift": shift or self.shift, "note": f"pets__chart_notes:{note or self.note}",
            "answer": answer})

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
        self.note = store.create("pets__chart_notes", {"pet": self.new_pet, "from_day": "2026-10-19",
                                                       "note": "Smaller bowl"})
        self.shift = f"{FOOD}:{self.new_pet}@{SHIFT.isoformat()}"
        self.addCleanup(self._tidy)

    def _tidy(self):
        for sql in ("DELETE FROM pet_feeding__servings WHERE pet = ?", "DELETE FROM pets__chart_notes WHERE pet = ?",
                    "DELETE FROM pets__pets WHERE id = ?"):
            self.conn.execute(sql, (self.new_pet,))
        for key in (chart_noticed.SET_ASIDE, chart_noticed.RELATED, chart_noticed.MUTED):
            self.conn.execute("DELETE FROM core__settings WHERE key = ?", (key,))
        self.conn.commit()

    def test_the_question_names_the_note_and_never_a_reason(self):
        words = self.text(self.get())
        self.assertIn(f"Your note on 19/10/26 says “Smaller bowl”. {QUESTION}", words)
        self.assertIn("That doesn't make sense stops asking whether notes in", words)
        for word in ("because", "caused", "due to", "explains"):
            self.assertNotIn(word, words)

    def test_yes_is_kept_shown_on_when_it_changed_and_not_asked_again(self):
        reply = self.answer("yes")
        self.assertEqual(reply.status_code, 303)
        self.assertIn("you said they may be related", self.text(self.get(reply.headers["Location"])))
        self.assertEqual(chart_noticed.related_yes(self.conn, self.shift), {f"pets__chart_notes:{self.note}"})
        self.assertNotIn(QUESTION, self.text(self.get()))
        change = self.text(self.get(f"/analysis/when-it-changed?first={FOOD}%3A{self.new_pet}&range=1y"))
        self.assertIn("“Smaller bowl” (you said they may be related)", change)

    def test_no_asks_about_the_next_note_and_then_nothing(self):
        second = records.Records(self.conn, self.registry).create(
            "pets__chart_notes", {"pet": self.new_pet, "from_day": "2026-10-26", "note": "Hot week"})
        self.answer("no")
        words = self.text(self.get())
        self.assertIn("“Hot week”", words)
        self.answer("no", note=second)
        words = self.text(self.get())
        self.assertNotIn(QUESTION, words)
        self.assertNotIn("Pepper", words)

    def test_not_sure_returns_once_after_a_month(self):
        self.answer("not_sure")
        self.assertNotIn(QUESTION, self.text(self.get()))
        later = date(2026, 11, 21) + timedelta(days=chart_noticed.SNOOZE)
        config = self.client.application.config
        self.addCleanup(config.__setitem__, "TODAY", config["TODAY"])
        config["TODAY"] = lambda: later
        with mock.patch.object(chart_noticed, "RECENT", 400):
            self.assertIn(QUESTION, self.text(self.get()))
            self.answer("not_sure")
            self.assertNotIn(QUESTION, self.text(self.get()))

    def test_nonsense_mutes_the_pair_for_good_and_undo_takes_it_back(self):
        reply = self.answer("nonsense")
        self.assertEqual(settings.get(self.conn, chart_noticed.MUTED), [f"{FOOD}|pets__chart_notes"])
        self.assertNotIn(QUESTION, self.text(self.get()))
        token = re.search(r'name="_csrf" value="([^"]+)"', self.get()).group(1)
        self.assertIn("data-related-undo", self.get(reply.headers["Location"]))
        undo = self.client.post("/analysis/noticed/related/undo", base_url=BASE, data={
            "_csrf": token, "shift": self.shift, "note": f"pets__chart_notes:{self.note}"})
        self.assertIn("done=undone", undo.headers["Location"])
        self.assertEqual(settings.get(self.conn, chart_noticed.MUTED), [])
        self.assertEqual(settings.get(self.conn, chart_noticed.RELATED), [])
        self.assertIn(QUESTION, self.text(self.get()))

    def test_only_the_question_on_the_page_can_be_answered(self):
        self.assertIn("done=stale", self.answer("yes", note=999999).headers["Location"])
        self.assertIn("done=stale", self.answer("maybe").headers["Location"])
        self.assertEqual(settings.get(self.conn, chart_noticed.RELATED, []), [])
