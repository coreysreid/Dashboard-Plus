"""Tests for the Shopping list (decision 0177): filled from Stock minimums in each item's own unit without duplicates, ticked in the shop without touching Stock, printed, and brought in through Review with Undo."""
import shutil
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

from support import ROOT, TempDirTestCase
from test_receipt_intake_0170 import BASE, Household
from dashboard.core import settings, shopping

ITEMS, MOVES = "stock__items", "stock__movements"


class ShoppingTestCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        shutil.copytree(ROOT / "modules" / "stock", self.tmp / "modules" / "stock")
        house = Household(self, self.tmp / "data", self.tmp / "modules")
        self.conn, self.registry, self.store, self.client, self.csrf = (house.conn, house.registry, house.store,
                                                                        house.client, house.csrf)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "Australia")
        # Invented amounts: these are a household's own figures, not advice on how much to keep.
        self.tomatoes = self.store.create(ITEMS, {"name": "Tinned tomatoes", "unit": "tins", "quantity": 2,
                                                  "minimum": 6})
        self.rice = self.store.create(ITEMS, {"name": "Rice", "unit": "kg", "quantity": 0.5, "minimum": 2})
        self.water = self.store.create(ITEMS, {"name": "Bottled water", "category": "water", "drinking": True,
                                               "unit": "litres", "quantity": 4, "minimum": 12})
        self.enough = self.store.create(ITEMS, {"name": "Toothpaste", "category": "toiletries", "unit": "tubes",
                                                "quantity": 2, "minimum": 2})
        self.no_minimum = self.store.create(ITEMS, {"name": "Candles", "unit": "packs", "quantity": 0})

    # ----- helpers ----------------------------------------------------------------------------------------
    def page(self, path):
        return self.client.get(path, base_url=BASE).get_data(as_text=True)

    def post(self, path, **form):
        return self.client.post(path, data=dict(form, _csrf=self.csrf), base_url=BASE)

    def on_list(self) -> dict:
        return {l.words: l for l in shopping.lines(self.store)}

    def quantity(self, item):
        return self.store.get(ITEMS, item)["quantity"]

    def stock(self):
        return ([self.quantity(i) for i in (self.tomatoes, self.rice, self.water)],
                self.conn.execute(f"SELECT COUNT(*) FROM {MOVES}").fetchone()[0])

    def line_id(self, words):
        return self.on_list()[words].id

    def today(self):
        return date.today().strftime("%d/%m/%y")

    def bring_in(self, status=302, **form):
        response = self.post("/shopping/home", purchase_date=self.today(), **form)
        self.assertEqual(response.status_code, status, response.get_data(as_text=True)[:2000])
        return response

    def rows(self, batch):
        return [dict(r) for r in self.conn.execute("SELECT * FROM core__proposals WHERE batch_id = ? ORDER BY position",
                                                    (batch,))]


class FillFromMinimums(ShoppingTestCase):
    def test_low_items_are_added_with_the_amount_that_reaches_the_minimum_in_their_own_unit(self):
        response = self.post("/shopping/fill")
        self.assertEqual(response.status_code, 302)
        found = self.on_list()
        self.assertEqual({w: (l.amount, l.unit) for w, l in found.items()},
                         {"Tinned tomatoes": ("4", "tins"), "Rice": ("1.5", "kg"), "Bottled water": ("8", "litres")})
        page = self.page("/shopping?done=filled&added=3&already=0")
        self.assertIn("Added 3 items below your Keep at least.", page)
        self.assertIn("Tinned tomatoes</bdi></strong> · 4 tins", page)
        self.assertIn("Rice</bdi></strong> · 1.5 kg", page)  # never rounded to packs or turned into grams
        self.assertIn("2 tins at home; keep at least 6 tins", page)
        self.assertNotIn("Toothpaste</bdi>", page)  # at its minimum
        self.assertNotIn("Candles</bdi>", page)  # no minimum: never added by itself

    def test_filling_again_adds_nothing_twice(self):
        self.post("/shopping/fill")
        self.post("/shopping/fill")
        self.assertEqual(len(shopping.lines(self.store)), 3)
        self.assertEqual(shopping.fill_from_minimums(self.store), ([], 3))
        self.assertIn("Everything below your Keep at least is on the list already.",
                      self.page("/shopping?done=filled&added=0&already=3"))

    def test_nothing_low_says_so(self):
        for item in (self.tomatoes, self.rice, self.water):
            self.conn.execute(f"UPDATE {ITEMS} SET minimum = 0 WHERE id = ?", (item,))
        self.assertEqual(shopping.fill_from_minimums(self.store), ([], 0))
        self.assertIn("Nothing is below your chosen minimum. Add items if you want a list for this trip.",
                      self.page("/shopping?done=filled&added=0&already=0"))

    def test_an_edited_amount_is_kept_and_the_new_shortfall_shown_beside_it(self):
        self.post("/shopping/fill")
        self.post(f"/shopping/{self.line_id('Tinned tomatoes')}/amount", amount="3")
        self.conn.execute(f"UPDATE {ITEMS} SET minimum = 7 WHERE id = ?", (self.tomatoes,))
        self.assertEqual(self.on_list()["Tinned tomatoes"].amount, "3")
        self.assertIn("To reach your Keep at least now: 5 tins.", self.page("/shopping"))


class AddingAndChanging(ShoppingTestCase):
    def test_a_stock_item_is_added_once_and_by_name_or_choice(self):
        self.assertEqual(self.post("/shopping/add", item=str(self.enough), amount="1").status_code, 302)
        self.assertEqual((self.on_list()["Toothpaste"].amount, self.on_list()["Toothpaste"].unit), ("1", "tubes"))
        again = self.post("/shopping/add", words="toothpaste")
        self.assertEqual(again.status_code, 400)
        self.assertIn("Toothpaste is already on the list. Change its amount there instead.", again.get_data(as_text=True))
        self.post("/shopping/add", words="Tinned Tomatoes")  # an exact name is that item, its amount filled in
        self.assertEqual((self.on_list()["Tinned tomatoes"].item, self.on_list()["Tinned tomatoes"].amount),
                         (self.tomatoes, "4"))
        self.post("/shopping/fill")
        self.assertEqual(sorted(self.on_list()), ["Bottled water", "Rice", "Tinned tomatoes", "Toothpaste"])

    def test_a_line_in_own_words_is_kept_and_cannot_hold_a_card_number(self):
        self.post("/shopping/add", words="Birthday  candles", amount="2")
        self.assertIsNone(self.on_list()["Birthday candles"].item)
        self.assertEqual(self.post("/shopping/add", words="birthday candles").status_code, 400)
        refused = self.post("/shopping/add", words="card 4111 1111 1111 1111")
        self.assertEqual(refused.status_code, 400)
        self.assertNotIn("4111", refused.get_data(as_text=True))
        self.assertEqual(self.post("/shopping/add", words="Eggs", amount="-1").status_code, 400)

    def test_change_remove_and_put_back(self):
        self.post("/shopping/fill")
        rice = self.line_id("Rice")
        self.post(f"/shopping/{rice}/amount", amount="2")
        self.assertEqual(self.on_list()["Rice"].amount, "2")
        response = self.post(f"/shopping/{rice}/remove")
        self.assertNotIn("Rice", self.on_list())
        page = self.page(response.headers["Location"])
        self.assertIn("Took Rice off the list. Keep at least is not changed.", page)
        self.assertEqual(self.store.get(ITEMS, self.rice)["minimum"], 2)
        self.post(f"/shopping/{rice}/put-back")
        self.assertEqual(self.on_list()["Rice"].amount, "2")


class TickingIsPlanning(ShoppingTestCase):
    def test_tick_and_untick_change_only_the_list(self):
        self.post("/shopping/fill")
        before = self.stock()
        line = self.line_id("Tinned tomatoes")
        self.post(f"/shopping/{line}/tick", picked="1")
        self.assertTrue(self.on_list()["Tinned tomatoes"].picked)
        page = self.page("/shopping")
        self.assertIn("1 of 3 picked up.", page)
        self.assertIn('aria-pressed="true"', page)
        self.post(f"/shopping/{line}/tick", picked="0")
        self.assertFalse(self.on_list()["Tinned tomatoes"].picked)
        self.assertIn("0 of 3 picked up.", self.page("/shopping"))
        self.assertEqual(self.stock(), before)


class BringingIn(ShoppingTestCase):
    def ticked(self, *names):
        self.post("/shopping/fill")
        for name in names:
            self.post(f"/shopping/{self.line_id(name)}/tick", picked="1")

    def test_only_ticked_lines_go_to_review_and_stock_waits_for_accept_then_undo(self):
        self.ticked("Tinned tomatoes", "Rice")
        before = self.stock()
        check = self.page("/shopping/home")
        self.assertIn("Check what came home. Stock has not changed yet.", check)
        self.assertIn("On Review this adds 4 tins to Tinned tomatoes.", check)
        self.assertNotIn("Bottled water", check)
        response = self.bring_in(shop="Example Market")
        batch = int(urlparse(response.headers["Location"]).fragment.removeprefix("batch-"))
        self.assertEqual(self.stock(), before)  # nothing changes before Accept
        rows = self.rows(batch)
        self.assertEqual([(r["entry_kind"], r["table_name"]) for r in rows], [("record", MOVES), ("record", MOVES)])
        self.assertEqual(sorted(self.on_list()), ["Bottled water"])  # unticked lines stay on the list
        review = self.page("/review?done=list_sent&count=2&lines=0")
        self.assertIn("Your shopping is on Review: 2 rows to check. Nothing is added to your Stock until you accept it.",
                      review)
        self.assertIn("Your shopping list · 2 rows waiting", review)
        self.assertIn("You brought these in from your shopping list (<bdi>Example Market</bdi>)", review)
        self.assertIn("As on your shopping list: <q><bdi>Tinned tomatoes, 4 tins</bdi></q>", review)
        accepted = self.post(f"/review/batch/{batch}/accept-all")
        self.assertEqual((self.quantity(self.tomatoes), self.quantity(self.rice), self.quantity(self.water)),
                         (6, 2, 4))
        actors = {r[0] for r in self.conn.execute(f"SELECT actor FROM core__audit WHERE table_name = '{MOVES}'")}
        self.assertEqual(actors, {"person"})
        self.assertEqual({r[0] for r in self.conn.execute(f"SELECT price FROM {MOVES}")}, {None})  # no price kept
        ids = parse_qs(urlparse(accepted.headers["Location"]).query).get("u", [])
        undone = self.client.post("/review/undo", data={"_csrf": self.csrf, "u": ids}, base_url=BASE)
        self.assertIn("done=undone_accepted", undone.headers["Location"])
        self.assertEqual((self.quantity(self.tomatoes), self.quantity(self.rice)), (2, 0.5))

    def test_a_second_press_sends_nothing_twice(self):
        self.ticked("Tinned tomatoes")
        self.bring_in()
        again = self.bring_in(status=400)
        self.assertIn("Nothing is ticked.", again.get_data(as_text=True))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 1)

    def test_own_words_match_an_item_by_exact_name_or_wait_on_review(self):
        self.store.create(ITEMS, {"name": "Matches", "unit": "boxes", "quantity": 0})
        self.post("/shopping/add", words="Birthday candles", amount="2")
        line_id, _ = shopping.add(self.store, "Matches", "3")
        self.conn.execute("UPDATE core__shopping_lines SET item_id = NULL, unit = NULL WHERE id = ?", (line_id,))  # an own-words line
        for line in shopping.lines(self.store):
            self.post(f"/shopping/{line.id}/tick", picked="1")
        response = self.bring_in()
        batch = int(urlparse(response.headers["Location"]).fragment.removeprefix("batch-"))
        kinds = {r["entry_kind"]: r for r in self.rows(batch)}
        self.assertEqual(set(kinds), {"record", "receipt_line"})
        self.assertIn('"quantity_hint": "2"', kinds["receipt_line"]["values_json"])
        self.assertIn("This line from your shopping list did not match one of your Stock items by name.",
                      self.page("/review"))
        self.assertIn("As it was on your shopping list", self.page(f"/review/line/{kinds['receipt_line']['id']}"))

    def test_a_changed_unit_holds_the_line_until_its_amount_is_typed_again(self):
        self.ticked("Rice")
        self.conn.execute(f"UPDATE {ITEMS} SET unit = 'g' WHERE id = ?", (self.rice,))
        page = self.bring_in(status=400).get_data(as_text=True)
        self.assertIn("Rice is now counted in g. Change its amount on the list first", page)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 0)
        self.post(f"/shopping/{self.line_id('Rice')}/amount", amount="1500")
        self.assertEqual(self.on_list()["Rice"].unit, "g")
        self.bring_in()

    def test_a_date_after_today_is_refused(self):
        self.ticked("Rice")
        response = self.post("/shopping/home", purchase_date=(date.today() + timedelta(days=2)).strftime("%d/%m/%y"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("be after today. Check it", response.get_data(as_text=True))


class PrintAndLinks(ShoppingTestCase):
    def test_the_printed_list_and_where_it_is_found(self):
        self.post("/shopping/fill")
        self.post("/shopping/add", words="Birthday candles")
        page = self.page("/shopping/print")
        self.assertIn("data-print", page)
        self.assertIn("Printed ", page)
        self.assertIn("Tinned tomatoes</bdi> · 4 tins", page)
        self.assertIn("Birthday candles</bdi>", page)
        self.assertIn("@media print", page)
        self.assertNotIn("data-tick", page)  # a list to read and tick by pen, with no buttons on it
        self.assertNotIn("/shopping/fill", page)
        self.assertIn("data-shopping-link", self.page(f"/t/{ITEMS}"))
        self.assertIn("data-shopping-attention", self.page("/attention"))
        self.assertEqual(self.client.get("/shopping", base_url=BASE).headers["Cache-Control"], "no-store")
