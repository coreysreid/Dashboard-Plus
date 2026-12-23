"""Tests for decision 0210 (part 2): Lane B's Grab list and Receipt entry drafts as regression checks, for the checks no earlier test proved: the example rows resolve to full paths, a linked record's private details never reach a row, a document's copies and a Stock item's batches never move a row, a multibuy price is not read as a good, and a typed receipt and a helper's copy hold each other on Review."""
import io
import re
import zipfile
from datetime import date, datetime, timezone

import load_example
from support import TempDirTestCase
from test_module_grab_list import BASE as G_BASE, GrabListCase, TABLE as GRAB
from test_receipt_intake_0170 import IntakeTestCase, ITEMS, MOVES, carried
from dashboard import __version__
from dashboard.core import db, export, helpers, proposals, receipt_intake as intake, receipts, records, settings, startup
from dashboard.web.app import create_app

DETAIL, PHONE, PRICE, DOC_NOTE = "Invented allergy detail 210", "0491 570 210", "97.31", "Invented document note 210"
PRIVATE_SPOT, ROW_NOTE = "Invented hidden drawer 210", "Invented grab note 210"
LINKED_PRIVATE = (DETAIL, PRICE, "9731", PRIVATE_SPOT, ROW_NOTE)


class GrabExampleTests(TempDirTestCase):
    """Grab list ACCEPTANCE.md checks 1 and 2: the invented rows resolve to the shipped examples' records."""

    def test_the_smith_and_garcia_rows_resolve_and_print_each_reviewed_full_path(self):
        expected = {"smith": {"Pet carrier and lead for Rex": "Car › Car boot", "Family passports": None},
                    "garcia": {"Earthquake go-bag": "Hallway › Hall closet", "Luna and her carrier": "Main bedroom › Under the bed",
                               "Apartment insurance policy": None}}
        for household, paths in expected.items():
            data = self.tmp / household
            load_example.load(household, data, today=date(2026, 6, 1))
            report = startup.prepare(data)
            conn = db.connect(data / "dashboard.db")
            self.addCleanup(conn.close)
            store = records.Records(conn, records.build_registry(report.loaded))
            rows = {r["name"]: r for r in store.every(GRAB)}
            self.assertEqual(len(rows), 4, household)
            for row in rows.values():
                for column, table in (("place", "stock__places"), ("item", "stock__items"),
                                      ("document", "documents__documents"), ("carrier", "people__people")):
                    if row[column] is not None:
                        self.assertIsNone(store.get(table, row[column])["deleted_at"], (household, row["name"]))
            settings.put(conn, "setup.done", True)
            app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
            app.config["PORT"] = 5178
            client = app.test_client()
            client.get("/?key=k", base_url=G_BASE)
            sheet = client.post("/sheet/grab_list/grab_list", base_url=G_BASE,
                                data={"_csrf": app.config["CSRF_TOKEN"], "version": "redacted"}).get_data(as_text=True)
            for name, path in paths.items():
                self.assertIn(name, sheet)
                if path:
                    self.assertIn(path, sheet)
                else:  # a paper's place is kept private on the row, so the printed row has none
                    self.assertIsNotNone(rows[name]["private_place"])
                    self.assertNotIn(rows[name]["private_place"], sheet)
        load_example.load("taylor", self.tmp / "taylor", today=date(2026, 6, 1))  # Taylor does not use the list
        conn = db.connect(self.tmp / "taylor" / "dashboard.db")
        self.addCleanup(conn.close)
        found = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE name = ?", (GRAB,)).fetchone()[0]
        self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {GRAB}").fetchone()[0] if found else 0, 0)


class GrabPrivacyTests(GrabListCase):
    """Grab list checks 3, 4, 6, 8 and 10, and the 0210 sweep: a private record linked from a row."""

    def linked_row(self):
        store = self.store()
        house = self.place("House")
        study = self.place("Study", house)
        jane = self.person("Jane Smith")
        store.update("people__people", jane, {"phone": PHONE})
        store.create("people__important_info", {"person": jane, "kind": "allergy", "detail": DETAIL})
        torch = store.create("stock__items", {"name": "Go-bag torch", "category": "power"})
        store.create(MOVES, {"item": torch, "reason": "bought", "amount": 1, "happened_on": "2026-11-20",
                             "price": PRICE, "price_basis": "total", "currency": "AUD"})
        paper = self.paper("Family papers", study, notes=DOC_NOTE)
        row = self.row("Family papers and torch", priority="first", document=paper, item=torch, carrier=jane,
                       private_place=PRIVATE_SPOT, notes=ROW_NOTE)
        return row, jane, torch, paper, study

    def test_no_page_print_export_or_helper_read_of_a_row_carries_a_linked_records_private_details(self):
        row, jane, torch, paper, _ = self.linked_row()
        client = self.client()
        pages = {path: self.page(path, client) for path in (
            f"/t/{GRAB}", f"/t/{GRAB}/{row}", f"/t/{GRAB}/{row}?mode=edit", "/sheet/grab_list/grab_list", "/",
            "/attention", f"/t/people__people/{jane}", f"/t/stock__items/{torch}", f"/t/documents__documents/{paper}")}
        for path, html in pages.items():
            for secret in LINKED_PRIVATE:
                self.assertNotIn(secret, html, path)
        for printed in (pages["/sheet/grab_list/grab_list"], pages[f"/t/{GRAB}"]):
            for secret in (PHONE, DOC_NOTE, "Study", "allergy"):
                self.assertNotIn(secret, printed)
        files = self.export()
        mine = next(text for name, text in files.items() if name.startswith(GRAB))
        for secret in LINKED_PRIVATE + (PHONE, DOC_NOTE):
            self.assertNotIn(secret, mine)
        _, key = helpers.issue(self.conn, self.data, "Grab reader", "read", ["grab_list", "people", "stock", "documents"])
        auth = {"Authorization": f"Bearer {key}"}
        for path in (f"/api/v1/tables/{GRAB}/records", f"/api/v1/tables/{GRAB}/records/{row}", "/api/v1/attention"):
            body = client.get(path, base_url=G_BASE, headers=auth).get_data(as_text=True)
            for secret in LINKED_PRIVATE:
                self.assertNotIn(secret, body, path)

    def test_the_sheets_title_and_address_hold_no_private_words(self):
        self.linked_row()
        sheet = self.sheet()
        self.assertEqual(re.search(r"<title>(.*?)</title>", sheet, re.S).group(1), "Grab list · Dashboard Plus")
        self.assertEqual(re.findall(r'href="(/sheet[^"]*)"', sheet), [])  # no address names a row or a choice

    def test_same_named_spots_in_two_rooms_print_by_full_path_and_a_moved_room_moves_its_rows(self):
        hall, bedroom, garage = self.place("Hallway"), self.place("Main bedroom"), self.place("Garage")
        hall_closet, bed_closet = self.place("Closet", hall), self.place("Closet", bedroom)
        self.row("Earthquake go-bag", place=hall_closet, priority="first")
        self.row("Spare shoes", place=bed_closet)
        sheet = self.sheet()
        self.assertLess(sheet.index("Earthquake go-bag"), sheet.index("Hallway › Closet"))
        self.assertLess(sheet.index("Spare shoes"), sheet.index("Main bedroom › Closet"))
        self.store().update("stock__places", bedroom, {"inside": garage})
        sheet = self.sheet()
        self.assertIn("Garage › Main bedroom › Closet", sheet)
        self.assertIn("Hallway › Closet", sheet)

    def test_a_documents_copies_and_own_place_never_change_or_print_on_the_row(self):
        store = self.store()
        study, hall = self.place("Study"), self.place("Hall cupboard")
        copy = store.create("documents__copy_places", {"name": "Invented family cloud folder"})
        paper = self.paper("Tenancy agreement", study)
        row = self.row("Tenancy agreement", document=paper, place=hall, priority="first")
        store.update("documents__documents", paper, {"copies": [copy]})
        store.update("documents__documents", paper, {"place": self.place("Garage")})
        saved = self.store().get(GRAB, row)
        self.assertEqual(saved["place"], hall)
        sheet = self.sheet()
        self.assertIn("Hall cupboard", sheet)
        for elsewhere in ("Invented family cloud folder", "Study", "Garage"):
            self.assertNotIn(elsewhere, sheet)

    def test_a_stock_item_with_batches_in_two_places_prints_only_the_rows_own_place(self):
        store = self.store()
        hall, garage = self.place("Hall closet"), self.place("Garage shelf")
        torch = store.create("stock__items", {"name": "Go-bag torch", "category": "power"})
        for where in (hall, garage):
            store.create("stock__lots", {"item": torch, "quantity": 1, "place": where})
        self.row("Torch", item=torch, priority="first")
        sheet = self.sheet()
        self.assertIn("Torch", sheet)
        for guessed in ("Hall closet", "Garage shelf", "Go-bag torch"):
            self.assertNotIn(guessed, sheet)

    def test_a_carrier_is_a_link_to_a_person_and_never_copies_their_phone(self):
        jane = self.person("Jane Smith")
        self.store().update("people__people", jane, {"phone": PHONE})
        row = self.row("Water bottles", carrier=jane)
        self.assertEqual(self.store().get(GRAB, row)["carrier"], jane)
        for html in (self.sheet(), self.page(f"/t/{GRAB}/{row}"), self.page(f"/t/{GRAB}")):
            self.assertIn("Jane Smith", html)
            self.assertNotIn(PHONE, html)
        self.assertEqual(self.store().registry[GRAB].table.columns["carrier"].to, "people.people")


class ReceiptReadingTests(IntakeTestCase):
    """Receipt entry FLOW.md examples 1 to 4 and HELPER_FLOW.md's second check, for a typed receipt (decision 0170)."""

    def read(self, text):
        lines = intake.read(text).lines
        self.assertEqual(len(lines), 1, text)
        return lines[0]

    def test_a_multibuy_price_is_part_of_the_price_and_never_a_good_or_part_of_a_name(self):
        milk = self.read("MILK FULL CRM 2L 2 FOR $7.00")
        self.assertEqual((milk.name, milk.count, milk.measure, milk.price), ("MILK FULL CRM", "2", ("2", "l"), "2 FOR $7.00"))
        alone = self.read("2 FOR $7")
        self.assertFalse(alone.readable)  # shown and left out by default, never a good called "FOR"
        self.assertEqual(intake.default_choice(alone), "skip")
        self.assertEqual(self.read("Dog food for puppies 3.50").name, "Dog food for puppies")
        milk_item = self.store.create(ITEMS, {"name": "Milk", "unit": "cartons", "quantity": 1})
        form = carried(self.check("Milk 2L 2 for $7.00"))
        self.assertEqual((form["choice_1"], form["amount_1"]), (f"item:{milk_item}", "2"))

    def test_the_drafts_regional_lines_read_as_it_says_and_nothing_is_worked_out(self):
        tins = self.read("TOM TINNED 400G  4 @ $1.20  $4.80")
        self.assertEqual((tins.name, tins.count, tins.size), ("TOM TINNED", "4", "400G"))
        bananas = self.read("BANANAS 0.820 KG @ $3.00/KG  $2.46")
        self.assertEqual((bananas.count, bananas.measure), (None, ("0.82", "kg")))
        self.assertEqual(intake.amount_for(bananas, "kg"), ("0.82", None))
        self.assertEqual(intake.amount_for(bananas, "each")[0], "1")  # never 0.82 of a counted item
        cans = self.read("CANNED TOMATOES 4 X 14 OZ $5.00")
        self.assertEqual((cans.count, cans.size), (None, "4 X 14 OZ"))
        self.assertEqual(intake.amount_for(cans, "tins")[0], "")  # a multipack is typed, not multiplied
        self.assertEqual(self.read("COURGETTE 0.450KG £1.35").measure, ("0.45", "kg"))
        tissues = self.read("TISSUES 12PK 3.50")
        self.assertEqual((tissues.count, tissues.size), (None, "12PK"))
        self.assertNotEqual(intake.amount_for(tissues, "packs")[0], "12")

    def test_totals_coupons_discounts_and_refunds_never_reach_review_as_goods(self):
        reading = intake.read("TOTAL 12.40\nCOUPON 1.00\nMULTIBUY -$1.00\nREFUND TISSUES 3.50\nGST 1.10\nSAVINGS 0.50")
        self.assertEqual((reading.lines, reading.left_out), ([], 6))
        batch = self.sent(self.check("Kidney beans 400g x3 2.40\nTOTAL 2.40\nMULTIBUY -$1.00"))
        self.assertEqual([r["source_row"] for r in self.rows(batch)], [1])
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {MOVES}").fetchone()[0], 0)


class TypedAndHelperReceiptTests(IntakeTestCase):
    """DUPLICATE_RECEIPT.md checks 2, 3 and 12 across a typed receipt and a helper's, and the 0210 privacy sweep."""

    TEXT = "Kidney beans 400g x3 2.40\nRice 2kg 4.50"

    def helper_copy(self, key="helper-1"):
        helper, _ = helpers.issue(self.conn, self.data, "Example receipt helper", "suggest", ["stock"])
        return proposals.submit(self.conn, self.registry, helper, {
            "request_key": key, "why": "Invented receipt.", "receipt_context": {"purchase_date": "2026-12-05",
                                                                                "shop_label": "Example Market"},
            "entries": [{"table": MOVES, "values": {"item": self.beans, "reason": "bought", "amount": 3,
                                                    "happened_on": "2026-12-05"}},
                        {"table": MOVES, "values": {"item": self.rice, "reason": "bought", "amount": 2,
                                                    "happened_on": "2026-12-05"}}]})[0]["batch_id"]

    def test_a_typed_receipt_after_a_helpers_copy_warns_on_the_check_page_and_waits_on_review(self):
        first = self.helper_copy()
        page = self.check(self.TEXT)
        self.assertIn("data-receipt-earlier", page)
        second = self.sent(page)
        self.assertIsNone(receipts.held(self.conn, self.registry, first))
        self.assertEqual(receipts.held(self.conn, self.registry, second)["level"], "repeat")
        self.assertIn("by Example receipt helper", self.page("/review"))
        self.accept_all(second)
        self.assertEqual(self.quantity(self.beans), 2)  # held: nothing from this copy was added

    def test_a_helpers_copy_after_a_typed_receipt_waits_and_names_the_typed_one(self):
        self.sent(self.check(self.TEXT))
        second = self.helper_copy()
        self.assertEqual(receipts.held(self.conn, self.registry, second)["level"], "repeat")
        self.assertIn("from a receipt you typed (Example Market)", self.page("/review"))
        self.assertEqual(proposals.accept_batch(self.conn, self.registry, second)[0], 0)
        self.assertEqual(self.quantity(self.beans), 2)

    def test_a_typed_receipts_lines_and_prices_stay_off_stock_the_export_and_every_helper(self):
        batch = self.sent(self.check(self.TEXT))
        self.accept_all(batch)
        moves = [dict(r) for r in self.conn.execute(f"SELECT * FROM {MOVES}")]
        self.assertEqual({m["price"] for m in moves}, {None})
        for move in moves:
            self.assertNotIn("2.40", str(move.get("notes")))
        raw = export.build(self.conn, self.registry, __version__, now=datetime(2026, 12, 6, tzinfo=timezone.utc))
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            text = "\n".join(archive.read(n).decode("utf-8-sig") for n in archive.namelist())
        for typed in ("Kidney beans 400g x3", "2.40", "4.50", "Example Market"):
            self.assertNotIn(typed, text)
        helper, key = helpers.issue(self.conn, self.data, "Pantry helper", "suggest", ["stock"])
        app = create_app("t", lambda: None, startup.prepare(self.data, self.tmp / "modules"), data_dir=self.data,
                         session_key="k")
        app.config["PORT"] = 5170
        client, auth = app.test_client(), {"Authorization": f"Bearer {key}"}
        listed = client.get("/api/v1/batches", base_url="http://127.0.0.1:5170", headers=auth).get_json()
        self.assertEqual(listed["batches"], [])
        self.assertEqual(client.get(f"/api/v1/batches/{batch}", base_url="http://127.0.0.1:5170",
                                    headers=auth).status_code, 404)
