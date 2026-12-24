"""Tests for decision 0210 (part 1): Lane B's Collections and Home inventory drafts as regression checks, for the checks no earlier test proved: private money, notes, serials and evidence absent from the whole HTML of every page in any written form, a sale put back to Owned through a helper's change cleared or kept on Review, 201 belongings under a nested place that moves, and refusals that echo no private value."""
import io
import re
from datetime import date

import load_example
from test_module_collections import ASK, BASE as C_BASE, GROUPS, ITEMS, CollectionsTestCase
from test_module_home_inventory import BASE as H_BASE, TABLE as BELONGINGS, HomeInventoryTestCase
from dashboard.core import db, helpers, proposals, proposals_change, records, startup
from dashboard.web.app import create_app

# Invented private values, each in every way a page could write it: as typed, with a thousands comma, in cents.
C_PAID, C_WORTH, C_SOLD, C_NOTE, C_GROUP_NOTE = "4321.50", "8765.25", "1357.75", "Zebra sentinel note 210", "Gnu note 210"
C_WRITTEN = (C_PAID, "4,321.50", "432150", C_WORTH, "8,765.25", "876525", C_SOLD, "1,357.75", "135775", C_NOTE,
             C_GROUP_NOTE)
SERIAL, H_PAID, RECEIPT, PHOTOS, H_NOTE = ("DEMO-SERIAL-0210", "2468.13", "Invented blue folder 210",
                                          "Invented photo album 210", "Invented inventory note 210")
H_WRITTEN = (SERIAL, H_PAID, "2,468.13", "246813", RECEIPT, PHOTOS, H_NOTE)


def links(html: str) -> set[str]:
    """Every address on this computer that a page links to, without the ones that change something."""
    found = {h.replace("&amp;", "&") for h in re.findall(r'href="(/[^"#]*)"', html)}
    return {h for h in found if not h.startswith("/static") and not re.search(r"/(delete|undo|close)\b", h)}


class CollectionsDraftTests(CollectionsTestCase):
    """Collections ACCEPTANCE.md checks 4, 5, 7, 8 and 9 and NOTES.md core work 1 (decision 0174)."""

    def make(self):
        self.records.update(GROUPS, self.group, {"notes": C_GROUP_NOTE})
        owned = self.item("Blue cottage set", place=self.shelf, bought_for=C_PAID, value_now=C_WORTH, notes=C_NOTE)
        sold = self.item("Red bridge set", status="sold", sold_on="2026-11-20", sold_for=C_SOLD, notes=C_NOTE)
        return owned, sold

    def test_before_show_no_page_reachable_from_home_holds_money_or_notes_in_any_written_form(self):
        owned, sold = self.make()
        client = self.client()
        seen, todo = set(), ["/", f"/t/{ITEMS}", f"/t/{GROUPS}", f"/t/{ITEMS}/{owned}", f"/t/{ITEMS}/{sold}",
                             f"/t/{ITEMS}/{owned}?mode=edit", f"/t/{GROUPS}/{self.group}", f"/t/stock__places/{self.shelf}",
                             "/sheet/collections/collection_list", "/attention", "/to-do", "/settings/export"]
        while todo:
            path = todo.pop()
            if path in seen or not (path.startswith(("/t/collections", "/t/stock__places", "/sheet/collections"))
                                    or path in ("/", "/attention", "/to-do", "/settings/export")):
                continue
            seen.add(path)
            reply = client.get(path, base_url=C_BASE)
            html = reply.get_data(as_text=True)
            for secret in C_WRITTEN:
                self.assertNotIn(secret, html, path)
            todo.extend(links(html) - seen)
        self.assertGreater(len(seen), 12)
        title = re.search(r"<title>(.*?)</title>", self.page(f"/t/{ITEMS}/{owned}", client), re.S).group(1)
        self.assertNotRegex(title, r"\d")

    def test_reload_after_show_closes_it_and_show_is_never_kept_by_the_browser(self):
        owned, _ = self.make()
        client = self.client()
        shown = client.post(f"/t/{ITEMS}/{owned}/reveal", base_url=C_BASE, headers={"Accept": "application/json"},
                            data={"column": "value_now", "_csrf": client.csrf})
        self.assertEqual((shown.get_json()["value"], shown.headers["Cache-Control"]), (C_WORTH, "no-store"))
        again = client.get(f"/t/{ITEMS}/{owned}", base_url=C_BASE)
        self.assertEqual(again.headers["Cache-Control"], "no-store")
        for secret in C_WRITTEN:
            self.assertNotIn(secret, again.get_data(as_text=True))

    def test_a_spreadsheet_and_a_helper_cannot_save_sold_without_a_date_and_say_no_amount(self):
        client = self.client()
        text = f"Collection,Item or set,Still have it?,Sold for\r\nBuilding sets,Imported set,Sold,{C_SOLD}\r\n"
        page = client.post("/settings/import", base_url=C_BASE, data={
            "_csrf": client.csrf, "table": ITEMS, "file": (io.BytesIO(text.encode()), "sets.csv")}).get_data(as_text=True)
        self.assertIn("Sold for is a private detail. Private details can&#39;t be imported in this version.", page)
        found = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', page))
        found.update(match_0="collection", match_1="name", match_2="status", match_3="", _csrf=client.csrf)
        checked = client.post("/settings/import/check", base_url=C_BASE, data=found).get_data(as_text=True)
        self.assertIn("Sold on", checked)
        self.assertIn("0 rows ready", re.sub(r"<[^>]+>", "", checked).replace("No rows ready", "0 rows ready"))
        for secret in (C_SOLD, "1,357.75", "135775"):
            self.assertNotIn(secret, checked)
        helper, _ = helpers.issue(self.conn, self.data, "Collection helper", "suggest", ["collections"])
        with self.assertRaises(proposals.ProposalError) as caught:
            proposals.submit(self.conn, self.registry, helper, {"request_key": "sold-1", "why": "Invented.", "entries": [
                {"table": ITEMS, "values": {"collection": self.group, "name": "Helper set", "status": "sold"}}]})
        self.assertEqual([p["field"] for p in caught.exception.problems], ["sold_on"])
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {ITEMS}").fetchone()[0], 0)

    # ----- a helper's change from Sold back to Owned (NOTES.md core work 1, decisions 0173 and 0174) -------------
    def suggested_owned(self, sold):
        helper, _ = helpers.issue(self.conn, self.data, "Collection helper", "suggest", ["collections"])
        result = proposals.submit(self.conn, self.registry, helper, {
            "request_key": "back-1", "why": "Invented: it came back.", "entries": [
                {"kind": "change", "table": ITEMS, "id": sold, "revision": proposals_change.revision(self.conn, ITEMS, sold),
                 "set": {"status": "owned"}}]})[0]
        return result["proposals"][0]["id"]

    def test_a_helpers_change_back_to_owned_asks_on_review_and_offers_both_answers(self):
        _, sold = self.make()
        self.suggested_owned(sold)
        client = self.client()
        page = self.page("/review", client)
        for words in (ASK, ">Clear the sale date and price<", ">Keep them saved<"):
            self.assertIn(words, page)
        for secret in C_WRITTEN:
            self.assertNotIn(secret, page)
        self.assertNotIn("odometer", page)  # the words fit the question asked
        held = client.post(f"/review/{self.suggested_owned(sold)}/accept", base_url=C_BASE, data={"_csrf": client.csrf})
        self.assertIn("done=check", held.headers["Location"])  # unanswered, nothing is saved
        self.assertEqual(self.get(sold)["status"], "sold")

    def test_clear_on_review_blanks_the_sale_date_and_price_and_undo_puts_them_back(self):
        _, sold = self.make()
        change = self.suggested_owned(sold)
        client = self.client()
        page = self.page("/review", client)
        token = re.search(r'name="_confirm" value="(review-[0-9a-f]+)"', page).group(1)
        answer = client.post(f"/review/{change}/accept", base_url=C_BASE,
                             data={"_csrf": client.csrf, "_confirm": token, "_clear": "sale_reversed"})
        self.assertIn("done=changed", answer.headers["Location"])
        row = self.get(sold)
        self.assertEqual((row["status"], row["sold_on"], row["sold_for"]), ("owned", None, None))
        self.assertEqual(row["notes"], C_NOTE)  # only the sale details are cleared
        latest = [h for h in self.records.history(ITEMS, sold) if h["action"] == "update"][-1]
        self.assertEqual(latest["before"]["sold_on"], "2026-11-20")  # the earlier sale stays in the history
        undo = re.findall(r"u=(\d+)", answer.headers["Location"])
        self.assertTrue(undo)
        undone = client.post("/review/undo", base_url=C_BASE, data={"_csrf": client.csrf, "u": undo})
        self.assertIn("done=undone", undone.headers["Location"])
        row = self.get(sold)
        self.assertEqual((row["status"], row["sold_on"], row["sold_for"]), ("sold", "2026-11-20", 135775))

    def test_keep_on_review_saves_owned_with_the_sale_details_still_there(self):
        _, sold = self.make()
        change = self.suggested_owned(sold)
        client = self.client()
        token = re.search(r'name="_confirm" value="(review-[0-9a-f]+)"', self.page("/review", client)).group(1)
        answer = client.post(f"/review/{change}/accept", base_url=C_BASE, data={"_csrf": client.csrf, "_confirm": token})
        self.assertIn("done=changed", answer.headers["Location"])
        row = self.get(sold)
        self.assertEqual((row["status"], row["sold_on"], row["sold_for"]), ("owned", "2026-11-20", 135775))

    def test_a_clear_asked_for_on_another_change_clears_nothing(self):
        owned, _ = self.make()
        helper, _ = helpers.issue(self.conn, self.data, "Collection helper", "suggest", ["collections"])
        result = proposals.submit(self.conn, self.registry, helper, {
            "request_key": "rename-1", "why": "Invented.", "entries": [
                {"kind": "change", "table": ITEMS, "id": owned,
                 "revision": proposals_change.revision(self.conn, ITEMS, owned), "set": {"name": "Blue cottage, boxed"}}]})[0]
        self.records.update(ITEMS, owned, {"sold_on": "2026-01-02"})  # an Owned item with an old date typed by hand
        change = result["proposals"][0]["id"]
        self.conn.execute("UPDATE core__proposals SET target_revision = ?, before_json = ? WHERE id = ?",
                          (proposals_change.revision(self.conn, ITEMS, owned), '{"name": "Blue cottage set"}', change))
        proposals_change.accept_change(self.conn, self.registry, change, clears=["sale_reversed"])
        row = self.get(owned)
        self.assertEqual((row["name"], row["sold_on"]), ("Blue cottage, boxed", "2026-01-02"))

    # ----- the printed list and places (checks 8 and 9) ------------------------------------------------------
    def test_the_sheet_prints_each_full_place_path_and_a_moved_shelf_its_new_one(self):
        loft = self.records.create("stock__places", {"name": "Loft"})
        other_top = self.records.create("stock__places", {"name": "Top shelf", "inside": loft})
        self.item("Blue cottage set", place=self.shelf)
        self.item("Green tram set", place=other_top)
        sheet = self.page("/sheet/collections/collection_list")
        self.assertIn("Garage › Top shelf", sheet)
        self.assertIn("Loft › Top shelf", sheet)
        self.records.update("stock__places", self.shelf, {"inside": loft})
        sheet = self.page("/sheet/collections/collection_list")
        self.assertEqual(sheet.count("Loft › Top shelf"), 2)
        self.assertNotIn("Garage › Top shelf", sheet)
        self.assertNotIn("Not complete", sheet)

    def test_marking_an_item_sold_keeps_its_private_estimate_and_nothing_shows_or_adds_it(self):
        owned, _ = self.make()
        self.records.update(ITEMS, owned, {"status": "sold", "sold_on": "2026-12-01"})
        self.assertEqual(self.get(owned)["value_now"], 876525)  # kept, not cleared (a question for User 1)
        client = self.client()
        for path in (f"/t/{ITEMS}", f"/t/{ITEMS}/{owned}", "/sheet/collections/collection_list", "/"):
            text = self.page(path, client).lower()
            for secret in C_WRITTEN:
                self.assertNotIn(secret.lower(), text, path)
            for total in ("total value", "estimated value now:", "appraisal value", "insured for"):
                self.assertNotIn(total, text, path)


class HomeInventoryDraftTests(HomeInventoryTestCase):
    """Home inventory ACCEPTANCE.md checks 2, 3, 5, 6, 7, 8 and 10 (decision 0175)."""

    def nested(self):
        kitchen, garage = self.place("Kitchen"), self.place("Garage")
        pantry = self.place("Pantry", kitchen)
        shelf = self.place("Shelf 3", pantry)
        return kitchen, garage, pantry, shelf

    def private(self, room):
        return self.belonging("Laptop", room, serial=SERIAL, paid=H_PAID, receipt_kept=RECEIPT, photos_kept=PHOTOS,
                              notes=H_NOTE, make_model="ExampleBook")

    def test_201_belongings_under_a_nested_place_that_moves_all_print_under_their_new_full_paths(self):
        kitchen, garage, pantry, shelf = self.nested()
        annex = self.place("Kitchen annex")
        with db.transaction(self.conn):
            for n in range(201):
                self.records.create_in(BELONGINGS, {"name": f"Invented belonging {n:03d}",
                                                    "room": (kitchen, pantry, shelf, annex)[n % 4]})
        self.records.update("stock__places", pantry, {"inside": garage})
        sheet = self.sheet()
        headings = [h.strip() for h in re.findall(r'<tr class="group-row"><th[^>]*>([^<]*)', sheet)]
        self.assertEqual(headings, ["Garage › Pantry", "Garage › Pantry › Shelf 3", "Kitchen", "Kitchen annex"])
        self.assertEqual(len(re.findall(r"Invented belonging \d{3}", sheet)), 201)
        self.assertEqual(sheet.count("Invented belonging 200"), 1)
        self.assertIn("201 belongings", sheet)
        self.assertNotIn("Not complete", sheet)
        self.assertNotIn("Kitchen › Pantry", sheet)

    def test_the_record_page_and_the_list_show_the_full_path(self):
        *_, shelf = self.nested()
        mixer = self.belonging("Stand mixer", shelf)
        self.assertIn("Kitchen › Pantry › Shelf 3", self.page(f"/t/{BELONGINGS}/{mixer}"))
        self.assertIn("Kitchen › Pantry › Shelf 3", self.page(f"/t/{BELONGINGS}"))

    def test_before_show_no_page_reachable_from_home_holds_a_serial_paid_or_evidence(self):
        *_, shelf = self.nested()
        laptop = self.private(shelf)
        client = self.client()
        seen, todo = set(), ["/", f"/t/{BELONGINGS}", f"/t/{BELONGINGS}/{laptop}", f"/t/{BELONGINGS}/{laptop}?mode=edit",
                             f"/t/stock__places/{shelf}", "/sheet/home_inventory/claim_list", "/attention", "/to-do",
                             "/settings/export"]
        while todo:
            path = todo.pop()
            if path in seen or not (path.startswith(("/t/home_inventory", "/t/stock__places", "/sheet/"))
                                    or path in ("/", "/attention", "/to-do", "/settings/export")):
                continue
            seen.add(path)
            html = client.get(path, base_url=H_BASE).get_data(as_text=True)
            for secret in H_WRITTEN:
                self.assertNotIn(secret, html, path)
            todo.extend(links(html) - seen)
        self.assertGreater(len(seen), 8)

    def test_a_blank_paid_amount_stays_blank_and_is_never_called_a_value(self):
        mixer = self.belonging("Stand mixer", self.place("Kitchen"))
        client = self.client()
        shown = client.post(f"/t/{BELONGINGS}/{mixer}/reveal", base_url=H_BASE, headers={"Accept": "application/json"},
                            data={"column": "paid", "_csrf": client.csrf}).get_json()
        self.assertEqual(shown["value"], "")
        self.assertNotIn("0.00", self.page(f"/t/{BELONGINGS}/{mixer}", client))
        self.assertIn("This is not its current value or an insurer&#39;s payment estimate.",
                      self.page(f"/t/{BELONGINGS}/new", client))
        sheet = self.sheet().lower()
        for claim in ("current value", "replacement cost", "insurer", "worth now"):
            self.assertNotIn(claim, sheet)

    def test_a_changed_room_and_cost_show_on_a_fresh_sheet_the_export_has_the_room_and_printing_writes_nothing(self):
        kitchen, garage, *_ = self.nested()
        laptop = self.private(kitchen)
        history = self.conn.execute("SELECT COUNT(*) FROM core__audit").fetchone()[0]
        self.sheet()
        self.sheet()
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__audit").fetchone()[0], history)
        self.records.update(BELONGINGS, laptop, {"room": garage, "paid": "2500.00"})
        sheet = self.sheet()
        self.assertLess(sheet.index("Garage"), sheet.index("Laptop"))
        exported = self.export()[f"{BELONGINGS}.csv"]
        self.assertIn("Garage", exported)
        for secret in H_WRITTEN + ("2500", "2,500"):
            self.assertNotIn(secret, exported)
            self.assertNotIn(secret, sheet)

    def test_deleting_a_place_that_holds_a_belonging_is_refused_in_plain_words(self):
        study = self.place("Study")
        self.belonging("Desk lamp", study)
        client = self.client()
        reply = client.post(f"/t/stock__places/{study}/delete", base_url=H_BASE, data={"_csrf": client.csrf})
        self.assertEqual(reply.status_code, 409)
        self.assertIn("These still point at it: 1 in Belongings. Change or delete those first.",
                      reply.get_data(as_text=True))
        self.assertIsNotNone(self.records.get("stock__places", study))

    def test_the_form_says_names_and_places_reach_helpers_and_the_private_fields_do_not(self):
        form = self.page(f"/t/{BELONGINGS}/new")
        self.assertIn("Names can appear on ordinary lists and to connections you allow to read this module.", form)
        self.assertIn("Places can appear on ordinary lists and to connections you allow to read this module.", form)
        self.assertIn("left off the Home inventory sheet and the spreadsheet export, and never given to a connection", form)
        laptop = self.private(self.place("Study"))
        _, key = helpers.issue(self.conn, self.data, "Inventory reader", "read", ["home_inventory", "stock"])
        client, auth = self.client(), {"Authorization": f"Bearer {key}"}
        for path in (f"/api/v1/tables/{BELONGINGS}/records", f"/api/v1/tables/{BELONGINGS}/records/{laptop}",
                     "/api/v1/tables", "/api/v1/attention"):
            body = client.get(path, base_url=H_BASE, headers=auth).get_data(as_text=True)
            for secret in H_WRITTEN:
                self.assertNotIn(secret, body, path)
        spec = next(t for t in client.get("/api/v1/tables", base_url=H_BASE, headers=auth).get_json()["tables"]
                    if t["table"] == BELONGINGS)
        self.assertEqual([c["name"] for c in spec["columns"]], ["name", "room", "quantity", "make_model", "bought_on"])
        self.assertEqual(spec["private_columns_left_out"], 5)  # how many, never which values


class ExampleSheetTests(HomeInventoryTestCase):
    """Home inventory check 10: an ordinary sheet of another list never carries the inventory."""

    def test_no_other_printed_sheet_of_the_smith_example_lists_a_belonging(self):
        data = self.tmp / "smith"
        load_example.load("smith", data, today=date(2026, 6, 1))
        report = startup.prepare(data)
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        from dashboard.core import settings
        settings.put(conn, "setup.done", True)
        app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
        app.config["PORT"] = 5175
        client = app.test_client()
        client.get("/?key=k", base_url=H_BASE)
        printed = 0
        for module in report.loaded:
            for sheet in module.sheets:
                if module.name == "home_inventory":
                    continue
                html = client.post(f"/sheet/{module.name}/{sheet['name']}", base_url=H_BASE, data={
                    "_csrf": app.config["CSRF_TOKEN"], "version": "redacted"}).get_data(as_text=True)
                printed += 1
                for belonging in ("Family laptop", "Stand mixer", "DEMO-SMITH-LAPTOP-01"):
                    self.assertNotIn(belonging, html, sheet["name"])
        self.assertGreater(printed, 3)
        mine = client.post("/sheet/home_inventory/claim_list", base_url=H_BASE, data={
            "_csrf": app.config["CSRF_TOKEN"], "version": "redacted"}).get_data(as_text=True)
        self.assertIn("Family laptop", mine)
        self.assertNotIn("DEMO-SMITH-LAPTOP-01", mine)
        rows = records.Records(conn, records.build_registry(report.loaded)).every(BELONGINGS)
        self.assertEqual(len(rows), 3)
