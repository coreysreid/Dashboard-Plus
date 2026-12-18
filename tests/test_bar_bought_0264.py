"""Tests for Stock bought or added over time (decision 0264): each Stock item's page draws how much came in per week or month, in the unit saved on each Stock in, with stocktake corrections and every Stock out left out."""
from test_bar_used_0258 import MOVES, UsedTestCase


class BoughtTests(UsedTestCase):
    def test_an_items_page_draws_what_was_bought_or_added(self):
        self.move("2026-11-10", 5, "bought")
        self.move("2026-11-17", 2.5, "bought")
        page = self.page(f"/t/stock__items/{self.rice}")
        self.assertIn(">Bought or added per week in kg</h2>", page)
        month = self.words(f"/bars/{MOVES}/bought?subject={self.rice}&by=month&unit=kg")
        self.assertIn("7.5 kg bought or added, from 2 Stock ins", month)
        self.assertIn("stocktake corrections are not", month)

    def test_corrections_and_stock_outs_are_not_counted(self):
        bought = self.move("2026-11-17", 3, "bought")
        lot = self.store.get(MOVES, bought)["lot"]
        self.store.create(MOVES, {"item": self.rice, "reason": "counted_more", "amount": 4, "happened_on": "2026-11-17",
                                  "lot": lot})
        for reason in ("used", "expired", "returned"):
            self.move("2026-11-17", 4, reason)
        month = self.words(f"/bars/{MOVES}/bought?subject={self.rice}&by=month&unit=kg")
        self.assertIn("3 kg bought or added, from 1 Stock in", month)
        self.assertNotRegex(month, r"\b(7|19) kg bought")
