"""Tests for changing a waiting suggestion's amounts on Review, then keeping it waiting or accepting it (decision 0405)."""
import json
import re
from html import unescape

from dashboard.core import helpers, proposals, proposals_change
import test_stock_count_day_0333 as stock
from test_stock_count_day_0333 import BASE, day


class WaitingAmountTests(stock.StockCase):
    def setUp(self):
        super().setUp()
        self.helper, self.key = helpers.issue(self.conn, self.data, "Pantry helper", "suggest", ["stock"])

    def send(self, *entries, key="k1"):
        result, _new = proposals.submit(self.conn, self.registry, self.helper, {
            "request_key": key, "why": "From the shopping list", "entries": list(entries)})
        return [p["id"] for p in result["proposals"]]

    def bought(self, amount=2):
        return {"table": "stock__movements", "values": {"item": self.item, "reason": "bought", "amount": amount,
                                                        "happened_on": day(-1)}}

    def values(self, row):
        return json.loads(self.conn.execute("SELECT values_json FROM core__proposals WHERE id = ?", (row,)).fetchone()[0])

    def status(self, row):
        return self.conn.execute("SELECT status FROM core__proposals WHERE id = ?", (row,)).fetchone()[0]

    def seen(self, row):
        return re.search(r'name="seen" value="([^"]+)"', self.get(f"/review/{row}/change")[1])[1]

    def test_a_changed_amount_keeps_waiting_and_is_what_accepting_adds(self):
        row, = self.send(self.bought())
        self.assertEqual(self.post(f"/review/{row}/change", amount="5", day=day(-1), then="wait").status_code, 302)
        self.assertEqual((self.status(row), self.values(row)["amount"], self.total()), ("pending", 5, 4))
        page = unescape(self.get("/review")[1])
        self.assertIn("If you accept, it will say 9 tins", page)
        self.assertRegex(page, r"Changed on Review while it waited\. It was sent with [^.]*: 2")
        self.post(f"/review/{row}/change", amount="3", day=day(-1), then="wait")  # as often as needed
        self.assertRegex(self.get("/review")[1], r"It was sent with [^.]*: 2")  # still what the program sent
        self.post(f"/review/{row}/accept")
        self.assertEqual((self.status(row), self.total()), ("accepted", 7))

    def test_a_new_items_starting_amount_and_the_stock_in_that_points_at_it(self):
        item, extra = self.send({"table": "stock__items", "values": {"name": "Rice", "category": "pantry", "unit": "kg",
                                                                     "quantity": 2.5, "minimum": 1}},
                                {"table": "stock__movements", "values": {"item": {"ref": 0}, "reason": "bought", "amount": 1,
                                                                         "happened_on": day(-1)}})
        self.assertEqual(self.post(f"/review/{item}/change", **{"n-quantity": "1.5", "n-minimum": "2", "then": "wait"}).status_code, 302)
        self.assertEqual(self.post(f"/review/{extra}/change", amount="4", day=day(-1), then="wait").status_code, 302)
        self.assertEqual(self.values(extra)["item"], {"ref": 0})
        self.post(f"/review/{extra}/accept")
        saved = self.conn.execute("SELECT quantity, minimum FROM stock__items WHERE name = 'Rice'").fetchone()
        self.assertEqual(tuple(saved), (5.5, 2))

    def test_a_suggested_change_to_a_record_already_there(self):
        revision = proposals_change.revisions(self.conn, "stock__items", [self.item])[self.item]
        row, = self.send({"kind": "change", "table": "stock__items", "id": self.item, "revision": revision,
                          "set": {"minimum": 6}})
        self.assertEqual(self.post(f"/review/{row}/change", **{"n-minimum": "8", "then": "wait"}).status_code, 302)
        self.assertEqual((self.status(row), self.values(row)), ("pending", {"minimum": 8}))
        self.post(f"/review/{row}/accept")
        self.assertEqual(self.conn.execute("SELECT minimum FROM stock__items WHERE id = ?", (self.item,)).fetchone()[0], 8)

    def test_a_bad_amount_changes_nothing(self):
        row, = self.send(self.bought())
        for amount in ("0", "-1", "lots", ""):
            self.assertEqual(self.post(f"/review/{row}/change", amount=amount, day=day(-1), then="wait").status_code, 422)
        self.assertEqual(self.values(row)["amount"], 2)

    def test_two_people_changing_one_suggestion_never_overwrite_silently(self):
        row, = self.send(self.bought())
        old = self.seen(row)
        self.post(f"/review/{row}/change", amount="5", day=day(-1), then="wait", seen=old)
        self.assertEqual(self.post(f"/review/{row}/change", amount="7", day=day(-1), then="wait", seen=old).status_code, 409)
        self.assertEqual(self.values(row)["amount"], 5)

    def test_a_decided_suggestion_cannot_be_changed(self):
        row, = self.send(self.bought())
        self.post(f"/review/{row}/reject")
        self.assertIn("done=stale", self.post(f"/review/{row}/change", amount="5", day=day(-1)).headers["Location"])

    def test_the_change_is_in_the_history_and_a_retry_still_matches_what_was_sent(self):
        row, = self.send(self.bought())
        self.post(f"/review/{row}/change", amount="5", day=day(-1), then="wait")
        kept = json.loads(self.conn.execute("SELECT after FROM core__audit WHERE action = 'edit'").fetchone()[0])
        self.assertEqual(kept, {"before": {"amount": 2}, "after": {"amount": 5}})
        self.assertEqual(self.send(self.bought()), [row])  # the same request key and body: the same row, still 5
        self.assertEqual(self.values(row)["amount"], 5)

    def test_a_connections_key_cannot_change_a_waiting_amount(self):
        row, = self.send(self.bought())
        answer = self.web.application.test_client().post(f"/review/{row}/change", base_url=BASE,
                                             headers={"Authorization": f"Bearer {self.key}"}, data={"amount": "9"})
        self.assertIn(answer.status_code, (302, 400, 403))
        self.assertEqual(self.values(row)["amount"], 2)
