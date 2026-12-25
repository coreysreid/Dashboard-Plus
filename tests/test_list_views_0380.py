"""Tests for decision 0380: lists sort like a sheet (A to Z and Z to A, up to three levels, case ignored), a sort is saved as a view for each person, Received asks only for the quantity with tick boxes for the rest, a receipt line's price is kept privately, and buttons carry their warning as a note."""
import re

from test_owners_groups_0375 import OwnersTestCase
from test_stock_on_order_0324 import BASE, ITEMS, MOVES, ORDERS, SENTINEL, OrderCase, words
from test_stock_on_order_followups_0343 import ReceiptMatchTests
from dashboard.core import actions, list_sorting, list_views, modules
from support import ROOT, TempDirTestCase

NAMES = (("banana flakes", "pantry", 3), ("Apple sauce", "pantry", 9), ("Candles", "other", 2), ("apricot jam", "pantry", 5),
         ("Dog biscuits", "pet", 1))


def listed(page: str) -> list[str]:
    """The names of the rows on a list page, in the order shown."""
    return re.findall(r'aria-label="Open ([^"]+)"', page)


class SortCase(OrderCase):
    MODULES = ("people", "stock", "medicine_doses")

    def setUp(self):
        super().setUp()
        self.store.delete(ITEMS, self.beans)
        for name, category, quantity in NAMES:
            self.store.create(ITEMS, {"name": name, "category": category, "unit": "each", "quantity": quantity})
        self.client_ = self.client()

    def names(self, query=""):
        return listed(self.page(self.client_, f"/t/{ITEMS}{query}"))


class SortingTests(SortCase):
    def test_a_heading_sorts_a_to_z_and_the_next_press_z_to_a_ignoring_capitals(self):
        self.assertEqual(self.names("?sort=name"), ["Apple sauce", "apricot jam", "banana flakes", "Candles", "Dog biscuits"])
        self.assertEqual(self.names("?sort=name:desc"),
                         ["Dog biscuits", "Candles", "banana flakes", "apricot jam", "Apple sauce"])
        page = self.page(self.client_, f"/t/{ITEMS}?sort=name")
        self.assertIn('aria-sort="ascending"', page)
        self.assertIn('href="?sort=name%3Adesc"', page)  # the next press turns it around
        self.assertIn('aria-sort="descending"', self.page(self.client_, f"/t/{ITEMS}?sort=name:desc"))
        self.assertNotIn('aria-sort="', self.page(self.client_, f"/t/{ITEMS}"))
        self.assertIn(f'<a href="/t/{ITEMS}">Back to the original order</a>', page)  # a real address, never an object's name

    def test_numbers_sort_low_to_high_and_the_older_desc_address_still_works(self):
        self.assertEqual(self.names("?sort=quantity")[0], "Dog biscuits")
        self.assertEqual(self.names("?sort=quantity&desc=1")[0], "Apple sauce")

    def test_a_second_and_third_level_sort_inside_the_first(self):
        self.assertEqual(self.names("?sort=category,name:desc"),
                         ["Candles", "banana flakes", "apricot jam", "Apple sauce", "Dog biscuits"])
        self.assertEqual(self.names("?sort=category,quantity:desc,name"),
                         ["Candles", "Apple sauce", "apricot jam", "banana flakes", "Dog biscuits"])
        said = words(self.page(self.client_, f"/t/{ITEMS}?sort=category,quantity:desc,name"))
        self.assertIn("Sorted by: Category, A to Z Amount on hand, High to low Name, A to Z", said)

    def test_the_sort_by_box_gives_the_same_levels_and_a_wrong_column_is_left_out(self):
        self.assertEqual(self.names("?by1=category&dir1=asc&by2=name&dir2=desc"), self.names("?sort=category,name:desc"))
        self.assertEqual(self.names("?sort=nonsense;DROP"), self.names(""))
        self.assertEqual(self.names("?sort=name,name:desc,id,quantity"), self.names("?sort=name,id,quantity"))

    def test_the_next_rows_keep_the_sort(self):
        rows = self.page(self.client_, f"/t/{ITEMS}/rows?sort=name:desc&offset=0")
        self.assertEqual(listed(rows)[0], "Dog biscuits")

    def test_a_blank_is_last_either_way_and_levels_are_limited_to_three(self):
        self.store.create(ITEMS, {"name": "Zinc cream", "category": "other", "unit": "each"})
        self.assertEqual(self.names("?sort=quantity")[-1], "Zinc cream")
        self.assertEqual(self.names("?sort=quantity:desc")[-1], "Zinc cream")
        self.assertEqual(len(list_sorting.parse("a,b,c,d", {"a", "b", "c", "d"})), 3)

    def test_the_controls_never_print_and_a_private_list_has_none(self):
        self.assertIn("@media print { .list-sort { display: none; } }", self.page(self.client_, f"/t/{ITEMS}"))
        private = "medicine_doses__doses"
        self.assertTrue(self.registry[private].table.private)
        self.assertEqual(self.post(self.client_, f"/t/{private}/views", name="x", sort="id").status_code, 404)
        self.assertNotIn("data-list-sort", self.page(self.client_, f"/t/{private}"))


class SavedViewTests(SortCase):
    def save(self, name, sort="category,name:desc"):
        return self.post(self.client_, f"/t/{ITEMS}/views", name=name, sort=sort)

    def test_a_sort_is_saved_as_a_chip_recalled_renamed_and_deleted(self):
        self.assertEqual(self.save("By type").status_code, 302)
        page = self.page(self.client_, f"/t/{ITEMS}?sort=category,name:desc")
        self.assertIn(">By type</a>", page)
        self.assertRegex(page, r'class="chip" href="/t/[a-z_]+\?sort=category%2Cname%3Adesc" aria-current="true">By type')
        chip = re.search(r'class="chip" href="([^"]+)">By type', self.page(self.client_, f"/t/{ITEMS}")).group(1)
        self.assertEqual(listed(self.page(self.client_, chip)), self.names("?sort=category,name:desc"))
        view = list_views.listing(self.conn, ITEMS, None)[0]["id"]
        self.assertEqual(self.post(self.client_, f"/t/{ITEMS}/views/{view}/rename", name="Shelf order").status_code, 302)
        self.assertIn(">Shelf order</a>", self.page(self.client_, f"/t/{ITEMS}"))
        self.assertEqual(self.post(self.client_, f"/t/{ITEMS}/views/{view}/delete").status_code, 302)
        self.assertNotIn("Shelf order", self.page(self.client_, f"/t/{ITEMS}"))
        self.assertEqual(self.names(), self.names("?sort=id"))  # nothing in the list changed

    def test_the_same_name_replaces_and_a_bad_name_or_empty_sort_is_refused_saving_nothing(self):
        self.save("A")
        self.save("a", "name")
        self.assertEqual([v["sort"] for v in list_views.listing(self.conn, ITEMS, None)], ["name"])
        for name, sort, said in (("", "name", "Give this view a name."), ("x" * 41, "name", "40 letters"),
                                 ("Fine", "", "Sort or filter the list first")):
            with self.subTest(name=name[:5], sort=sort):
                refused = self.save(name, sort)
                self.assertEqual(refused.status_code, 422)
                self.assertIn(said, words(refused.get_data(as_text=True)))
        self.assertEqual(len(list_views.listing(self.conn, ITEMS, None)), 1)
        with self.assertRaises(list_views.ViewProblem):
            list_views.save(self.conn, ITEMS, None, "4111 1111 1111 1111", [("name", False)])

    def test_a_row_of_chips_is_limited(self):
        for n in range(list_views.MAX_PER_LIST):
            list_views.save(self.conn, ITEMS, None, f"View {n}", [("name", False)])
        self.assertEqual(self.save("One too many").status_code, 422)

    def test_a_view_belongs_to_one_list(self):
        self.save("Mine")
        view = list_views.listing(self.conn, ITEMS, None)[0]["id"]
        self.assertEqual(self.post(self.client_, f"/t/{MOVES}/views/{view}/delete").status_code, 422)
        self.assertEqual(len(list_views.listing(self.conn, ITEMS, None)), 1)


class PerPersonTests(OwnersTestCase):
    def test_each_person_has_their_own_saved_views(self):
        self.store.create(ITEMS, {"name": "Candles", "category": "other", "unit": "each", "quantity": 2})
        mine, theirs = self.press(self.rosa, f"/t/{ITEMS}/views", name="Rosa only", sort="name"), None
        self.assertEqual(mine.status_code, 302)
        self.press(self.leo, f"/t/{ITEMS}/views", name="Leo only", sort="quantity:desc")
        self.assertIn(">Rosa only</a>", self.see(self.rosa, f"/t/{ITEMS}"))
        self.assertNotIn("Leo only", self.see(self.rosa, f"/t/{ITEMS}"))
        self.assertIn(">Leo only</a>", self.see(self.leo, f"/t/{ITEMS}"))
        self.assertNotIn("Rosa only", self.see(self.leo, f"/t/{ITEMS}"))
        rosa_view = list_views.listing(self.conn, ITEMS, self.rosa)[0]["id"]
        self.assertEqual(self.press(self.leo, f"/t/{ITEMS}/views/{rosa_view}/delete").status_code, 422)
        self.assertEqual(len(list_views.listing(self.conn, ITEMS, self.rosa)), 1)
        self.assertEqual(list_views.listing(self.conn, ITEMS, None), [])  # and none is the household's


class ReceivedTickTests(OrderCase):
    def post_received(self, order, client=None, **data):
        client = client or self.client()
        seen = actions.revision(self.store, self.registry[ORDERS], order)
        return client, self.post(client, f"/t/{ORDERS}/{order}/received", operation=actions.new_operation(),
                                 revision=str(seen), **data)

    def test_the_form_asks_for_the_quantity_and_offers_a_tick_box_for_each_other_detail(self):
        order = self.order()
        page = self.page(self.client(), f"/t/{ORDERS}/{order}/received")
        for name in ("has_day", "has_expires", "has_price"):
            self.assertRegex(page, rf'<input type="checkbox"[^>]*name="{name}"')
            self.assertNotRegex(page, rf'name="{name}"[^>]*checked')
        self.assertIn("Only how much came is needed", words(page))

    def test_only_the_quantity_is_needed_and_the_rest_stays_blank(self):
        order = self.order()
        _, response = self.post_received(order, amount="5")
        self.assertEqual(response.status_code, 302)
        move = self.store.get(MOVES, self.store.get(ORDERS, order)["stock_in"])
        self.assertEqual((move["amount"], move["expires"], move["price"], move["paid_total"]), (5, None, None, None))

    def test_what_is_unticked_is_ignored_even_if_sent(self):
        order = self.order()
        _, response = self.post_received(order, amount="6", expires="31/01/28", price=SENTINEL, price_basis="total",
                                         day="01/01/27")
        self.assertEqual(response.status_code, 302)
        move = self.store.get(MOVES, self.store.get(ORDERS, order)["stock_in"])
        self.assertEqual((move["expires"], move["price"], move["happened_on"]), (None, None, "2027-03-21"))

    def test_a_ticked_detail_is_saved_and_a_ticked_blank_is_asked_for_saving_nothing(self):
        order = self.order()
        client, empty = self.post_received(order, amount="6", has_expires="1", has_price="1")
        self.assertEqual(empty.status_code, 422)
        said = words(empty.get_data(as_text=True))
        self.assertIn("Type the use-by date, or untick it.", said)
        self.assertIn("Type what you paid, or untick it.", said)
        self.assertEqual(self.store.get(ORDERS, order)["status"], "ordered")
        _, saved = self.post_received(order, amount="6", has_price="1", price="4.50", price_basis="total")
        self.assertEqual(saved.status_code, 302)
        move = self.store.get(MOVES, self.store.get(ORDERS, order)["stock_in"])
        self.assertEqual((move["price"], move["expires"]), (450, None))  # price only: use-by stays blank


class ReceiptPriceTests(ReceiptMatchTests):
    def send_priced(self, price):
        body = {"request_key": "r9", "why": "Invented Example Market receipt, 20/03/27",
                "entries": [{"table": MOVES, "values": {"item": self.beans, "reason": "bought", "amount": 6,
                                                        "happened_on": "2027-03-20"},
                             "source": {"line": "KIDNEY BEANS 400G x6", "price": price}}]}
        self.proposals.submit(self.conn, self.registry, self.helper, body)
        return self.conn.execute("SELECT id FROM core__proposals ORDER BY id DESC").fetchone()["id"]

    def mark(self, row):
        client = self.client()
        page = client.get("/review", base_url=BASE).get_data(as_text=True)
        found = re.search(r'action="/review/%d/received-order">.*?name="order" value="(\d+)".*?name="token" '
                          r'value="([^"]+)"' % row, page, re.S)
        self.post(client, f"/review/{row}/received-order", order=found.group(1), token=found.group(2))
        return client

    def test_a_receipt_line_price_is_kept_privately_and_use_by_stays_empty(self):
        order = self.order()
        client = self.mark(self.send_priced("3.80"))
        move = self.store.get(MOVES, self.store.get(ORDERS, order)["stock_in"])
        self.assertEqual((move["price"], move["price_basis"], move["paid_total"], move["expires"]),
                         (380, "total", 380, None))
        for path in ("/review", f"/t/{ORDERS}/{order}", f"/t/{ITEMS}/{self.beans}", f"/t/{MOVES}"):
            self.assertNotIn("3.80", client.get(path, base_url=BASE).get_data(as_text=True), path)

    def test_a_line_price_that_is_not_a_plain_amount_is_left_out_but_the_goods_still_count_once(self):
        order = self.order()
        self.mark(self.send_priced("about three"))
        move = self.store.get(MOVES, self.store.get(ORDERS, order)["stock_in"])
        self.assertEqual((move["price"], self.quantity()), (None, 10))


class WordingTests(TempDirTestCase):
    def declared(self):
        found, failures = modules.discover(ROOT / "modules")
        self.assertEqual(failures, {})
        return {m.name: m for m in found}

    def test_no_button_carries_its_warning_in_its_label(self):
        for module in self.declared().values():
            for table in module.tables.values():
                for action in table.actions:
                    adds = action.get("adds")
                    if adds:
                        self.assertNotIn("(", adds.get("add_button") or "", f"{module.name}.{table.name}")
                        if module.name in ("home_care", "medical", "pets", "vehicles") or adds.get("add_note"):
                            self.assertIsNone(adds.get("add_button"))
                            self.assertTrue(adds.get("add_note"), f"{module.name}.{table.name} keeps a note")

    def test_moneys_add_buttons_are_add_to_a_list_and_its_actions_keep_their_words(self):
        labels = (ROOT / "modules" / "money" / "labels.toml").read_text(encoding="utf-8")
        for words_ in ("Add to Accounts", "Add to Transactions", "Move money between my accounts",
                       "Plan an amount for a month"):
            self.assertIn(f'add_button = "{words_}"', labels)
        self.assertNotIn("Add an account\"", labels)
        self.assertNotIn("Add a transaction\"", labels)
