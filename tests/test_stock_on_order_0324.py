"""Tests for On order (decision 0324): orders never count as on hand, Received makes an ordinary Stock in dated that day with Undo, Cancel with Undo, days late in words, a Stock in after today pointing to On order, the unit kept, a private cost, and an additive migration."""
import html
import io
import json
import re
import shutil
import zipfile
from datetime import date, datetime, timedelta, timezone

from support import ROOT, TempDirTestCase, freeze_today, stock_before_on_order
from dashboard import __version__
from dashboard.core import (actions, db, export, helpers, modules, on_order, proposals, records, settings, startup,
                            sync, unit_change, watch)
from dashboard.web.app import create_app

PORT = 5324
BASE = f"http://127.0.0.1:{PORT}"
ITEMS, LOTS, MOVES, ORDERS = "stock__items", "stock__lots", "stock__movements", "stock__orders"
TODAY = date(2027, 3, 21)
NOW = datetime(2027, 3, 21, 1, 0, tzinfo=timezone.utc)
SENTINEL = "876.54"  # an invented cost that must never leave the private places
NEVER = ("missed", "ran out because", "forecast", "you'd be out", "you will run out")


def words(page: str) -> str:
    main = page[page.index("<main>"):page.index("</main>")]
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)))


class OrderCase(TempDirTestCase):
    MODULES = ("people", "stock")

    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        settings.put(self.conn, "household.country", "Australia")
        self.beans = self.store.create(ITEMS, {"name": "Kidney beans", "category": "pantry", "unit": "tins",
                                               "quantity": 4, "minimum": 6})

    def order(self, amount=6, expected="2027-03-12", item=None, **extra):
        return self.store.create(ORDERS, dict({"item": item or self.beans, "amount": amount,
                                               "expected_on": expected}, **extra))

    def quantity(self, item=None):
        return self.store.get(ITEMS, item or self.beans)["quantity"]

    def receive(self, order, **given):
        info = self.registry[ORDERS]
        return on_order.receive(self.store, ORDERS, order, actions.revision(self.store, info, order),
                                given.pop("op", actions.new_operation()), today=TODAY, **given)

    def client(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["NOW"] = lambda: NOW
        app.config["TODAY"] = lambda: TODAY
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def page(self, client, path, status=200):
        response = client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, status, path)
        return response.get_data(as_text=True)

    def post(self, client, path, **data):
        return client.post(path, base_url=BASE, data=dict(data, _csrf=client.csrf))


class DeclarationTests(TempDirTestCase):
    def test_stock_declares_on_order_and_loads(self):
        found, failures = modules.discover(ROOT / "modules")
        self.assertEqual(failures, {})
        stock = next(m for m in found if m.name == "stock")
        rule = stock.tables["orders"].on_order
        self.assertEqual((rule["into"], rule["target"], rule["reason"]), ("movements", "items", "bought"))
        self.assertTrue(stock.tables["orders"].columns["cost"].sensitive)
        self.assertEqual(stock.tables["orders"].columns["cost"].travels, "never")
        self.assertIn(("orders", "item"), stock.tables["items"].unit_change["kept_on"])

    def test_a_wrong_declaration_does_not_load_and_says_why(self):
        text = (ROOT / "modules" / "stock" / "tables.toml").read_text(encoding="utf-8")
        for wrong, said in (('reason = "bought"', 'reason = "used"'), ('status = "status"', 'status = "notes"'),
                            ('stock_in = "stock_in"', 'stock_in = "item"'),
                            ('amount = "amount"\nunit', 'amount = "cost"\nunit')):
            with self.subTest(wrong=said):
                shutil.rmtree(self.tmp / "modules", ignore_errors=True)
                shutil.copytree(ROOT / "modules" / "stock", self.tmp / "modules" / "stock")
                start = text.index("[tables.orders.on_order]")
                changed = text[:start] + text[start:].replace(wrong, said, 1)
                (self.tmp / "modules" / "stock" / "tables.toml").write_text(changed, encoding="utf-8")
                found, failures = modules.discover(self.tmp / "modules")
                self.assertTrue(any("on_order" in p for p in failures.get("stock", [])), failures)

    def test_the_module_loads_with_and_without_the_order_list(self):
        old = self.tmp / "old"
        shutil.copytree(ROOT / "modules" / "stock", old / "stock")
        stock_before_on_order(old / "stock")
        found, failures = modules.discover(old)
        self.assertEqual(failures, {})
        self.assertNotIn("orders", next(m for m in found if m.name == "stock").tables)
        report = startup.prepare(self.tmp / "data", old)
        self.assertEqual(report.module_problems, {})


class OrderTests(OrderCase):
    def test_an_order_never_changes_the_amount_on_hand_and_keeps_the_items_unit(self):
        order = self.order()
        self.assertEqual(self.quantity(), 4)
        saved = self.store.get(ORDERS, order)
        self.assertEqual((saved["status"], saved["unit"], saved["received_on"], saved["stock_in"]),
                         ("ordered", "tins", None, None))
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {MOVES}").fetchone()[0], 0)

    def test_received_saves_a_stock_in_dated_that_day_and_on_hand_rises(self):
        order = self.order()
        result = self.receive(order)
        self.assertEqual(self.quantity(), 10)
        saved = self.store.get(ORDERS, order)
        self.assertEqual((saved["status"], saved["received_on"], saved["stock_in"]),
                         ("received", TODAY.isoformat(), result["added"]))
        move = self.store.get(MOVES, result["added"])
        self.assertEqual((move["item"], move["reason"], move["amount"], move["unit"], move["happened_on"]),
                         (self.beans, "bought", 6, "tins", TODAY.isoformat()))
        self.assertEqual(self.conn.execute(f"SELECT SUM(quantity) FROM {LOTS} WHERE item = ?",
                                           (self.beans,)).fetchone()[0], 10, "batches add up as before")
        said = [e["after"].get("words") for e in self.store.history(ORDERS, order) if e["action"] == on_order.RECEIVED]
        self.assertEqual(said, ["marked received: added a Stock in of 6 tins dated 21/03/27"])

    def test_received_can_change_the_amount_and_the_day_but_not_to_after_today(self):
        order = self.order()
        result = self.receive(order, amount="5", day="2027-03-19")
        move = self.store.get(MOVES, result["added"])
        self.assertEqual((move["amount"], move["happened_on"]), (5, "2027-03-19"))
        self.assertEqual(self.store.get(ORDERS, order)["received_on"], "2027-03-19")
        self.assertEqual(self.quantity(), 9)
        other = self.order(amount=2)
        for given, problem in (({"day": "2027-03-22"}, "The day it came can't be after today."),
                               ({"amount": "0"}, "must be more than 0."), ({"amount": "lots"}, "must be a number")):
            with self.subTest(given=given), self.assertRaises(records.ValidationError) as caught:
                self.receive(other, **given)
            self.assertIn(problem, " ".join(caught.exception.problems.values()))
        self.assertEqual((self.quantity(), self.store.get(ORDERS, other)["status"]), (9, "ordered"))

    def test_received_twice_with_one_number_saves_once_and_an_old_page_saves_nothing(self):
        order = self.order()
        info = self.registry[ORDERS]
        seen, op = actions.revision(self.store, info, order), actions.new_operation()
        first = on_order.receive(self.store, ORDERS, order, seen, op, today=TODAY)
        again = on_order.receive(self.store, ORDERS, order, seen, op, today=TODAY)
        self.assertTrue(again["repeated"])
        self.assertEqual(first["added"], again["added"])
        self.assertEqual(self.quantity(), 10)
        stale = self.order(amount=1)
        seen = actions.revision(self.store, info, stale)
        self.store.update(ORDERS, stale, {"notes": "Paid, not received"})
        with self.assertRaises(records.ActionStale):
            on_order.receive(self.store, ORDERS, stale, seen, actions.new_operation(), today=TODAY)
        with self.assertRaises(records.ActionNotAvailable):
            self.receive(order)

    def test_undo_received_takes_the_stock_in_back_and_puts_the_order_back_on_order(self):
        order = self.order()
        op = actions.new_operation()
        result = self.receive(order, op=op)
        info = self.registry[ORDERS]
        self.assertTrue(on_order.operation(self.store, info, order, op)["can_undo"])
        on_order.undo(self.store, ORDERS, order, op)
        self.assertEqual(self.quantity(), 4)
        saved = self.store.get(ORDERS, order)
        self.assertEqual((saved["status"], saved["received_on"], saved["stock_in"]), ("ordered", None, None))
        self.assertIsNotNone(self.store.get(MOVES, result["added"], include_deleted=True)["deleted_at"])
        with self.assertRaises(records.ActionNotAvailable):
            on_order.undo(self.store, ORDERS, order, op)
        self.assertTrue(on_order.operation(self.store, info, order, op)["undone"])

    def test_undo_received_is_refused_once_its_stock_in_changed(self):
        order = self.order()
        op = actions.new_operation()
        result = self.receive(order, op=op)
        self.store.update(MOVES, result["added"], {"amount": 7})
        with self.assertRaises(records.ActionStale):
            on_order.undo(self.store, ORDERS, order, op)
        self.assertEqual((self.quantity(), self.store.get(ORDERS, order)["status"]), (11, "received"))

    def test_cancel_and_its_undo(self):
        order = self.order()
        op = actions.new_operation()
        self.store.action(ORDERS, order, "cancel", op=op, today=TODAY)
        self.assertEqual(self.store.get(ORDERS, order)["status"], "cancelled")
        info = self.registry[ORDERS]
        self.assertEqual(on_order.open_orders(self.store, info, self.beans), [])
        with self.assertRaises(records.ActionNotAvailable):
            self.receive(order)
        actions.undo(self.store, ORDERS, order, op)
        self.assertEqual(self.store.get(ORDERS, order)["status"], "ordered")
        self.assertEqual(self.quantity(), 4, "cancelling never touched the amount on hand")

    def test_an_order_becomes_received_only_through_received(self):
        with self.assertRaises(records.ValidationError) as caught:
            self.store.create(ORDERS, {"item": self.beans, "amount": 2, "status": "received"})
        self.assertIn("starts as ordered", caught.exception.problems["status"])
        order = self.order()
        for values in ({"status": "received"}, {"received_on": "2027-03-20"}):
            with self.subTest(values=values), self.assertRaises(records.ValidationError):
                self.store.update(ORDERS, order, values)
        with self.assertRaises(records.ValidationError):
            self.store.create(ORDERS, {"item": self.beans, "amount": 0})
        self.store.update(ORDERS, order, {"notes": "Paid, not received", "expected_on": "2027-03-25"})

    def test_late_orders_say_how_many_days_late_and_never_why(self):
        info = self.registry[ORDERS]
        rule = on_order.rule_of(info)
        late = self.store.get(ORDERS, self.order())
        self.assertEqual(on_order.order_words(late, rule, "dmy", TODAY), "6 tins expected 12 Mar, 9 days late")
        one = self.store.get(ORDERS, self.order(amount=1, expected="2027-03-20"))
        self.assertEqual(on_order.order_words(one, rule, "dmy", TODAY), "1 tin expected 20 Mar, 1 day late")
        coming = self.store.get(ORDERS, self.order(amount=2, expected="2027-04-02"))
        self.assertEqual(on_order.order_words(coming, rule, "mdy", TODAY), "2 tins expected Apr 2")
        later = self.store.get(ORDERS, self.order(amount=2, expected="2028-01-05"))
        self.assertEqual(on_order.when_words(later, rule, "dmy", TODAY), "expected 5 Jan 2028")
        undated = self.store.get(ORDERS, self.order(amount=3, expected=None))
        self.assertEqual(on_order.order_words(undated, rule, "dmy", TODAY), "3 tins no expected date yet")
        today = self.store.get(ORDERS, self.order(amount=3, expected=TODAY.isoformat()))
        self.assertEqual(on_order.days_late(today, rule, TODAY), 0)

    def test_a_stock_in_dated_after_today_is_refused_with_a_pointer_and_today_or_earlier_is_fine(self):
        with self.assertRaises(records.ValidationError) as caught:
            self.store.create(MOVES, {"item": self.beans, "reason": "bought", "amount": 2, "happened_on": "2027-03-22"})
        self.assertEqual(caught.exception.problems["happened_on"], "Is this on order? Add it as On order instead.")
        for day in (TODAY.isoformat(), "2027-03-01"):
            self.store.create(MOVES, {"item": self.beans, "reason": "bought", "amount": 1, "happened_on": day})
        self.assertEqual(self.quantity(), 6)
        move = self.store.create(MOVES, {"item": self.beans, "reason": "bought", "amount": 1})
        with self.assertRaises(records.ValidationError):
            self.store.update(MOVES, move, {"happened_on": "2027-04-01"})
        self.conn.execute(f"UPDATE {MOVES} SET happened_on = '2027-05-01' WHERE id = ?", (move,))  # saved earlier
        self.store.update(MOVES, move, {"notes": "From the market"})  # its notes can still change

    def test_needs_attention_and_the_shopping_list_are_unchanged(self):
        self.order()
        low = [i for i in watch.running_low(self.conn, self.registry) if i.record_id == self.beans]
        self.assertEqual([i.detail for i in low], ["4 tins left, keep at least 6 tins"], "an order never hides running low")
        from dashboard.core import shopping
        added, _ = shopping.fill_from_minimums(self.store)
        self.assertEqual([(line.item, line.amount) for line in shopping.lines(self.store)], [(self.beans, "2")],
                         "the shopping list still fills from Keep at least, ignoring what is on order")

    def test_an_order_in_another_unit_is_refused_in_a_sentence(self):
        order = self.order()
        plan = unit_change.plan(self.store, ITEMS, self.beans, "kg", "convert", factor="0.4")
        self.assertEqual((plan["ordered"], plan["kept"]), (1, 0), "Change unit says the order apart")
        unit_change.apply(self.store, ITEMS, self.beans, "kg", "convert", plan["revision"], actions.new_operation(),
                          factor="0.4")
        self.assertEqual(self.store.get(ITEMS, self.beans)["unit"], "kg")
        with self.assertRaises(records.ValidationError) as caught:
            self.receive(order)
        self.assertEqual(caught.exception.problems["_form"],
                         "This order is in tins, but Kidney beans is now counted in kg. Nothing was saved. Cancel this "
                         "order and add it again in kg.")
        self.assertEqual(self.store.get(ORDERS, order)["status"], "ordered")

    def test_deleting_an_item_deletes_its_orders_and_restoring_brings_them_back(self):
        order = self.order()
        self.store.delete(ITEMS, self.beans)
        self.assertIsNotNone(self.store.get(ORDERS, order, include_deleted=True)["deleted_at"])
        self.store.restore(ITEMS, self.beans)
        self.assertIsNone(self.store.get(ORDERS, order)["deleted_at"])
        self.assertEqual(self.quantity(), 4)

    def test_two_orders_for_one_item_are_listed_soonest_first(self):
        self.order(amount=2, expected="2027-03-30")
        self.order()
        info = self.registry[ORDERS]
        found = on_order.open_orders(self.store, info, self.beans)
        self.assertEqual([o["amount"] for o in found], [6, 2])
        self.receive(found[0]["id"])
        self.assertEqual([o["amount"] for o in on_order.open_orders(self.store, info, self.beans)], [2])
        self.assertEqual(self.quantity(), 10)


class PrivacyTests(OrderCase):
    def test_the_cost_is_never_in_the_export_the_change_log_or_a_helpers_reply(self):
        self.order(cost=SENTINEL, currency="AUD")
        for entry in sync.changes(self.conn):
            if entry["table_name"] == ORDERS:
                self.assertFalse({"cost", "currency"} & set(entry["patch"]))
        raw = export.build(self.conn, self.registry, __version__, True, NOW)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            for name in archive.namelist():
                self.assertNotIn(SENTINEL, archive.read(name).decode("utf-8", "replace"), name)
        helper = helpers.Helper(1, "k", "pantry", "Pantry helper", "suggest", ["stock"], "2026-11-01", None, None)
        with self.assertRaises(proposals.ProposalError) as caught:
            proposals._check_tables(helper, self.registry, [(ORDERS, {"item": self.beans, "amount": 1,
                                                                     "cost": "3.80"})])
        self.assertEqual(caught.exception.code, "private_detail")
        _, key = helpers.issue(self.conn, self.data, "Pantry look", "read", ["stock"])
        client = self.client()
        for path in (f"/api/v1/tables/{ORDERS}/records", "/api/v1/tables"):
            reply = client.get(path, base_url=BASE, headers={"Authorization": f"Bearer {key}"})
            self.assertIn(reply.status_code, (200, 403), path)
            self.assertNotIn(SENTINEL, reply.get_data(as_text=True), path)

    def test_the_cost_is_never_on_the_pages_before_show(self):
        order = self.order(cost=SENTINEL, currency="AUD")
        client = self.client()
        for path in (f"/t/{ITEMS}/{self.beans}", f"/t/{ORDERS}/{order}", f"/t/{ORDERS}", f"/t/{ITEMS}"):
            self.assertNotIn(SENTINEL, self.page(client, path), path)
        shown = self.post(client, f"/t/{ORDERS}/{order}/reveal", column="cost")
        self.assertIn(SENTINEL[:3], shown.get_data(as_text=True))


class PageTests(OrderCase):
    def test_a_late_order_is_on_home_and_needs_attention_and_told_to_a_connection(self):  # decision 0410
        late = self.order(expected=(TODAY - timedelta(days=9)).isoformat(), supplier="Invented Supplies")
        self.order(expected=TODAY.isoformat())  # due today is not late
        self.order(expected=None)
        found, = watch.late_orders(self.conn, self.registry, TODAY)
        self.assertEqual((found.record_id, found.name, found.supplier, found.days_late),
                         (late, "Kidney beans", "Invented Supplies", 9))
        self.assertRegex(found.detail, r"^6 tins from Invented Supplies, expected .*, 9 days late$")
        client = self.client()
        page = client.get("/attention", base_url=BASE).get_data(as_text=True)
        self.assertIn("Orders not here yet", page)
        self.assertIn("6 tins from Invented Supplies", page)
        self.assertIn("Order late: Kidney beans, 6 tins from Invented Supplies", client.get("/", base_url=BASE).get_data(as_text=True))
        without_items = {n: i for n, i in self.registry.items() if n != ITEMS}
        self.assertEqual(watch.late_orders(self.conn, without_items, TODAY)[0].name, "An order")
        self.receive(late)
        self.assertEqual(watch.late_orders(self.conn, self.registry, TODAY), [])

    def test_the_item_page_says_on_hand_and_on_order_in_words_with_an_equal_table(self):
        self.order(supplier="Example wholesaler", notes="Paid, not received")
        self.order(amount=2, expected="2027-03-30")
        page = self.page(self.client(), f"/t/{ITEMS}/{self.beans}")
        said = words(page)
        self.assertIn("On hand: 4 tins. On order: 6 tins expected 12 Mar, 9 days late; 2 tins expected 30 Mar.",
                      said)
        card = page[page.index("data-on-order"):]
        card = card[:card.index("</section>")]
        rows = re.findall(r"<tr id=\"order-\d+\">(.*?)</tr>", card, re.S)
        self.assertEqual(len(rows), 2)
        first = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", rows[0]))
        for part in ("6 tins", "12 Mar", "9 days late", "Example wholesaler", "Paid, not received"):
            self.assertIn(part, first)
        lowered = said.lower()
        for never in NEVER:
            self.assertNotIn(never, lowered)

    def test_an_item_with_nothing_on_order_says_so(self):
        said = words(self.page(self.client(), f"/t/{ITEMS}/{self.beans}"))
        self.assertIn("On hand: 4 tins. Nothing on order.", said)

    def test_the_stock_list_has_an_on_order_column_beside_on_hand(self):
        self.order()
        page = self.page(self.client(), f"/t/{ITEMS}")
        heads = [re.sub(r"<[^>]+>|\s+[↑↓]", "", h).strip() for h in re.findall(r"<th>(.*?)</th>", page, re.S)]
        self.assertEqual(heads[heads.index("Unit") + 1], "On order")
        self.assertIn("6 tins (1 late)", words(page))

    def test_one_press_received_then_undo_on_the_order_page(self):
        order = self.order()
        client = self.client()
        page = self.page(client, f"/t/{ITEMS}/{self.beans}")
        form = re.search(rf'action="/t/{ORDERS}/{order}/received".*?name="operation" value="([^"]+)".*?'
                         r'name="revision" value="(\d+)"', page, re.S)
        reply = self.post(client, f"/t/{ORDERS}/{order}/received", operation=form.group(1), revision=form.group(2))
        self.assertEqual(reply.status_code, 302)
        self.assertEqual(self.quantity(), 10)
        after = self.page(client, reply.headers["Location"])
        self.assertIn("Received. A Stock in of 6 tins dated 21/03/27 was saved, so it now counts as on hand.",
                      words(after))
        undo = re.search(r'action="(/t/[^"]+/received/undo/[^"]+)"', after).group(1)
        self.assertEqual(self.post(client, undo).status_code, 302)
        self.assertEqual((self.quantity(), self.store.get(ORDERS, order)["status"]), (4, "ordered"))

    def test_received_form_changes_amount_and_day_and_refuses_a_day_after_today(self):
        order = self.order()
        client = self.client()
        page = self.page(client, f"/t/{ORDERS}/{order}/received")
        self.assertIn('value="6"', page)
        self.assertIn('value="21/03/27"', page)
        op = re.search(r'name="operation" value="([^"]+)"', page).group(1)
        rev = re.search(r'name="revision" value="(\d+)"', page).group(1)
        refused = self.post(client, f"/t/{ORDERS}/{order}/received", operation=op, revision=rev, amount="5",
                            day="22/03/27", has_day="1")
        self.assertEqual(refused.status_code, 422)
        self.assertIn("The day it came can't be after today.", html.unescape(refused.get_data(as_text=True)))
        saved = self.post(client, f"/t/{ORDERS}/{order}/received", operation=op, revision=rev, amount="5",
                          day="20/03/27", has_day="1")
        self.assertEqual(saved.status_code, 302)
        self.assertEqual(self.quantity(), 9)
        move = self.store.get(MOVES, self.store.get(ORDERS, order)["stock_in"])
        self.assertEqual(move["happened_on"], "2027-03-20")

    def test_cancel_from_the_item_page_offers_undo(self):
        order = self.order()
        client = self.client()
        page = self.page(client, f"/t/{ITEMS}/{self.beans}")
        self.assertIn(f'action="/t/{ORDERS}/{order}/do/cancel"', page)
        reply = self.post(client, f"/t/{ORDERS}/{order}/do/cancel")
        after = self.page(client, reply.headers["Location"])
        self.assertIn("Cancelled. It no longer shows as on order.", words(after))
        undo = re.search(r'action="(/t/[^"]+/undo/[^"]+)"', after).group(1)
        self.post(client, undo)
        self.assertEqual(self.store.get(ORDERS, order)["status"], "ordered")

    def test_a_stock_in_form_dated_after_today_points_to_on_order(self):
        client = self.client()
        reply = self.post(client, f"/t/{MOVES}/new", item=str(self.beans), reason="bought", amount="3",
                          happened_on="25/03/27")
        self.assertEqual(reply.status_code, 422)
        page = reply.get_data(as_text=True)
        self.assertIn("Is this on order? Add it as On order instead.", page)
        self.assertIn(f'href="/t/{ORDERS}/new?item={self.beans}&amp;amount=3&amp;expected_on=2027-03-25"', page)
        self.assertEqual(self.quantity(), 4)
        form = self.page(client, f"/t/{ORDERS}/new?item={self.beans}&amount=3&expected_on=2027-03-25")
        self.assertIn("How much is coming", form)

    def test_the_stock_in_page_offers_no_button_to_add_an_order(self):
        move = self.store.create(MOVES, {"item": self.beans, "reason": "bought", "amount": 1})
        page = self.page(self.client(), f"/t/{MOVES}/{move}")
        self.assertNotIn(f"/t/{ORDERS}/new?stock_in=", page)


class MigrationTests(TempDirTestCase):
    def test_the_change_applies_to_an_example_household_and_keeps_every_record(self):
        import load_example
        freeze_today(self, TODAY)
        old = self.tmp / "old"
        shutil.copytree(ROOT / "modules", old)
        stock_before_on_order(old / "stock")
        data = self.tmp / "garcia"
        load_example.load("garcia", data, modules_dir=old, today=TODAY)
        conn = db.connect(data / "dashboard.db")
        counts = {t: conn.execute(f"SELECT COUNT(*), TOTAL(quantity) FROM {t}").fetchone()[:]
                  for t in (ITEMS, LOTS)}
        moves = conn.execute(f"SELECT COUNT(*) FROM {MOVES}").fetchone()[0]
        conn.close()
        shutil.rmtree(old / "stock")
        shutil.copytree(ROOT / "modules" / "stock", old / "stock")
        report = startup.prepare(data, old)
        self.assertEqual(report.module_problems, {})
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        self.assertEqual({t: conn.execute(f"SELECT COUNT(*), TOTAL(quantity) FROM {t}").fetchone()[:]
                          for t in (ITEMS, LOTS)}, counts)
        self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {MOVES}").fetchone()[0], moves)
        self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {ORDERS}").fetchone()[0], 0)
        store = records.Records(conn, records.build_registry(report.loaded))
        item = conn.execute(f"SELECT id, quantity FROM {ITEMS} WHERE deleted_at IS NULL LIMIT 1").fetchone()
        store.create(ORDERS, {"item": item["id"], "amount": 2, "expected_on": "2027-03-30"})
        self.assertEqual(store.get(ITEMS, item["id"])["quantity"], item["quantity"])
