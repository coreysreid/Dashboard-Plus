"""Tests for Bring in a receipt (decision 0170): a typed or pasted receipt read line by line, payment lines left out, matched to Stock and sent through Review with its repeat check and Undo."""
import re
import shutil
from datetime import date
from urllib.parse import parse_qs, urlparse

import load_example
from support import ROOT, TempDirTestCase
from dashboard.core import db, proposals, receipt_intake as intake, receipts, records, settings, startup
from dashboard.web.app import create_app

PORT = 5170
BASE = f"http://127.0.0.1:{PORT}"
ITEMS, MOVES = "stock__items", "stock__movements"
CARD = "4111 1111 1111 1111"  # a well-known test card number, never a real one
# An invented weekly shop at an invented shop.
RECEIPT = "\n".join([
    "Kidney beans 400g x3 2.40",
    "Rice 2kg 4.50",
    "Demo snack mix 1.99",
    "12.40",
    "SUBTOTAL 10.89",
    f"VISA {CARD}",
    "Card XXXX XXXX XXXX 1234",
    "APPROVED 123456",
    "Auth code 998877",
])


def carried(page) -> dict:
    """The send form as the check page filled it in: hidden fields, each line's choice and amount."""
    form = page[page.index('action="/receipt/send"'):]
    form = form[:form.index("</form>")]
    found = {m.group(1): m.group(2) for m in re.finditer(r'<input type="hidden" name="(\w+)" value="([^"]*)"', form)}
    found.pop("_csrf", None)
    found["lines"] = re.search(r'<textarea name="lines"[^>]*>([^<]*)</textarea>', form).group(1)
    for select in re.finditer(r'<select id="choice-\d+" name="(choice_\d+)"[^>]*>(.*?)</select>', form):
        chosen = re.search(r'<option value="([^"]*)" selected', select.group(2))
        found[select.group(1)] = chosen.group(1) if chosen else ""
    for amount in re.finditer(r'name="(amount_\d+)" value="([^"]*)"', form):
        found[amount.group(1)] = amount.group(2)
    return {k: v.replace("&amp;", "&").replace("&#34;", '"').replace("&#39;", "'") for k, v in found.items()}


class Household:
    """The program opened on one data folder, with a signed-in page session."""

    def __init__(self, test, data, modules=ROOT / "modules"):
        self.report = startup.prepare(data, modules)
        test.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(data / "dashboard.db")
        test.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.app = create_app("shutdown-token", lambda: None, self.report, data_dir=data, session_key="session-key")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=session-key", base_url=BASE)
        self.csrf = self.app.config["CSRF_TOKEN"]

    def post(self, path, **form):
        return self.client.post(path, data=dict(form, _csrf=self.csrf), base_url=BASE)


class IntakeTestCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        shutil.copytree(ROOT / "modules" / "stock", self.tmp / "modules" / "stock")
        self.open(self.tmp / "data", self.tmp / "modules")
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "Australia")
        self.beans = self.store.create(ITEMS, {"name": "Kidney beans", "unit": "tins", "quantity": 2})
        self.rice = self.store.create(ITEMS, {"name": "Rice", "unit": "kg", "quantity": 1})

    def open(self, data, modules):
        self.data, house = data, Household(self, data, modules)
        self.conn, self.registry, self.store, self.client, self.csrf = (house.conn, house.registry, house.store,
                                                                        house.client, house.csrf)

    # ----- the pages --------------------------------------------------------------------------------------
    def page(self, path):
        return self.client.get(path, base_url=BASE).get_data(as_text=True)

    def post(self, path, **form):
        return self.client.post(path, data=dict(form, _csrf=self.csrf), base_url=BASE)

    def check(self, text=RECEIPT, shop="Example Market", day="05/12/26", status=200):
        response = self.post("/receipt/check", lines=text, shop=shop, purchase_date=day)
        self.assertEqual(response.status_code, status, response.get_data(as_text=True)[:2000])
        return response.get_data(as_text=True)

    def send(self, page, **changes):
        form = dict(carried(page), **changes)
        return self.post("/receipt/send", **form)

    def sent(self, page, **changes) -> int:
        response = self.send(page, **changes)
        self.assertEqual(response.status_code, 302, response.get_data(as_text=True)[:2000])
        return int(urlparse(response.headers["Location"]).fragment.removeprefix("batch-"))

    # ----- the records ------------------------------------------------------------------------------------
    def rows(self, batch):
        return [dict(r) for r in self.conn.execute("SELECT * FROM core__proposals WHERE batch_id = ? ORDER BY position",
                                                    (batch,))]

    def quantity(self, item):
        return self.store.get(ITEMS, item)["quantity"]

    def accept_all(self, batch):
        response = self.post(f"/review/batch/{batch}/accept-all")
        self.assertEqual(response.status_code, 302)
        return response


class ReadingLines(IntakeTestCase):
    def test_a_line_is_read_into_name_amount_unit_and_price(self):
        line = intake.read_line(1, "Kidney beans 400g x3 2.40")
        self.assertEqual((line.name, line.count, line.size, line.price), ("Kidney beans", "3", "400g", "2.40"))
        rice = intake.read_line(2, "Rice 2kg 4.50")
        self.assertEqual((rice.name, rice.measure, rice.price), ("Rice", ("2", "kg"), "4.50"))
        each = intake.read_line(3, "TOM SPECIAL 400G 2 @ 1.50")
        self.assertEqual((each.name, each.count), ("TOM SPECIAL", "2"))
        self.assertEqual(intake.read_line(4, "3 Lemons 1.00").count, "3")

    def test_nothing_is_guessed_that_the_line_does_not_say(self):
        water = intake.read_line(1, "Bottled water 6 x 2L 5.00")
        self.assertEqual((water.count, water.size), (None, "6 x 2L"))
        self.assertEqual(intake.amount_for(water, "litres")[0], "")  # a multipack is never multiplied out
        self.assertEqual(intake.amount_for(water, "bottles")[0], "")
        beans = intake.read_line(2, "Kidney beans 400g 2.40")
        self.assertEqual(intake.amount_for(beans, "kg")[0], "")  # 400 g is never turned into kg
        self.assertEqual(intake.amount_for(beans, "tins"), ("1", "No count on the line, so 1 is filled in. Check it."))
        rolls = intake.read_line(3, "Toilet paper 24pk 12.00")
        self.assertEqual(intake.amount_for(rolls, "rolls")[0], "")

    def test_a_line_with_no_name_is_kept_unread(self):
        for text in ("12.40", "x3", "#### 2.00"):
            with self.subTest(text=text):
                self.assertFalse(intake.read_line(1, text).readable)
        self.assertFalse(intake.read_line(1, "Kidney beans " + "x" * 300).readable)

    def test_payment_card_approval_and_total_lines_are_left_out(self):
        reading = intake.read(RECEIPT)
        self.assertEqual(reading.left_out, 5)
        self.assertEqual([line.text for line in reading.lines],
                         ["Kidney beans 400g x3 2.40", "Rice 2kg 4.50", "Demo snack mix 1.99", "12.40"])
        self.assertNotIn("1111", reading.text)
        self.assertNotIn("998877", reading.text)

    def test_a_line_holding_a_card_number_is_left_out_and_other_long_numbers_are_masked(self):
        reading = intake.read(f"Gift card top up {CARD} 20.00\nMuesli {CARD}\nMuesli bars 4.00")
        self.assertEqual(reading.left_out, 2)  # neither starts like a payment line, but each holds a card number
        self.assertEqual(reading.text, "Muesli bars 4.00")
        reading = intake.read("Muesli bars ref 06200012345678 4.00")
        self.assertEqual(reading.masked, 1)
        self.assertIn("••••5678", reading.text)
        self.assertNotIn("0620001234", reading.text)


class TheCheckPage(IntakeTestCase):
    def test_stock_lists_link_to_the_page_and_it_says_its_promises(self):
        self.assertIn('href="/receipt" data-receipt-link', self.page("/t/stock__items"))
        self.assertIn('href="/receipt" data-receipt-link', self.page("/t/stock__movements"))
        page = self.page("/receipt")
        self.assertIn("<h1>Bring in a receipt</h1>", page)
        self.assertIn("data-no-secrets", page)  # the decision 0146 line
        self.assertIn("Photos of receipts can't be read yet", page)
        self.assertIn(f'name="purchase_date" value="{date.today().strftime("%d/%m/%y")}"', page)  # today, to check

    def test_known_items_are_matched_by_name_and_unknown_ones_wait_for_a_choice(self):
        page = self.check()
        self.assertIn("4 lines read from <bdi>Example Market</bdi>, bought on 05/12/26.", page)
        self.assertIn("2 matched one of your Stock items by name", page)
        self.assertIn("5 payment, card or total lines were left out and are not shown.", page)
        self.assertNotIn("1111", page)
        self.assertNotIn("998877", page)
        form = carried(page)
        self.assertEqual(form["choice_1"], f"item:{self.beans}")
        self.assertEqual(form["amount_1"], "3")
        self.assertEqual(form["choice_2"], f"item:{self.rice}")
        self.assertEqual(form["amount_2"], "2")
        self.assertEqual(form["choice_3"], "review")  # an unknown item is never guessed
        self.assertEqual(form["choice_4"], "skip")  # a line with no name is not sent unless chosen
        self.assertIn("could not be read as a good", page)
        self.assertIn("Read as: <bdi>Kidney beans · 3 · size 400g · price 2.40</bdi>", page)

    def test_the_catalogue_is_offered_but_never_chosen(self):
        page = self.check("Baked beans 420g 1.20")
        self.assertIn("New Stock item: Baked beans", page)
        self.assertIn("Kidney beans (tins)", page)  # a close item of the household's own, offered
        self.assertEqual(carried(page)["choice_1"], "review")

    def test_a_future_date_and_a_shop_with_a_card_number_are_refused_without_echo(self):
        page = self.check(day="05/12/29", status=400)
        self.assertIn("be after today", page)
        page = self.check(shop=f"Example Market {CARD}", status=400)
        self.assertIn("Write only the shop", page)
        self.assertNotIn("4111", page)

    def test_only_payment_lines_says_so(self):
        page = self.check(f"VISA {CARD}\nTOTAL 3.00", status=400)
        self.assertIn("Every line looked like a payment", page)
        self.assertNotIn("4111", page)

    def test_a_chosen_item_with_no_amount_is_held_on_the_page(self):
        page = self.check()
        response = self.send(page, amount_1="")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Type how much you brought home", response.get_data(as_text=True))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 0)


class ThroughReview(IntakeTestCase):
    def test_sent_lines_wait_on_review_and_nothing_is_added_yet(self):
        batch = self.sent(self.check())
        rows = self.rows(batch)
        self.assertEqual([(r["entry_kind"], r["source_row"]) for r in rows], [("record", 1), ("record", 2),
                                                                            ("receipt_line", 3)])
        self.assertEqual(self.quantity(self.beans), 2)
        page = self.page("/review")
        self.assertIn("Your receipt is on Review: 2 rows to check and 1 line to choose an item for.",
                      self.page(f"/review?done=receipt_sent&count=2&lines=1"))
        self.assertIn("data-typed-receipt", page)
        self.assertIn("You typed this receipt from <bdi>Example Market</bdi>, bought on 05/12/26", page)
        self.assertIn("Line 1 would add to", page)
        self.assertIn("As you typed it: <q><bdi>Kidney beans 400g x3 2.40</bdi></q>", page)
        self.assertIn("This line did not match one of your Stock items.", page)
        self.assertIn("Demo snack mix 1.99", page)
        self.assertNotIn("1111", page)
        self.assertEqual(self.conn.execute("SELECT receipt_json FROM core__helper_batches WHERE id = ?",
                                           (batch,)).fetchone()[0],
                         '{"purchase_date": "2026-12-05", "shop_label": "Example Market"}')

    def test_accepting_adds_the_stock_as_the_household_with_no_price(self):
        batch = self.sent(self.check())
        self.accept_all(batch)
        self.assertEqual((self.quantity(self.beans), self.quantity(self.rice)), (5, 3))
        moves = [dict(r) for r in self.conn.execute(f"SELECT * FROM {MOVES} ORDER BY id")]
        self.assertEqual([(m["item"], m["amount"], m["happened_on"]) for m in moves],
                         [(self.beans, 3, "2026-12-05"), (self.rice, 2, "2026-12-05")])
        self.assertEqual({m["price"] for m in moves}, {None})  # the line's price is shown, never saved (0133)
        actors = {r[0] for r in self.conn.execute(f"SELECT actor FROM core__audit WHERE table_name = '{MOVES}'")}
        self.assertEqual(actors, {"person"})

    def test_an_unknown_line_is_chosen_on_review_like_a_helpers(self):
        batch = self.sent(self.check())
        line = self.rows(batch)[2]["id"]
        page = self.page(f"/review/line/{line}")
        self.assertIn("As you typed it from the receipt", page)
        self.post(f"/review/line/{line}/skip")
        self.assertEqual(receipts.outcome(self.conn, batch)["skipped"], 1)

    def test_a_new_item_from_the_catalogue_goes_in_together_with_its_stock_in(self):
        page = self.check("Baked beans 420g x2 1.20")
        batch = self.sent(page, choice_1="new:0", amount_1="2")
        rows = self.rows(batch)
        self.assertEqual([r["table_name"] for r in rows], [ITEMS, MOVES])
        self.assertIn("Added together", self.page("/review"))
        self.accept_all(batch)
        item = self.conn.execute(f"SELECT id, unit, quantity FROM {ITEMS} WHERE name = 'Baked beans'").fetchone()
        self.assertEqual((item["unit"], item["quantity"]), ("tins", 2))

    def test_an_unreadable_line_can_be_sent_as_it_is(self):
        batch = self.sent(self.check(), choice_4="review")
        self.assertEqual(self.rows(batch)[-1]["entry_kind"], "receipt_line")
        self.assertIn("12.40", self.rows(batch)[-1]["source_json"])

    def test_the_same_receipt_twice_is_held_until_the_person_chooses(self):
        text = "Kidney beans 400g x3 2.40\nRice 2kg 4.50"
        first = self.sent(self.check(text))
        page = self.check(text)
        self.assertIn("data-receipt-earlier", page)
        second = self.sent(page)
        self.assertIsNotNone(receipts.held(self.conn, self.registry, second))
        self.assertIn("This may be the same receipt again", self.page("/review"))
        self.assertIn("from a receipt you typed (Example Market)", self.page("/review"))
        self.accept_all(second)
        self.assertEqual(self.quantity(self.beans), 2)  # nothing from the copy was added
        self.post(f"/review/batch/{second}/reject-copy")
        self.accept_all(first)
        self.assertEqual(self.quantity(self.beans), 5)

    def test_undo_takes_off_what_the_acceptance_added(self):
        batch = self.sent(self.check("Kidney beans 400g x3 2.40\nRice 2kg 4.50"))
        response = self.accept_all(batch)
        self.assertEqual(self.quantity(self.beans), 5)
        ids = parse_qs(urlparse(response.headers["Location"]).query).get("u", [])
        self.assertTrue(ids)
        undone = self.client.post("/review/undo", data={"_csrf": self.csrf, "u": ids}, base_url=BASE)
        self.assertIn("done=undone_accepted", undone.headers["Location"])
        self.assertEqual((self.quantity(self.beans), self.quantity(self.rice)), (2, 1))
        self.assertEqual({r["status"] for r in self.rows(batch)}, {"pending"})


class ExampleHouseholds(TempDirTestCase):
    """Each example household brings in one invented receipt for goods it already keeps."""
    RECEIPTS = {"smith": ("Tinned tuna 95g x2 3.00", "Tinned tuna", 6, 8, "05/12/26"),
                "garcia": ("Black beans 15oz x4 4.00", "Black beans", 8, 12, "12/05/26"),
                "taylor": ("Tinned soup 400g x2 2.20", "Tinned soup", 3, 5, "05/12/26")}

    def test_each_household_brings_in_a_receipt(self):
        for household, (line, name, before, after, day) in self.RECEIPTS.items():
            with self.subTest(household=household):
                load_example.load(household, self.tmp / household)
                case = Household(self, self.tmp / household)
                item = case.conn.execute(f"SELECT id FROM {ITEMS} WHERE name = ?", (name,)).fetchone()[0]
                self.assertEqual(case.store.get(ITEMS, item)["quantity"], before)
                response = case.post("/receipt/check", lines=line + "\nTOTAL 9.99", shop="Example shop",
                                     purchase_date=day)
                page = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200, page[:1500])
                self.assertIn("1 matched one of your Stock items by name", page)
                self.assertIn("1 payment, card or total line was left out", page)
                sent = case.post("/receipt/send", **carried(page))
                batch = int(urlparse(sent.headers["Location"]).fragment.removeprefix("batch-"))
                case.post(f"/review/batch/{batch}/accept-all")
                self.assertEqual(case.store.get(ITEMS, item)["quantity"], after)


class Wording(IntakeTestCase):
    def test_other_batches_keep_their_own_names(self):
        self.assertEqual(proposals.author("import", "pantry.csv", None), "Import 'pantry.csv'")
        self.assertEqual(proposals.author("helper", None, "Pantry helper"), "Pantry helper")
        self.assertEqual(proposals.author("import", proposals.TYPED_RECEIPT, None), "Your receipt")
        self.assertEqual(proposals.source_label("/typed-receipt"), "typed-receipt")  # a file can never be one
