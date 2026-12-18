"""Tests for first entries near a shift (decision 0268): a pet's first feeding of a new food is asked about like a note, its answer kept and shown on When it changed, a food seen before is never new, and the declaration's rules."""
import re
import shutil
from datetime import date, timedelta

from test_chart_analysis_0215 import BASE, ROOT, _Household  # first: it sets up the path
from support import TempDirTestCase
from dashboard.core import chart_notes, modules, records
from dashboard.web import chart_noticed

SHIFT = date(2026, 10, 21)  # 31 days before the example's today, 21/11/26
FOOD = "bars.pet_feeding__servings.food"
QUESTION = "Your records show Pepper's first feeding of “Senior biscuits” on 19/10/26. Could they be related?"


class FirstEntryTests(_Household):
    def get(self, address: str = "/analysis/noticed") -> str:
        response = self.client.get(address, base_url=BASE)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def answer(self, answer: str):
        token = re.search(r'name="_csrf" value="([^"]+)"', self.get()).group(1)
        return self.client.post("/analysis/noticed/related", base_url=BASE, data={
            "_csrf": token, "shift": self.shift, "note": f"pet_feeding__servings:{self.first}", "answer": answer})

    def setUp(self):
        super().setUp()
        store = records.Records(self.conn, self.registry)
        self.new_pet = store.create("pets__pets", {"name": "Pepper", "species": "cat"})
        day = SHIFT - timedelta(days=59)
        self.first = None
        while day < date(2026, 11, 21):
            amount = (100 if day < SHIFT else 60) + day.day % 3
            food = "Senior biscuits" if day >= SHIFT - timedelta(days=2) else "Dry food"
            if day == SHIFT - timedelta(days=4):
                food = "  dry   FOOD "  # the same food written differently is not new
            made = store.create("pet_feeding__servings", {"pet": self.new_pet, "given_at": f"{day.isoformat()}T08:00",
                                                          "food": food, "amount": str(amount), "unit": "g"})
            if food == "Senior biscuits" and self.first is None:
                self.first = made
            day += timedelta(days=1)
        self.shift = f"{FOOD}:{self.new_pet}@{SHIFT.isoformat()}"
        self.addCleanup(self._tidy)

    def _tidy(self):
        for sql in ("DELETE FROM pet_feeding__servings WHERE pet = ?", "DELETE FROM pets__pets WHERE id = ?"):
            self.conn.execute(sql, (self.new_pet,))
        for key in (chart_noticed.SET_ASIDE, chart_noticed.RELATED, chart_noticed.MUTED):
            self.conn.execute("DELETE FROM core__settings WHERE key = ?", (key,))
        self.conn.commit()

    def test_only_a_food_new_for_that_pet_is_a_first_entry(self):
        found = chart_notes.entries(self.conn, self.registry, "pets__pets", self.new_pet, "2026-08-01", "2026-11-21")
        self.assertEqual([(n.start, n.text, n.entry) for n in found],
                         [(SHIFT - timedelta(days=59), "first feeding of “Dry food”", True),
                          (SHIFT - timedelta(days=2), "first feeding of “Senior biscuits”", True)])
        later = chart_notes.entries(self.conn, self.registry, "pets__pets", self.new_pet, "2026-10-01", "2026-11-21")
        self.assertEqual([n.id for n in later], [self.first])  # a food fed before the range is never new again

    def test_the_question_names_the_entry_in_the_programs_words_and_never_a_reason(self):
        words = self.text(self.get())
        self.assertIn(QUESTION, words)
        self.assertIn("That doesn't make sense stops asking whether first entries in Food given relate to", words)
        self.assertNotIn("Do you know what happened around 21/10/26", words)
        for word in ("because", "caused", "due to", "explains"):
            self.assertNotIn(word, words)
        self.assertIn("asks about your records", self.text(self.get("/")))

    def test_yes_is_kept_and_shown_on_when_it_changed(self):
        reply = self.answer("yes")
        self.assertEqual(reply.status_code, 303)
        self.assertEqual(chart_noticed.related_yes(self.conn, self.shift), {f"pet_feeding__servings:{self.first}"})
        self.assertNotIn(QUESTION, self.text(self.get()))
        change = self.text(self.get(f"/analysis/when-it-changed?first={FOOD}%3A{self.new_pet}&range=1y"))
        self.assertIn("Your notes and first entries within a week of that day", change)
        self.assertIn("19/10/26: Pepper's first feeding of “Senior biscuits” (you said they may be related)", change)
        self.assertIn("A note or entry says what was written down, not why the level shifted.", change)
        self.assertIn("Since the change you linked to a note or entry", self.get(
            f"/analysis/days-of-the-week?first={FOOD}%3A{self.new_pet}"))

    def test_no_says_entry_in_its_notice(self):
        reply = self.answer("no")
        notice = self.text(self.get(reply.headers["Location"]))
        self.assertIn("That entry won't be asked about with this shift again.", notice)
        self.assertNotIn(QUESTION, self.text(self.get()))


class NearShiftCheckTests(TempDirTestCase):
    """The declaration's rules: what it reads, and never on a private, health or money list."""

    def problems(self, module: str, old: str, new: str) -> str:
        folder = self.tmp / "modules" / module
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(ROOT / "modules" / module, folder)
        tables = folder / "tables.toml"
        text = tables.read_text(encoding="utf-8")
        self.assertIn(old, text)
        tables.write_text(text.replace(old, new, 1), encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        return " | ".join(caught.exception.problems)

    def test_it_must_read_a_required_text_column_that_is_not_private(self):
        for first in ("notes", "kind", "nothing"):
            found = self.problems("pet_feeding", 'first = "food"', f'first = "{first}"')
            self.assertIn("'first' must name a required text column that is not private", found, first)
        found = self.problems("pet_feeding", 'entry = "first feeding of"', 'entry = ""')
        self.assertIn("'entry' must be a few words before the value", found)

    def test_a_health_list_never_has_one(self):
        found = self.problems("pets", "[tables.given]", "[tables.given.near_shift]\nper = \"treatment\"\n"
                              "when = \"given_on\"\nfirst = \"notes\"\nentry = \"first\"\n\n[tables.given]")
        self.assertIn("a private, health or money list can't be asked about beside a shift", found)
