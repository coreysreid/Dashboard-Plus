"""Tests for leaving a note's days out of Analysis (decision 0218): the declaration's check, the days skipped and never filled with 0, the words on Compare two measures and Days of the week, and the mark in the list under a chart."""
from datetime import date, timedelta

from test_chart_analysis_0215 import BASE, FOOD, WEIGHT, _Household  # first: it sets up the path
from test_chart_notes_0214 import DeclarationTests
from dashboard.core import analysis, chart_notes, outcomes, records

KENNEL = (date(2026, 10, 5), date(2026, 10, 11))


class LeaveOutDeclarationTests(DeclarationTests):
    TABLES = DeclarationTests.TABLES + 'columns.skip = { type = "boolean", default = false }\n' \
                                       'columns.always = { type = "boolean", default = true }\n'
    DECLARE = 'suggestions = false\nchart_note = { per = "animal", from = "from_day", to = "to_day", note = "note"'

    def test_a_yes_no_column_that_starts_as_no_is_kept(self):
        module = self.load(self.DECLARE + ', leave_out = "skip" }\n')
        self.assertEqual(module.tables["notes"].chart_note["leave_out"], "skip")

    def test_anything_else_is_refused(self):
        for column in ("note", "always", "missing"):
            with self.subTest(column=column):
                with self.assertRaises(Exception) as caught:
                    self.load(self.DECLARE + f', leave_out = "{column}" }}\n')
                self.assertIn("'leave_out' must name a yes/no column that starts as no", str(caught.exception))


class LeaveOutTests(_Household):
    def setUp(self):
        super().setUp()
        self.store = records.Records(self.conn, self.registry)
        self.food = analysis.find(self.registry, FOOD)
        self.addCleanup(self._forget)  # the household is loaded once for the class, so each test's notes go

    def _forget(self):
        self.conn.execute("DELETE FROM pets__chart_notes")
        self.conn.commit()

    def note(self, leave_out: bool, text: str = "At the kennel") -> int:
        return self.store.create("pets__chart_notes", {"pet": self.pet, "from_day": KENNEL[0].isoformat(),
                                                        "to_day": KENNEL[1].isoformat(), "note": text,
                                                        "leave_out": leave_out})

    def test_only_a_note_that_asks_leaves_its_days_out(self):
        self.note(False, "New food")
        found, days = analysis.skipped_notes(self.conn, self.registry, self.food, self.pet, date(2026, 9, 1),
                                             date(2026, 11, 21))
        self.assertEqual((found, days), ([], set()))
        self.note(True)
        found, days = analysis.skipped_notes(self.conn, self.registry, self.food, self.pet, date(2026, 9, 1),
                                             date(2026, 11, 21))
        self.assertEqual([n.text for n in found], ["At the kennel"])
        self.assertEqual(days, {KENNEL[0] + timedelta(days=i) for i in range(7)})
        self.assertTrue(chart_notes.notes(self.conn, self.registry, "pets__pets", self.pet)[-1].leave_out)

    def test_the_days_are_skipped_and_never_filled_with_zero(self):
        start, end = date(2026, 9, 1), date(2026, 11, 21)
        whole = analysis.series(self.conn, self.food, self.pet, start, end)
        days = {KENNEL[0] + timedelta(days=i) for i in range(7)}
        had = len(days & set(whole.values))
        less = analysis.series(self.conn, self.food, self.pet, start, end, skip=days)
        self.assertEqual(less.skipped, had)
        self.assertFalse(days & set(less.values))
        said = {"since": start.isoformat(), "through": end.isoformat()}
        filled = analysis.series(self.conn, self.food, self.pet, start, end, said, days)
        self.assertFalse(days & set(filled.values))  # never a 0 on a day the household left out
        self.assertEqual(filled.zero_days, (end - start).days + 1 - len(days) - len(set(whole.values) - days))

    def test_both_analysis_pages_say_which_days_were_left_out(self):
        self.note(True)
        words = self.text(self.page(f"?first={FOOD}:{self.pet}&second={WEIGHT}:{self.pet}&range=all"))
        self.assertRegex(words, r"Left out: 05/10/26 to 11/10/26, as you asked in \w+'s note “At the kennel”\.")
        self.assertEqual(words.count("At the kennel"), 1)  # one note about both measures is listed once
        week = self.client.get(f"/analysis/days-of-the-week?first={FOOD}:{self.pet}&range=all", base_url=BASE)
        self.assertRegex(self.text(week.get_data(as_text=True)), r"Left out: 05/10/26 to 11/10/26, as you asked "
                                                                 r"in \w+'s note “At the kennel”\.")

    def test_the_list_under_a_chart_marks_the_note(self):
        self.note(True)
        self.note(False, "New food")
        page = self.client.get(f"/charts/pets__weigh_ins?subject={self.pet}&from=01/09/2026&to=21/11/2026",
                               base_url=BASE).get_data(as_text=True)
        notes = page[page.index('class="chart-notes"'):page.index("</ol>", page.index('class="chart-notes"'))]
        kennel = notes[notes.index("At the kennel"):notes.index("</li>", notes.index("At the kennel"))]
        new_food = notes[notes.index("New food"):notes.index("</li>", notes.index("New food"))]
        self.assertIn("left out of Compare two measures and Days of the week, as you asked", kennel)
        self.assertNotIn("left out of", new_food)

    def test_the_form_offers_the_box(self):
        form = self.client.get(f"/t/pets__chart_notes/new?pet={self.pet}", base_url=BASE).get_data(as_text=True)
        self.assertIn("Leave these days out of Analysis", form)


del DeclarationTests  # its tests run in their own file


if __name__ == "__main__":
    import unittest
    unittest.main()
