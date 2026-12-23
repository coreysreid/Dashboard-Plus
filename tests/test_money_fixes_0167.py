"""Tests for decision 0167: short labelled account numbers and Account# headings never reach a bank file's Review or a saved payee, the helper guide says where suggestions go and keeps its Never list when nothing can be used, and a money-back link refuses pending records, a cleared Stock price and a later purchase."""
import base64
import dataclasses
import io
import json
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from test_module_money import BASE, MONEY
from test_money_bank_file import BankCase
from test_money_back_links_0161 import LINKS, REFUNDS, STOCK_INS, ITEMS, LinkCase
from dashboard.connector import tools
from dashboard.core import db, fraud_guard, helpers, records, records_ledger_import as bank, settings, startup
from dashboard.core import records_ledger_money_back as money_back
from dashboard.web import helper_guide
from dashboard.web.app import create_app

LAYOUTS = "money__bank_layouts"
# Invented values only: a seven-digit account and a mixed reference that must never be kept.
SHORT, MIXED = "7314567", "ZQ7314567"


def form_of(page: str) -> dict:
    """Every input of the preview form as a browser would send it (ticked boxes only)."""
    fields = {}
    for tag in re.findall(r"<(?:input|select)[^>]*>", page):
        name = re.search(r'name="([^"]+)"', tag)
        if not name or 'type="file"' in tag:
            continue
        if ('type="checkbox"' in tag or 'type="radio"' in tag) and "checked" not in tag:
            continue
        value = re.search(r'value="([^"]*)"', tag)
        fields[name.group(1)] = value.group(1) if value else ""
    for name, body in re.findall(r'<select id="[^"]+" name="([^"]+)">(.*?)</select>', page, re.S):
        chosen = re.search(r'<option value="([^"]*)" selected', body)
        fields[name] = chosen.group(1) if chosen else ""
    return fields


# ----- 1. a bank file's short labelled numbers and Account# headings ---------------------------------------------

class ImportPrivacyTests(BankCase):
    def test_linking_and_hyphenated_labels_leave_the_whole_cell_out(self):
        for value in (f"Account-number {SHORT}", f"Acct. No. {SHORT}", f"Account no is {SHORT}",
                      f"Acc-No {SHORT}", f"acct-no.{SHORT}", f"Account reference number {SHORT} sample shop",
                      f"Account holder no. {SHORT}", f"Account-# {SHORT}"):
            self.assertEqual(fraud_guard.mask_for_import(value), (fraud_guard.DETAILS_LEFT_OUT, True), value)
        for kept in ("Card fee 12", "Sample grocer card 3 items", "Paid by IBAN transfer", "Bus fare 20/11/26"):
            self.assertEqual(fraud_guard.mask_for_import(kept), (kept, False), kept)

    def test_a_labelled_iban_piece_is_left_out_too(self):
        for value in ("IBAN ZZ12 3456", "Iban: zz12", "IBAN no. 3456 7890"):
            self.assertEqual(fraud_guard.mask_for_import(value)[0], fraud_guard.DETAILS_LEFT_OUT, value)

    def test_a_heading_ending_in_a_hash_is_left_out_with_its_mixed_cells(self):
        for heading in ("Account#", "Account #", "Account-#", "Account.No", "Card#"):
            found = bank.read(f"Date,Description,Amount,{heading}\n20/11/26,Sample shop,-12.50,{MIXED}\n"
                              f"21/11/26,Sample cafe,-4.00,\n".encode("utf-8"))
            self.assertEqual(found.headers, ["Date", "Description", "Amount"], heading)
            self.assertEqual(found.left_out, [bank.LEFT_OUT_HEADING])
            self.assertNotIn(MIXED, found.carried())
            self.assertNotIn(heading, found.carried())
        for heading in ("Description", "Account", "Accounting note", "Reference"):
            self.assertFalse(bank.left_out_heading(heading), heading)

    def test_a_numbers_only_column_with_blanks_is_still_left_out(self):
        found = bank.read(b"Date,Description,Amount,Other\n20/11/26,Sample shop,-12.50,7314567\n"
                          b"21/11/26,Sample cafe,-4.00,\n")
        self.assertEqual(found.headers, ["Date", "Description", "Amount"])

    def test_a_forged_heading_is_never_remembered_as_a_layout(self):
        layout = bank.Layout(date=0, description=1, amounts="one", amount=2)
        self.assertEqual(layout.names(["Date", "Account#", "Amount"])["description_column"], "")
        self.assertEqual(layout.names(["Date", "Details", "Amount"])["description_column"], "Details")

    def test_the_whole_upload_check_again_and_add_keep_nothing_of_either_shape(self):
        client = self.client()
        url = f"/ledger/money/account/{self.everyday}/bring-in"
        client.post(url + "/show", base_url=BASE, data={"_csrf": client.csrf})
        contents = (f"Date,Description,Amount,Account#\n"
                    f"20/11/26,Account-number {SHORT} sample shop,-12.50,{MIXED}\n"
                    f"21/11/26,Acct. No. {SHORT},-4.00,\n"
                    f"22/11/26,Sample cafe,-3.50,{MIXED}\n").encode("utf-8")
        page = client.post(url + "/read", base_url=BASE, content_type="multipart/form-data", data={
            "_csrf": client.csrf, "shown": "1", "file": (io.BytesIO(contents), "example.csv")}).get_data(as_text=True)
        fields = form_of(page)
        for step in ("read", "check"):
            carried = base64.b64decode(fields["data"]).decode("utf-8")
            for secret in (SHORT, "731 4567", MIXED, "Account#"):
                self.assertNotIn(secret, page, step)
                self.assertNotIn(secret, carried, step)
            if step == "read":
                page = client.post(url + "/check", base_url=BASE, data=fields).get_data(as_text=True)
                fields = form_of(page)
        self.assertEqual(client.post(url + "/add", base_url=BASE, data=fields).status_code, 302)
        payees = [r[0] for r in self.conn.execute(f"SELECT payee FROM {MONEY} WHERE deleted_at IS NULL ORDER BY id")]
        self.assertEqual(payees, [fraud_guard.DETAILS_LEFT_OUT, fraud_guard.DETAILS_LEFT_OUT, "Sample cafe"])
        stored = "\n".join(str(tuple(row)) for table in (MONEY, LAYOUTS, "core__audit")
                           for row in self.conn.execute(f"SELECT * FROM {table}"))
        for secret in (SHORT, MIXED, "Account#"):
            self.assertNotIn(secret, stored)


# ----- 2. the helper guide's wording -------------------------------------------------------------------------------

class HelperGuideTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, date(2026, 11, 28))
        for name in ("money", "stock"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        settings.set_module_enabled(self.conn, "money", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = 5167
        self.client = app.test_client()

    def guide(self, access, parts):
        helper, key = helpers.issue(self.conn, self.data, f"Helper {access} {'-'.join(parts)}", access, parts)
        answer = self.client.get("/api/v1/guide", base_url="http://127.0.0.1:5167",
                                 headers={"Authorization": f"Bearer {key}"})
        self.assertEqual(answer.status_code, 200)
        return helper, answer.get_json()["text"]

    def test_a_money_only_suggest_helper_is_never_told_to_suggest_into_every_list(self):
        _helper, text = self.guide("suggest", ["money"])
        doing = text.split("WHAT THIS CONNECTION MAY DO", 1)[1].split("LISTS YOU MAY USE", 1)[0]
        self.assertNotIn("suggest new records in them", text)
        self.assertNotIn(tools.SUGGEST_WHERE, doing)
        self.assertIn(tools.NONE_TAKE_SUGGESTIONS, doing)
        self.assertIn("Connections cannot add to Money; ask the household.", text)

    def test_a_mixed_suggest_helper_is_told_only_the_marked_lists_take_suggestions(self):
        _helper, text = self.guide("suggest", ["money", "stock"])
        doing = text.split("WHAT THIS CONNECTION MAY DO", 1)[1].split("LISTS YOU MAY USE", 1)[0]
        self.assertIn(tools.SUGGEST_WHERE, doing)
        self.assertIn("you may suggest new records here", text)

    def test_a_helper_whose_parts_are_switched_off_keeps_the_never_list_and_hears_why(self):
        _helper, before = self.guide("suggest", ["money"])
        settings.set_module_enabled(self.conn, "money", False)
        key = helpers.issue(self.conn, self.data, "Switched off helper", "read", ["money"])[1]
        text = self.client.get("/api/v1/guide", base_url="http://127.0.0.1:5167",
                               headers={"Authorization": f"Bearer {key}"}).get_json()["text"]
        self.assertIn("switched off at the moment", text)
        self.assertNotIn("has not been given any part", text)
        self.assertIn("NEVER GIVEN TO A CONNECTION", text)
        self.assertIn("Connections cannot add to Money; ask the household.", text.split("NEVER GIVEN TO A CONNECTION", 1)[1])

    def test_a_helper_never_given_a_part_is_told_so_with_the_never_list(self):
        helper, _text = self.guide("read", ["stock"])
        empty = dataclasses.replace(helper, modules=[])
        with self.client.application.app_context():
            text = helper_guide.guide_text(self.conn, records.build_registry(self.report.loaded), empty)
        self.assertIn("has not been given any part of the records yet", text)
        self.assertIn("NEVER GIVEN TO A CONNECTION", text)

    def test_the_connector_and_the_published_description_carry_the_same_words(self):
        from dashboard.web.api import OPENAPI_FILE
        published = json.loads(OPENAPI_FILE.read_text(encoding="utf-8"))
        for words in (tools.SUGGEST_WHERE, tools.EMPTY_GUIDE):
            self.assertIn(words, tools.BY_NAME["dashboard_how_to_help"].description)
            self.assertIn(words, published["paths"]["/api/v1/guide"]["get"]["description"])
        self.assertIn(tools.SUGGEST_WHERE, tools.BY_NAME["dashboard_suggest_new_records"].description)
        self.assertIn(tools.SUGGEST_WHERE, published["paths"]["/api/v1/proposals"]["post"]["description"])


# ----- 3. linked money back keeps to saved records, a priced Stock in and an earlier purchase ---------------------

def wait(case, table, record_id):
    """Put a record back on Review, as a suggestion still waiting is (invented; no helper adds to Money)."""
    case.conn.execute(f"UPDATE {table} SET review_status = 'pending' WHERE id = ?", (record_id,))
    case.conn.commit()


class PendingAndDateTests(LinkCase):
    def test_a_money_in_or_out_still_waiting_on_review_cannot_be_linked(self):
        wait(self, MONEY, self.back_20)
        self.assertEqual(self.link_problems()["money_in"], money_back.WAITING)
        self.conn.execute(f"UPDATE {MONEY} SET review_status = 'confirmed' WHERE id = ?", (self.back_20,))
        wait(self, MONEY, self.out_90)
        self.assertEqual(self.link_problems()["money_out"], money_back.WAITING)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {LINKS}").fetchone()[0], 0)

    def test_a_later_purchase_is_not_offered_and_is_refused_calmly(self):
        later = self.spend(self.everyday, "40.00", day="2026-07-02", category="groceries_produce")
        same_day = self.spend(self.everyday, "25.00", day="2026-06-03", category="groceries_produce")
        entry = money_back._transaction(self.conn, self.led, self.back_20)
        offered = [c["id"] for c in money_back.candidates(self.conn, self.led, entry)]
        self.assertNotIn(later, offered)
        self.assertIn(same_day, offered)
        self.assertEqual(self.link_problems(money_out=later)["money_out"], money_back.LATER)
        made = self.link(money_out=same_day)
        self.store.delete(LINKS, made)
        self.store.restore(LINKS, made)  # Undo of an unlink still puts it back
        self.assertEqual(money_back.for_money_in(self.conn, self.registry, self.led, self.back_20)["money_out"],
                         same_day)

    def test_moving_a_linked_entry_out_of_order_waits_for_the_link_to_be_undone(self):
        made = self.link()
        self.assertIn(money_back.UNDO_FIRST,
                      self.problems(MONEY, {"happened_on": "2026-05-10"}, self.back_20)["happened_on"])
        self.assertIn(money_back.UNDO_FIRST,
                      self.problems(MONEY, {"happened_on": "2026-06-20"}, self.out_90)["happened_on"])
        self.store.update(MONEY, self.back_20, {"happened_on": "2026-06-25"})  # still after its purchase: fine
        self.store.delete(LINKS, made)
        self.store.update(MONEY, self.out_90, {"happened_on": "2026-06-30"})  # unlinked: any day
        self.assertEqual(self.conn.execute(f"SELECT happened_on FROM {MONEY} WHERE id = ?",
                                           (self.out_90,)).fetchone()[0], "2026-06-30")


class StockSideTests(LinkCase):
    with_stock = True

    def setUp(self):
        super().setUp()
        self.rice = self.store.create(ITEMS, {"name": "Sample rice", "category": "pantry", "unit": "bags"})
        self.stock_in = self.store.create(STOCK_INS, {"item": self.rice, "reason": "bought", "amount": 2,
                                                      "happened_on": "2026-05-17", "price": "30.00",
                                                      "price_basis": "total"})
        self.refund = self.store.create(REFUNDS, {"movement": self.stock_in, "amount": "20.00",
                                                  "happened_on": "2026-06-01"})

    def test_a_stock_record_still_waiting_on_review_is_neither_offered_nor_linked(self):
        for table, record_id in ((REFUNDS, self.refund), (STOCK_INS, self.stock_in)):
            wait(self, table, record_id)
            self.assertEqual(money_back.stock_choices(self.conn, self.registry, self.led, "AUD", self.back_20), [])
            self.assertIn("waiting on Review", self.link_problems(stock_refund=self.refund)["stock_refund"])
            self.conn.execute(f"UPDATE {table} SET review_status = 'confirmed' WHERE id = ?", (record_id,))
        self.link(stock_refund=self.refund)
        wait(self, REFUNDS, self.refund)  # however it got there, a waiting record is never counted with the link
        self.assertIsNone(money_back.for_money_in(self.conn, self.registry, self.led, self.back_20)["stock"])

    def test_a_linked_stock_ins_price_can_be_corrected_but_not_cleared_until_unlinked(self):
        made = self.link(stock_refund=self.refund)
        problem = self.problems(STOCK_INS, {"price": None, "price_basis": None}, self.stock_in)
        self.assertIn(money_back.UNDO_FIRST, problem["price"])
        self.store.update(STOCK_INS, self.stock_in, {"price": "32.00", "price_basis": "total"})
        self.assertEqual(money_back.for_money_in(self.conn, self.registry, self.led, self.back_20)["stock"]["id"],
                         self.refund)
        self.store.delete(LINKS, made)
        self.store.update(STOCK_INS, self.stock_in, {"price": None, "price_basis": None})
        self.assertIn("no price saved now", self.link_problems(stock_refund=self.refund)["stock_refund"])

    def test_a_stock_in_without_a_price_is_never_counted_with_a_link(self):
        self.link(stock_refund=self.refund)
        self.conn.execute(f"UPDATE {STOCK_INS} SET price = NULL, paid_total = NULL WHERE id = ?", (self.stock_in,))
        found = money_back.for_money_in(self.conn, self.registry, self.led, self.back_20)
        self.assertIsNotNone(found)  # the Money link itself stays and counts
        self.assertIsNone(found["stock"])
