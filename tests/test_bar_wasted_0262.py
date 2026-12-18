"""Tests for Stock thrown away or expired over time (decision 0262): bars may keep any of a list of choices, checked when a module loads, and each Stock item's page draws how much was thrown away or expired per week or month, with use, giving away and stocktake corrections left out."""
import test_bar_charts
from test_bar_used_0258 import MOVES, UsedTestCase


class ListedChoicesTests(test_bar_charts.TempDirTestCase):
    TABLES = test_bar_charts.DeclarationTests.TABLES
    load = test_bar_charts.DeclarationTests.load
    problems = test_bar_charts.DeclarationTests.problems
    BASE = ('[[tables.log.bars]]\nkey = "k"\ntitle = "T"\nwhen = "at"\nper = "pet"\nmeasure = "count"\n'
            'by = ["week"]\nentry = ["a", "b"]\nsubject = "pet"\n')

    def test_a_list_of_different_choices_is_kept(self):
        rule = self.load(self.BASE + 'where = { outcome = ["done", "skipped"] }\n').tables["log"].bars[0]
        self.assertEqual(rule["where"], {"outcome": ["done", "skipped"]})

    def test_a_list_of_one_a_repeat_or_an_unknown_choice_is_refused(self):
        for listed in ('["done"]', '["done", "done"]', '["done", "maybe"]', "[]"):
            text = self.problems(self.BASE + f"where = {{ outcome = {listed} }}\n")
            self.assertIn("or a list of different choices", text, listed)


class WastedTests(UsedTestCase):
    def test_an_items_page_draws_what_was_thrown_away_or_expired(self):
        self.move("2026-11-10", 1, "thrown_away")
        self.move("2026-11-17", 0.5, "expired")
        page = self.page(f"/t/stock__items/{self.rice}")
        self.assertIn(">Thrown away or expired per week in kg</h2>", page)
        month = self.words(f"/bars/{MOVES}/wasted?subject={self.rice}&by=month&unit=kg")
        self.assertIn("1.5 kg thrown away or expired, from 2 Stock outs", month)
        self.assertIn("Only Stock outs marked thrown away or expired are added up", month)

    def test_use_giving_away_and_corrections_are_not_counted(self):
        self.move("2026-11-17", 2, "expired")
        for reason in ("used", "given_away", "returned", "bought"):
            self.move("2026-11-17", 4, reason)
        month = self.words(f"/bars/{MOVES}/wasted?subject={self.rice}&by=month&unit=kg")
        self.assertIn("2 kg thrown away or expired, from 1 Stock out", month)
        self.assertNotRegex(month, r"\b(6|18) kg thrown away")
