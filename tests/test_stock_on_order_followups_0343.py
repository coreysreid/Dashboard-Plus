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
        self.assertIn("I have the use-by date", words(form))  # a tick box each (decision 0380)
        self.assertIn("I have the price", words(form))
        seen = actions.revision(self.store, self.registry[ORDERS], order)
        response = self.post(client, f"/t/{ORDERS}/{order}/received", operation=actions.new_operation(),
                             revision=str(seen), amount="6", day="21/03/27", expires="31/01/28", price=SENTINEL,
                             price_basis="total", currency="AUD", has_day="1", has_expires="1", has_price="1")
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
                             revision=str(seen), amount="6", day="21/03/27", expires="soon", has_day="1",
                             has_expires="1")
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


class ReceiptMatchTests(OrderCase):
    def setUp(self):
        super().setUp()
        from dashboard.core import helpers, proposals
        self.proposals = proposals
        self.helper, self.key = helpers.issue(self.conn, self.data, "Example receipt helper", "suggest", ["stock"])

    def send(self, item=None, amount=6, key="r1"):
        body = {"request_key": key, "why": "Invented Example Market receipt, 20/03/27",
                "entries": [{"table": MOVES, "values": {"item": item or self.beans, "reason": "bought",
                                                        "amount": amount, "happened_on": "2027-03-20"}}]}
        self.proposals.submit(self.conn, self.registry, self.helper, body)
        return self.conn.execute("SELECT id FROM core__proposals ORDER BY id DESC").fetchone()["id"]

    def review(self, client):
        return client.get("/review", base_url=BASE).get_data(as_text=True)

    def moves(self):
        return self.conn.execute(f"SELECT COUNT(*) FROM {MOVES} WHERE deleted_at IS NULL").fetchone()[0]

    def test_review_offers_both_choices_and_plain_accept_is_held(self):
        order = self.order()
        row = self.send()
        client = self.client()
        page = self.review(client)
        said = words(page)
        self.assertIn("This looks like the order from", said)
        self.assertIn("6 tins expected 12 Mar", said)
        self.assertIn("data-received-instead", page)
        self.assertIn("data-separate-purchase", page)
        self.assertNotIn("data-accept", page[page.index(f'id="row-{row}"'):page.index("</li>", page.index(f'id="row-{row}"'))])
        held = self.post(client, f"/review/{row}/accept")  # no choice made: nothing is added
        self.assertEqual(held.status_code, 302)
        self.assertIn("order_check", held.headers["Location"])
        self.assertEqual((self.moves(), self.quantity()), (0, 4))
        self.assertEqual(self.store.get(ORDERS, order)["status"], "ordered")

    def test_mark_it_received_counts_the_goods_once_and_a_second_press_adds_nothing(self):
        order = self.order()
        row = self.send()
        client = self.client()
        page = self.review(client)
        found = re.search(r'action="/review/%d/received-order">.*?name="order" value="(\d+)".*?name="token" value="([^"]+)"'
                          % row, page, re.S)
        data = {"order": found.group(1), "token": found.group(2)}
        first = self.post(client, f"/review/{row}/received-order", **data)
        self.assertIn("order_received", first.headers["Location"])
        saved = self.store.get(ORDERS, order)
        self.assertEqual(saved["status"], "received")
        self.assertEqual((self.moves(), self.quantity()), (1, 10))
        status = self.conn.execute("SELECT status, record_id FROM core__proposals WHERE id = ?", (row,)).fetchone()
        self.assertEqual((status["status"], status["record_id"]), ("accepted", saved["stock_in"]))
        again = self.post(client, f"/review/{row}/received-order", **data)  # a second accept does not double-count
        self.assertNotIn("order_received", again.headers["Location"])
        self.post(client, f"/review/{row}/accept")
        self.assertEqual((self.moves(), self.quantity()), (1, 10))

    def test_keep_it_as_a_separate_purchase_adds_the_stock_in_and_leaves_the_order(self):
        order = self.order()
        row = self.send()
        client = self.client()
        token = re.search(r'name="_confirm" value="(order-[^"]+)"', self.review(client)).group(1)
        self.post(client, f"/review/{row}/accept", _confirm=token)
        self.assertEqual((self.moves(), self.quantity()), (1, 10))
        self.assertEqual(self.store.get(ORDERS, order)["status"], "ordered")

    def test_a_changed_order_refuses_the_old_button_and_nothing_is_counted(self):
        order = self.order()
        row = self.send()
        client = self.client()
        page = self.review(client)
        data = dict(zip(("order", "token"), re.search(
            r'action="/review/%d/received-order">.*?name="order" value="(\d+)".*?name="token" value="([^"]+)"' % row,
            page, re.S).groups()))
        self.store.update(ORDERS, order, {"notes": "Paid, not received"})  # the order changed after the page was read
        response = self.post(client, f"/review/{row}/received-order", **data)
        self.assertNotIn("order_received", response.headers["Location"])
        self.assertEqual((self.moves(), self.quantity(), self.store.get(ORDERS, order)["status"]),
                         (0, 4, "ordered"))

    def test_no_order_no_offer_and_accept_all_holds_a_matching_row(self):
        row = self.send()
        client = self.client()
        self.assertNotIn("data-order-match", self.review(client))
        self.order()
        batch = self.conn.execute("SELECT batch_id FROM core__proposals WHERE id = ?", (row,)).fetchone()[0]
        self.post(client, f"/review/batch/{batch}/accept-all")
        self.assertEqual((self.moves(), self.quantity()), (0, 4))
