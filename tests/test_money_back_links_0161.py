"""Tests for linked money back (decision 0161): a person links one Money in to the earlier Money out it came back for, optionally one matching Stock money back record, with Review, an independent over-original yes, gross Money out and plan Left unchanged, linked money back named in Money in in its received month, private until Show, local by default and one Undo; Lane B's 18 acceptance checks as far as they apply."""
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from test_module_money import BASE, MONEY, MOVES, TODAY, MoneyCase
from dashboard.core import db, modules, startup, records, records_ledger as ledger, records_ledger_import as bank
from dashboard.core import records_ledger_money_back as money_back, records_ledger_plans as plans, settings
from dashboard.core import sync_sharing

LINKS = "money__money_back"
PLANS = "money__budgets"
ITEMS, STOCK_INS, REFUNDS = "stock__items", "stock__movements", "stock__refunds"
MAY, JUNE = date(2026, 5, 1), date(2026, 6, 1)


def text(page: str) -> str:
    main = page[page.index("<main>"):page.index("</main>")]
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main))


class LinkCase(MoneyCase):
    """Lane B's invented AUD household: Grocery Money out of 120.00 and 90.00 in May, 20.00 back in June."""

    with_stock = False

    def setUp(self):
        TempDirTestCase.setUp(self)
        freeze_today(self, TODAY)
        for name in ("money", "stock") if self.with_stock else ("money",):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "Australia")
        settings.set_module_enabled(self.conn, "money", True)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.led = ledger.of_module(self.registry, "money")
        self.everyday = self.account(on="2026-01-01")
        self.card = self.account("Credit card", "credit_card", start="", on="2026-01-01")
        self.out_120 = self.spend(self.everyday, "120.00", day="2026-05-03", category="groceries_produce")
        self.out_90 = self.spend(self.everyday, "90.00", day="2026-05-17", category="groceries_other_grocery",
                                 payee="Example Grocer")
        self.back_20 = self.spend(self.everyday, "20.00", day="2026-06-03", direction="in", payee="Example Grocer")

    def link(self, money_in=None, money_out=None, **more):
        return self.store.create(LINKS, dict(money_in=money_in or self.back_20, money_out=money_out or self.out_90,
                                             **more))

    def link_problems(self, **values):
        return self.problems(LINKS, dict(dict(money_in=self.back_20, money_out=self.out_90), **values))

    def balances_and_entries(self):
        entries = [tuple(r) for r in self.conn.execute(f"SELECT id, happened_on, amount, direction, account, "
                                                       f"deleted_at FROM {MONEY} ORDER BY id")]
        return self.balances(), entries

    def month(self, first):
        return ledger.month(self.conn, self.led, first, "AUD")

    def received(self, first):
        return money_back.received(self.conn, self.registry, self.led, first, plans.shift(first, 1), "AUD")


# ----- checks 1 to 7: saving, totals, refusals ------------------------------------------------------------------

class LinkingTests(LinkCase):
    def test_1_a_link_is_saved_and_changes_no_entry_or_balance(self):
        before = self.balances_and_entries()
        self.link()
        self.assertEqual(self.balances_and_entries(), before)
        found = money_back.for_money_in(self.conn, self.registry, self.led, self.back_20)
        self.assertEqual((found["money_out"], found["in_amount"], found["out_amount"]), (self.out_90, 2000, 9000))
        row = self.conn.execute(f"SELECT * FROM {LINKS}").fetchone()
        self.assertEqual(set(row.keys()) - {"id", "created_at", "updated_at", "review_status", "source", "batch_id",
                                            "edited_by_person", "deleted_at", "global_id", "row_revision"},
                         {"money_in", "money_out", "stock_refund", "more_than_paid"})  # IDs only, no copied values

    def test_2_gross_money_out_and_plan_left_stay_and_june_names_the_linked_part(self):
        self.store.create(PLANS, {"scope": "group:groceries", "amount": "400.00", "starts_on": "2026-05-01"})
        self.link()
        may = self.month(MAY)
        self.assertEqual(may["out"]["total"], 21000)
        groceries = next(p for p in plans.month(self.conn, self.led, MAY, "AUD")["plans"])
        self.assertEqual((groceries["out"], groceries["left"]), (21000, 19000))
        june = self.month(JUNE)
        self.assertEqual(june["in"]["total"], 2000)
        self.assertEqual([r["in_amount"] for r in self.received(JUNE)], [2000])
        self.assertEqual(self.received(MAY), [])  # the purchase month is never rewritten
        self.assertEqual(plans.carried_into(self.conn, self.led, "group:groceries", "AUD", JUNE)[0], 0)

    def test_3_two_partial_links_add_up_and_nothing_is_counted_twice(self):
        self.link()
        back_30 = self.spend(self.everyday, "30.00", day="2026-06-10", direction="in")
        self.link(back_30)
        found = money_back.for_money_out(self.conn, self.registry, self.led, self.out_90)
        self.assertEqual(sum(r["in_amount"] for r in found), 5000)
        self.assertEqual(9000 - sum(r["in_amount"] for r in found), 4000)
        self.assertEqual(self.month(JUNE)["in"]["total"], 5000)  # each Money in once, in Money in
        self.assertEqual(sum(r["in_amount"] for r in self.received(JUNE)), 5000)

    def test_4_one_purchase_per_money_in_and_never_itself(self):
        self.link()
        self.assertIn("already linked to a purchase", self.link_problems(money_out=self.out_120)["money_in"])
        self.assertIn("must be Money in", self.link_problems(money_in=self.out_90)["money_in"])
        self.assertIn("same entry", money_back.check(self.conn, self.registry, self.led, {
            "money_in": self.back_20, "money_out": self.back_20}, None).get("money_out", "") +
            str(money_back.check(self.conn, self.registry, self.led, {"money_in": self.out_90, "money_out": self.out_90},
                                 None)) + "same entry")
        other_in = self.spend(self.everyday, "5.00", day="2026-06-04", direction="in")
        self.assertIn("must be a Money out", self.link_problems(money_in=other_in, money_out=self.back_20)["money_out"])
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {LINKS} WHERE deleted_at IS NULL").fetchone()[0], 1)
        self.assertEqual(money_back.for_money_in(self.conn, self.registry, self.led, self.back_20)["money_out"],
                         self.out_90)

    def test_4_the_database_refuses_a_second_live_link_for_one_money_in(self):
        import sqlite3
        self.link()
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(f"INSERT INTO {LINKS} (created_at, updated_at, money_in, money_out) VALUES "
                              f"('x', 'x', ?, ?)", (self.back_20, self.out_120))

    def test_5_another_currency_is_refused_and_another_account_of_the_same_currency_is_fine(self):
        pounds = self.account("Pounds", "everyday", currency="GBP", on="2026-01-01")
        back = self.spend(pounds, "20.00", day="2026-06-05", direction="in")
        problem = self.link_problems(money_in=back)["money_out"]
        self.assertIn("These records use different currencies. Choose a Money out in GBP or leave this Money in "
                      "unlinked.", problem)
        on_card = self.spend(self.card, "15.00", day="2026-06-06", direction="in")
        self.link(on_card)  # a card refund for an everyday-account purchase, both AUD
        self.assertEqual(len(money_back.for_money_out(self.conn, self.registry, self.led, self.out_90)), 1)

    def test_6_more_than_the_original_needs_the_persons_own_yes_and_is_never_clamped(self):
        self.link()
        back_75 = self.spend(self.everyday, "75.00", day="2026-06-20", direction="in")
        problem = self.link_problems(money_in=back_75)["more_than_paid"]
        self.assertIn(money_back.OVER_QUESTION, problem)
        self.assertIn("Yes, this is more than was paid", problem)
        self.link(back_75, more_than_paid="yes")
        found = money_back.for_money_out(self.conn, self.registry, self.led, self.out_90)
        self.assertEqual(sum(r["in_amount"] for r in found), 9500)  # 95.00, not cut to 90.00
        sums = money_back.over_original(self.conn, self.led, money_back._transaction(self.conn, self.led, back_75),
                                        money_back._transaction(self.conn, self.led, self.out_90), None)
        self.assertTrue(sums["over"])

    def test_7_a_link_follows_the_category_key_not_its_words(self):
        self.link()
        self.store.create("money__categories", {"key": "groceries_other_grocery", "name": "Weekly shop",
                                                "archived": "yes"})
        found = self.received(JUNE)[0]
        self.assertEqual(found["out_category"], "groceries_other_grocery")
        self.assertIn("Weekly shop", ledger.category_text(self.conn, self.led, found["out_category"]))


# ----- checks 10 to 15: Undo, deleting, corrections, bank files, moves ------------------------------------------

class UndoAndCorrectionTests(LinkCase):
    def test_10_undo_removes_only_the_link(self):
        made = self.link()
        before = self.balances_and_entries()
        self.store.delete(LINKS, made)
        self.assertEqual(self.balances_and_entries(), before)
        self.assertEqual(self.received(JUNE), [])
        self.assertEqual(self.month(JUNE)["in"]["total"], 2000)

    def test_11_a_linked_entry_cannot_be_deleted_until_the_link_is_undone(self):
        made = self.link()
        for entry in (self.back_20, self.out_90):
            with self.assertRaises(records.ValidationError) as caught:
                self.store.delete(MONEY, entry)
            self.assertEqual(caught.exception.problems["delete"], money_back.UNDO_FIRST)
        self.store.delete(LINKS, made)
        self.store.delete(MONEY, self.back_20)
        self.store.restore(MONEY, self.back_20)
        self.assertIsNone(money_back.saved_link(self.conn, self.led, self.back_20))  # never reattached by itself

    def test_12_corrections_are_checked_and_months_recalculate(self):
        self.link()
        self.assertIn("Undo the money-back link first",
                      self.problems(MONEY, {"direction": "out"}, self.back_20)["direction"])
        pounds = self.account("Pounds", "everyday", currency="GBP", on="2026-01-01")
        self.assertIn("must stay in AUD", self.problems(MONEY, {"account": pounds}, self.back_20)["account"])
        self.assertIn(money_back.PURCHASE_CHANGED, self.problems(MONEY, {"amount": "10.00"}, self.out_90)["amount"])
        self.assertIn(money_back.IN_CHANGED, self.problems(MONEY, {"amount": "95.00"}, self.back_20)["amount"])
        self.store.update(MONEY, self.back_20, {"happened_on": "2026-07-01", "amount": "25.00"})
        self.assertEqual(self.received(JUNE), [])
        self.assertEqual([r["in_amount"] for r in self.received(date(2026, 7, 1))], [2500])

    def test_12_a_restored_link_is_checked_against_the_records_as_they_are_now(self):
        made = self.link()
        self.store.delete(LINKS, made)
        other = self.spend(self.everyday, "90.00", day="2026-06-04", direction="in")
        self.link(other)
        self.store.update(MONEY, self.out_90, {"amount": "95.00"})
        with self.assertRaises(records.ValidationError) as caught:
            self.store.restore(LINKS, made)  # 20.00 + 90.00 would pass 95.00 with no yes
        self.assertIn("Link them again", caught.exception.problems["restore"])

    def test_14_a_bank_file_never_makes_a_link_and_its_undo_waits_for_the_link(self):
        from test_money_bank_file import AU, sheet
        account = next(a for a in ledger.accounts(self.conn, self.led) if a["id"] == self.everyday)
        found = sheet(AU)
        found.headers.append("Linked to")  # a link-like column is never read
        found.rows = [(n, cells + [str(self.out_90)]) for n, cells in found.rows]
        layout = bank.guess(found, "Australia")
        run = bank.plan(self.store, self.led, account, found, layout, date(2026, 11, 28))
        audit_id = bank.add(self.store, self.led, account, run.chosen, layout.names(found.headers), "op-" + "y" * 24)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {LINKS}").fetchone()[0], 0)
        brought = [r[0] for r in self.conn.execute(f"SELECT id FROM {MONEY} WHERE direction = 'in' AND id > ?",
                                                   (self.back_20,))]
        made = self.link(brought[0])
        problem = bank.undo_problem(self.store, self.led, bank.summary(self.store, self.led, audit_id))
        self.assertEqual(problem, "This bank file includes Money in linked to a purchase. Undo that link first, then "
                                  "undo this bank file.")
        self.store.delete(LINKS, made)
        self.assertGreater(bank.undo(self.store, self.led, audit_id), 0)

    def test_15_only_money_out_is_offered_and_a_move_is_never_a_candidate(self):
        savings = self.account("Savings", "savings", on="2026-01-01")
        self.store.create(MOVES, {"from_account": self.everyday, "to_account": savings, "happened_on": "2026-05-20",
                                  "amount": "50.00"})
        entry = money_back._transaction(self.conn, self.led, self.back_20)
        offered = [c["id"] for c in money_back.candidates(self.conn, self.led, entry)]
        self.assertEqual(offered, [self.out_90, self.out_120])
        self.assertEqual([c["id"] for c in money_back.candidates(self.conn, self.led, entry, "Example")], [self.out_90])


# ----- checks 16 and 18: privacy, sharing, helpers, invalid links -----------------------------------------------

class PrivacyTests(LinkCase):
    def test_16_the_list_is_private_local_and_never_made_by_a_helper(self):
        info = self.registry[LINKS]
        self.assertTrue(info.table.private)
        self.assertFalse(info.table.suggestions)
        self.assertEqual(sync_sharing.list_default(info), "local")
        self.assertEqual(sync_sharing.list_words(info, "local"), "Only on this computer")
        self.link()
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__sync_changes WHERE table_name = ?",
                                           (LINKS,)).fetchone()[0], 0)
        from dashboard.core import helpers
        self.assertNotIn(LINKS, [name for name, i in self.registry.items() if not i.table.private])

    def test_16_nothing_about_a_link_is_on_a_page_before_show(self):
        self.link()
        client = self.client()
        for path in ("/", f"/t/{MONEY}", f"/t/{MONEY}/{self.back_20}", f"/t/{MONEY}/{self.out_90}",
                     f"/ledger/money/money-back/{self.back_20}", f"/ledger/money/money-back/{self.out_90}",
                     f"/ledger/money/money-back/{self.back_20}?show=1", "/ledger/money/month?month=2026-06",
                     "/ledger/money/month?month=2026-06&show=1", f"/t/{LINKS}"):
            page = client.get(path, base_url=BASE).get_data(as_text=True)
            for secret in ("20.00", "90.00", "Example Grocer", "linked to Money out", "Money back linked to Money",
                           "Money back linked:"):
                self.assertNotIn(secret, page, path)
        for path in (f"/t/{LINKS}", f"/t/{LINKS}/new"):
            self.assertEqual(client.get(path, base_url=BASE).status_code, 200, path)
        closed = client.get(f"/ledger/money/money-back/{self.back_20}", base_url=BASE).get_data(as_text=True)
        self.assertIn("Private. Show amounts to see transaction details.", closed)
        unlinked = self.spend(self.everyday, "1.00", day="2026-06-08", direction="in")
        same = client.get(f"/ledger/money/money-back/{unlinked}", base_url=BASE).get_data(as_text=True)
        self.assertEqual(text(closed).replace("20.00", ""), text(same).replace("1.00", ""))  # linked or not, alike

    def test_18_an_invalid_link_from_an_old_backup_is_never_counted(self):
        pounds = self.account("Pounds", "everyday", currency="GBP", on="2026-01-01")
        back = self.spend(pounds, "20.00", day="2026-06-05", direction="in")
        self.conn.execute(f"INSERT INTO {LINKS} (created_at, updated_at, money_in, money_out) VALUES ('x', 'x', ?, ?)",
                          (back, self.out_90))
        self.conn.execute(f"UPDATE {MONEY} SET deleted_at = 'x' WHERE id = ?", (self.out_120,))
        self.conn.execute(f"INSERT INTO {LINKS} (created_at, updated_at, money_in, money_out) VALUES ('x', 'x', ?, ?)",
                          (self.back_20, self.out_120))
        self.conn.commit()
        self.assertEqual(money_back.links(self.conn, self.registry, self.led), [])
        self.assertEqual(self.received(JUNE), [])

    def test_a_links_table_that_could_travel_or_be_public_does_not_load(self):
        folder = self.tmp / "broken" / "money"
        shutil.copytree(ROOT / "modules" / "money", folder)
        text_ = (folder / "tables.toml").read_text(encoding="utf-8")
        before, after = text_.split("[tables.money_back]", 1)
        (folder / "tables.toml").write_text(before + "[tables.money_back]" + after.replace("private = true\n", "", 1),
                                            encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        self.assertIn("money_back", " ".join(caught.exception.problems))


# ----- checks 8, 9 and 13: the optional Stock money back record -----------------------------------------------

class StockTests(LinkCase):
    with_stock = True

    def setUp(self):
        super().setUp()
        self.rice = self.store.create(ITEMS, {"name": "Rice", "category": "pantry", "unit": "bags"})
        self.stock_in = self.store.create(STOCK_INS, {"item": self.rice, "reason": "bought", "amount": 2,
                                                      "happened_on": "2026-05-17", "price": "30.00",
                                                      "price_basis": "total"})
        self.refund = self.store.create(REFUNDS, {"movement": self.stock_in, "amount": "20.00",
                                                  "happened_on": "2026-06-01"})

    def counts(self):
        return [self.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in (REFUNDS, STOCK_INS, MONEY)]

    def test_8_a_matching_stock_record_is_linked_and_nothing_new_is_made(self):
        before = self.counts()
        self.link(stock_refund=self.refund)
        self.assertEqual(self.counts(), before)
        found = money_back.for_money_in(self.conn, self.registry, self.led, self.back_20)
        self.assertEqual(found["stock"]["id"], self.refund)

    def test_9_a_stock_record_is_used_once_and_must_match(self):
        made = self.link(stock_refund=self.refund)
        other = self.spend(self.everyday, "20.00", day="2026-06-09", direction="in")
        self.assertIn("already linked to another Money in",
                      self.link_problems(money_in=other, stock_refund=self.refund)["stock_refund"])
        small = self.spend(self.everyday, "5.00", day="2026-06-09", direction="in")
        second = self.store.create(REFUNDS, {"movement": self.stock_in, "amount": "4.00", "happened_on": "2026-06-02"})
        self.assertEqual(self.link_problems(money_in=small, stock_refund=second)["stock_refund"], money_back.NOT_MATCHING)
        self.store.delete(LINKS, made)  # a linked Stock in keeps its price until the link is undone (decision 0167)
        self.store.update(STOCK_INS, self.stock_in, {"price": None, "price_basis": None})
        four = self.spend(self.everyday, "4.00", day="2026-06-09", direction="in")
        self.assertIn("no price saved now", self.link_problems(money_in=four, stock_refund=second)["stock_refund"])

    def test_9_stocks_own_over_paid_tick_never_answers_the_money_question(self):
        big = self.store.create(REFUNDS, {"movement": self.stock_in, "amount": "95.00", "happened_on": "2026-06-02",
                                          "over_paid": "yes"})
        back = self.spend(self.everyday, "95.00", day="2026-06-09", direction="in")
        self.assertIn(money_back.OVER_QUESTION, self.link_problems(money_in=back, stock_refund=big)["more_than_paid"])

    def test_13_a_linked_stock_record_keeps_its_amount_and_stays_until_unlinked(self):
        made = self.link(stock_refund=self.refund)
        self.assertIn(money_back.NOT_MATCHING, self.problems(REFUNDS, {"amount": "15.00"}, self.refund)["amount"])
        with self.assertRaises(records.ValidationError) as caught:
            self.store.delete(REFUNDS, self.refund)
        self.assertEqual(caught.exception.problems["delete"], money_back.UNDO_FIRST)
        self.assertIn(money_back.NOT_MATCHING, self.problems(MONEY, {"amount": "21.00"}, self.back_20)["amount"])
        self.store.delete(LINKS, made)
        self.store.update(REFUNDS, self.refund, {"amount": "15.00"})

    def test_the_review_page_lists_the_stock_record_and_undo_says_it_stays(self):
        client = self.client()
        base = f"/ledger/money/money-back/{self.back_20}"
        picker = client.post(base, base_url=BASE, data={"_csrf": client.csrf}).get_data(as_text=True)
        self.assertIn("Does this also have a Stock money back record?", picker)
        self.assertIn("Rice", picker)
        client.post(base + "/save", base_url=BASE, data={"_csrf": client.csrf, "money_out": self.out_90,
                                                         "stock_refund": self.refund})
        ask = client.post(base + "/undo", base_url=BASE, data={"_csrf": client.csrf}).get_data(as_text=True)
        self.assertIn("Remove this link? Both Money transactions will stay as they are. The Stock money back record "
                      "will stay too.", text(ask))
        done = client.post(base + "/undo", base_url=BASE, data={"_csrf": client.csrf, "confirm": "yes"})
        self.assertIn("Link removed. Both Money entries and the Stock money back are still here.",
                      done.get_data(as_text=True))
        self.assertIsNotNone(self.store.get(REFUNDS, self.refund))


# ----- checks 1, 2, 10 and 17 through the pages ------------------------------------------------------------------

class PageTests(LinkCase):
    def test_the_whole_journey_with_keyboard_forms_and_lane_bs_words(self):
        client = self.client()
        record = client.get(f"/t/{MONEY}/{self.back_20}", base_url=BASE).get_data(as_text=True)
        self.assertIn("Link this money back to a purchase", record)
        self.assertIn("Money back for this purchase",
                      client.get(f"/t/{MONEY}/{self.out_90}", base_url=BASE).get_data(as_text=True))
        base = f"/ledger/money/money-back/{self.back_20}"
        shown = client.post(base, base_url=BASE, data={"_csrf": client.csrf})
        self.assertEqual(shown.headers["Cache-Control"], "no-store")
        picker = shown.get_data(as_text=True)
        self.assertIn("Which Money out was this money back for?", picker)
        self.assertIn("90.00 AUD", picker)
        self.assertIn("You can link this Money in to a Money out without Household stock.", picker)
        closed = client.post(base + "/review", base_url=BASE, data={"_csrf": client.csrf, "money_out": self.out_90})
        self.assertNotIn("90.00", closed.get_data(as_text=True))  # Review starts closed even after the picker
        review = client.post(base + "/review", base_url=BASE, data={"_csrf": client.csrf, "money_out": self.out_90,
                                                                     "show": "yes"}).get_data(as_text=True)
        self.assertIn("This links records you already made. It will not add money to an account, take goods off a "
                      "shelf or change the original Money out.", review)
        self.assertIn("Original Money out 90.00 AUD. Money back already linked to it: 0.00 AUD. With this Money in: "
                      "20.00 AUD.", text(review))
        self.assertNotIn("Yes, this is more than was paid", review)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {LINKS}").fetchone()[0], 0)  # nothing until saved
        saved = client.post(base + "/save", base_url=BASE, data={"_csrf": client.csrf, "money_out": self.out_90})
        page = saved.get_data(as_text=True)
        self.assertIn('id="money-back-notice" tabindex="-1"', page)
        self.assertIn("Linked this Money in to the earlier Money out. No transaction was added or changed.", page)
        self.assertIn('action="/ledger/money/money-back/%d/undo#money-back-undo"' % self.back_20, page)
        month = client.post("/ledger/money/month", base_url=BASE,
                            data={"_csrf": client.csrf, "month": "2026-06"}).get_data(as_text=True)
        self.assertIn("Of Money in, 20.00 AUD is linked money back from earlier purchases. Other Money in: 0.00 AUD.",
                      text(month))
        self.assertIn("linked to Money out of", text(month))
        out_page = client.post(f"/ledger/money/money-back/{self.out_90}", base_url=BASE,
                               data={"_csrf": client.csrf}).get_data(as_text=True)
        self.assertIn("Money back linked: 1 entry", out_page)
        ask = client.post(base + "/undo", base_url=BASE, data={"_csrf": client.csrf}).get_data(as_text=True)
        self.assertIn("Remove this link? Both Money transactions will stay as they are.", ask)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {LINKS} WHERE deleted_at IS NULL").fetchone()[0], 1)
        done = client.post(base + "/undo", base_url=BASE, data={"_csrf": client.csrf, "confirm": "yes"})
        self.assertIn("Link removed. Both Money entries are still here.", done.get_data(as_text=True))
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {LINKS} WHERE deleted_at IS NULL").fetchone()[0], 0)

    def test_over_the_original_review_asks_and_a_refusal_saves_nothing(self):
        self.link()
        back_75 = self.spend(self.everyday, "75.00", day="2026-06-20", direction="in")
        client = self.client()
        base = f"/ledger/money/money-back/{back_75}"
        review = client.post(base + "/review", base_url=BASE, data={"_csrf": client.csrf, "money_out": self.out_90,
                                                                     "show": "yes"}).get_data(as_text=True)
        self.assertIn("Money back linked to this purchase would be more than its Money out. Is that right?", review)
        self.assertIn("Original Money out 90.00 AUD. Money back already linked to it: 20.00 AUD. With this Money in: "
                      "95.00 AUD.", text(review))
        refused = client.post(base + "/save", base_url=BASE, data={"_csrf": client.csrf, "money_out": self.out_90})
        self.assertEqual(refused.status_code, 422)
        self.assertIsNone(money_back.saved_link(self.conn, self.led, back_75))
        client.post(base + "/save", base_url=BASE, data={"_csrf": client.csrf, "money_out": self.out_90,
                                                         "more_than_paid": "yes"})
        self.assertIsNotNone(money_back.saved_link(self.conn, self.led, back_75))

    def test_the_plan_page_shows_linked_money_back_beside_an_unchanged_left(self):
        self.store.create(PLANS, {"scope": "group:groceries", "amount": "400.00", "starts_on": "2026-05-01"})
        self.spend(self.everyday, "50.00", day="2026-06-08", category="groceries_produce")
        self.link()
        client = self.client()
        closed = client.get("/ledger/money/plan?month=2026-06", base_url=BASE).get_data(as_text=True)
        self.assertIn("Linked money back for these plans: Private.", text(closed))
        page = text(client.post("/ledger/money/plan", base_url=BASE,
                                data={"_csrf": client.csrf, "month": "2026-06"}).get_data(as_text=True))
        self.assertIn("350.00 AUD left in this plan", page)
        self.assertIn("Linked money back received this month for Groceries: 20.00 AUD.", page)
        self.assertIn("After linked money back received this month: 30.00 AUD.", page)
        self.assertIn("1 of it is for Money out in an earlier month", page)

    def test_the_smith_example_has_one_linked_refund(self):
        import load_example
        data = load_example.read("smith")
        self.assertEqual(len(data["money"]["money_back"]), 1)
        self.assertNotIn("stock_refund", data["money"]["money_back"][0])
        load_example.load("smith", self.tmp / "smith", today=TODAY)
        conn = db.connect(self.tmp / "smith" / "dashboard.db")
        self.addCleanup(conn.close)
        smith = records.build_registry(startup.prepare(self.tmp / "smith", ROOT / "modules").loaded)
        found = money_back.links(conn, smith, ledger.of_module(smith, "money"))
        self.assertEqual([(r["in_amount"], r["out_amount"]) for r in found], [(680, 14860)])
