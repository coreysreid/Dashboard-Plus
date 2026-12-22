"""Tests for On order follow-ups (decisions 0343 to 0345): Received can carry a use-by date and a private price into its Stock in, a forecast line counts only orders with a day that are not late, and a receipt for goods still on order offers Received instead."""
import re

from test_stock_on_order_0324 import (BASE, ITEMS, MOVES, ORDERS, SENTINEL, TODAY, OrderCase, words)
from dashboard.core import actions, settings


class ReceivedCarriesTests(OrderCase):
    def test_use_by_and_price_go_onto_the_stock_in_and_its_batch(self):
        order = self.order()
        result = self.receive(order, expires="2028-01-31",
                              price={"price": "4.50", "price_basis": "total", "currency": "AUD"})
        move = self.store.get(MOVES, result["added"])
        self.assertEqual((move["expires"], move["price"], move["paid_total"], move["currency"]),
                         ("2028-01-31", 450, 450, "AUD"))
        lot = self.store.get("stock__lots", move["lot"])
        self.assertEqual(lot["expires"], "2028-01-31")
        self.assertEqual(self.quantity(), 10)
        self.assertNotIn("4.50", result["words"])

    def test_both_are_optional_and_left_blank_save_nothing_extra(self):
        result = self.receive(self.order())
        move = self.store.get(MOVES, result["added"])
        self.assertEqual((move["expires"], move["price"], move["paid_total"]), (None, None, None))

    def test_a_price_that_does_not_say_what_it_means_saves_nothing(self):
        order = self.order()
        with self.assertRaises(Exception) as caught:
            self.receive(order, price={"price": "4.50"})
        self.assertIn("price_basis", caught.exception.problems)
        self.assertEqual(self.store.get(ORDERS, order)["status"], "ordered")
        self.assertEqual(self.quantity(), 4)

    def test_the_form_asks_and_the_price_never_shows_on_the_order_page_or_notice(self):
        order = self.order()
        client = self.client()
        form = self.page(client, f"/t/{ORDERS}/{order}/received")
        self.assertIn("Use by (optional)", words(form))
        self.assertIn("What you paid (optional)", words(form))
        seen = actions.revision(self.store, self.registry[ORDERS], order)
        response = self.post(client, f"/t/{ORDERS}/{order}/received", operation=actions.new_operation(),
                             revision=str(seen), amount="6", day="21/03/27", expires="31/01/28", price=SENTINEL,
                             price_basis="total", currency="AUD")
        self.assertEqual(response.status_code, 302)
        page = self.page(client, response.headers["Location"].replace(BASE, ""))
        self.assertNotIn(SENTINEL, page)
        move = self.store.get(MOVES, self.store.get(ORDERS, order)["stock_in"])
        self.assertEqual((move["expires"], move["paid_total"]), ("2028-01-31", 87654))

    def test_a_use_by_date_typed_wrongly_is_asked_again_with_nothing_saved(self):
        order = self.order()
        client = self.client()
        seen = actions.revision(self.store, self.registry[ORDERS], order)
        response = self.post(client, f"/t/{ORDERS}/{order}/received", operation=actions.new_operation(),
                             revision=str(seen), amount="6", day="21/03/27", expires="soon")
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.store.get(ORDERS, order)["status"], "ordered")


class ForecastTests(OrderCase):
    def setUp(self):
        super().setUp()
        settings.put(self.conn, "household.people", 2)  # 2 people at 3 litres a day: 6 litres a day (decision 0035)
        self.water = self.store.create(ITEMS, {"name": "Tank water", "category": "water", "drinking": True,
                                               "unit": "litres", "quantity": 60})

    def line(self, item=None):
        page = self.page(self.client(), f"/t/{ITEMS}/{item or self.water}")
        found = re.search(r"data-order-forecast>(.*?)</p>", page, re.S)
        return found.group(1).strip() if found else None

    def test_a_water_order_with_a_day_lengthens_the_cover_by_the_days_of_cover_rule(self):
        self.order(30, "2027-03-25", item=self.water)
        self.assertEqual(self.line(), "With 30 litres on the way, you would have enough drinking water until "
                                      "about 5 April.")

    def test_a_late_order_or_one_with_no_day_is_not_counted_and_no_day_is_guessed(self):
        self.order(30, "2027-03-12", item=self.water)
        self.order(30, None, item=self.water)
        self.assertEqual(self.line(), "You would have enough drinking water until about 31 March from what is on "
                                      "hand. Not counting late orders or orders with no expected day.")

    def test_an_order_that_arrives_after_the_water_is_gone_is_not_counted(self):
        self.order(30, "2027-04-20", item=self.water)
        self.assertIn("Not counting orders that would arrive after it is gone", self.line())
        self.assertIn("until about 31 March", self.line())

    def test_no_order_no_line_and_an_item_without_a_use_rate_has_none(self):
        self.assertIsNone(self.line())
        self.order(6, "2027-03-25")
        self.assertIsNone(self.line(self.beans))
        for word in ("forecast", "you'd be out", "ran out"):
            self.assertNotIn(word, (self.line() or "").lower())

    def test_without_a_household_size_there_is_no_line(self):
        self.order(30, "2027-03-25", item=self.water)
        settings.put(self.conn, "household.people", None)
        self.assertIsNone(self.line())

    def test_the_orders_own_page_says_it_too(self):
        order = self.order(30, "2027-03-25", item=self.water)
        page = self.page(self.client(), f"/t/{ORDERS}/{order}")
        self.assertIn("until about 5 April", words(page))
