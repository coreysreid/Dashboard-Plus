"""Tests for Money's Bring in from a bank file (decision 0150): reading in memory, screening every cell, the column layout, dates both ways, signs, likely repeats across overlapping files, limits, one Undo, nothing of the file kept and the layout remembered per account."""
import base64
import io
import re

from support import ROOT
from test_module_money import ACCOUNTS, BASE, MONEY, MOVES, MoneyCase
from dashboard.core import fraud_guard, modules, records_ledger_import as bank, sync_sharing
from dashboard.web.csv_import import UploadRequest

FILES = ROOT / "tests" / "bank_files"
AU, AU_LATER = FILES / "au-everyday-signed-ddmm.csv", FILES / "au-everyday-later-overlap.csv"
US, UK = FILES / "us-checking-debit-credit-mmdd.csv", FILES / "uk-current-signed-balance.csv"
LAYOUTS = "money__bank_layouts"
FULL_CARD, FULL_ACCOUNT = "4111111111111111", "98765432"


def sheet(path):
    return bank.read(path.read_bytes())


class BankCase(MoneyCase):
    def setUp(self):
        super().setUp()
        self.everyday = self.account(start="1000.00", on="2026-10-01")
        self.acc = self.find_account(self.everyday)

    def find_account(self, account_id):
        from dashboard.core import records_ledger as ledger
        return next(a for a in ledger.accounts(self.conn, self.led) if a["id"] == account_id)

    def plan(self, path=AU, layout=None, ticks=None, categories=None, account=None, country="Australia"):
        found = sheet(path)
        layout = layout or bank.guess(found, country)
        return bank.plan(self.store, self.led, account or self.acc, found, layout, self.today(), ticks, categories)

    def today(self):
        from test_module_money import TODAY
        return TODAY

    def bring_in(self, path=AU, **more):
        found = sheet(path)
        layout = bank.guess(found, "Australia")
        run = bank.plan(self.store, self.led, self.acc, found, layout, self.today(), **more)
        return bank.add(self.store, self.led, self.acc, run.chosen, layout.names(found.headers), "op-" + "x" * 20 +
                        path.stem[:10]), run

    def saved(self):
        return [dict(r) for r in self.conn.execute(
            f"SELECT happened_on, direction, amount, payee, category FROM {MONEY} WHERE deleted_at IS NULL ORDER BY id")]


class ReadingTests(BankCase):
    def test_au_signed_amount_day_first_with_the_account_number_column_left_out(self):
        found = sheet(AU)
        self.assertEqual(found.headers, ["Date", "Description", "Amount"])
        self.assertEqual(found.left_out, [bank.LEFT_OUT_HEADING])
        layout = bank.guess(found, "Australia")
        self.assertEqual((layout.date, layout.description, layout.amounts, layout.amount, layout.order),
                         (0, 1, "one", 2, "dmy"))
        rows = self.plan().rows
        self.assertEqual((rows[0].day, rows[0].direction, rows[0].cents), ("2026-11-01", "out", 2400))
        self.assertEqual((rows[5].day, rows[5].direction, rows[5].cents), ("2026-11-14", "in", 125000))

    def test_us_separate_debit_and_credit_month_first(self):
        found = sheet(US)
        self.assertEqual(found.left_out, [bank.LEFT_OUT_HEADING])
        layout = bank.guess(found, "Australia")  # the file's own dates say month first (11/13), whatever the country
        self.assertEqual((layout.amounts, layout.money_in, layout.money_out, layout.order), ("two", 3, 2, "mdy"))
        rows = self.plan(US, layout).rows
        self.assertEqual([(r.day, r.direction, r.cents) for r in rows],
                         [("2026-11-02", "out", 450), ("2026-11-13", "in", 150000), ("2026-11-20", "out", 6210),
                          ("2026-11-25", "out", 11800)])  # 0.00 in the other column means nothing

    def test_uk_signed_amount_with_a_balance_column_never_brought_in(self):
        found = sheet(UK)
        layout = bank.guess(found, "United Kingdom")
        self.assertEqual((layout.date, layout.description, layout.amount, layout.order), (0, 2, 3, "dmy"))
        self.assertEqual([r.cents for r in self.plan(UK, layout).rows], [320, 14200, 2000, 999])
        self.assertEqual(sum(1 for r in self.plan(UK, layout).rows if r.direction == "in"), 1)

    def test_a_file_without_headings_is_read_from_its_first_row(self):
        found = bank.read(b"03/11/2026,-3.50,SAMPLE BUS FARE,996.50\n04/11/2026,-1.00,SAMPLE SHOP,995.50\n")
        self.assertTrue(found.no_headings)
        self.assertEqual(len(found.rows), 2)
        layout = bank.guess(found, "Australia")
        self.assertEqual((layout.date, layout.amount, layout.description), (0, 1, 2))

    def test_windows_letters_and_semicolons_are_understood(self):
        found = bank.read("Date;Description;Amount\n03/11/2026;CAFÉ EXAMPLE;-3,50\n".encode("cp1252"))
        self.assertEqual(found.rows[0][1][1], "CAFÉ EXAMPLE")
        self.assertEqual(self.plan_of(found).rows[0].cents, 350)

    def plan_of(self, found):
        return bank.plan(self.store, self.led, self.acc, found, bank.guess(found, "Australia"), self.today())


class DateTests(BankCase):
    def test_dates_both_ways_and_in_words(self):
        self.assertEqual(bank.parse_date("03/11/2026", "dmy"), "2026-11-03")
        self.assertEqual(bank.parse_date("03/11/2026", "mdy"), "2026-03-11")
        self.assertEqual(bank.parse_date("3-11-26", "dmy"), "2026-11-03")
        self.assertEqual(bank.parse_date("2026-11-03", "mdy"), "2026-11-03")  # year first reads the same
        self.assertEqual(bank.parse_date("3 Nov 2026", "mdy"), "2026-11-03")
        self.assertEqual(bank.parse_date("03-Nov-26", "dmy"), "2026-11-03")
        self.assertEqual(bank.parse_date("Nov 3, 2026", "dmy"), "2026-11-03")
        self.assertEqual(bank.parse_date("03/11/2026 14:05", "dmy"), "2026-11-03")
        with self.assertRaises(ValueError) as caught:
            bank.parse_date("13/11/2026", "mdy")
        self.assertIn("not a real date read as MM/DD/YYYY", str(caught.exception))
        with self.assertRaises(ValueError):
            bank.parse_date("03/11/2026", "ymd")

    def test_the_wrong_order_explains_each_row_in_plain_words(self):
        found = sheet(AU)
        layout = bank.guess(found, "Australia")
        layout.order = "mdy"
        rows = bank.plan(self.store, self.led, self.acc, found, layout, self.today()).rows
        self.assertIn("not a real date read as MM/DD/YYYY", rows[5].problem)  # 14/11/2026
        self.assertEqual(rows[0].day, "2026-01-11")  # read the other way: before the starting date, so unticked
        self.assertTrue(rows[0].early)
        self.assertFalse(rows[0].ticked)

    def test_a_date_after_today_is_refused(self):
        found = bank.read(b"Date,Description,Amount\n30/11/2026,SHOP,-1.00\n")
        row = bank.plan(self.store, self.led, self.acc, found, bank.guess(found, "Australia"), self.today()).rows[0]
        self.assertIn("after today, so it can't be brought in", row.problem)

    def test_dates_that_could_be_either_way_follow_the_country_and_say_so(self):
        found = bank.read(b"Date,Description,Amount\n03/11/2026,SHOP,-1.00\n05/10/2026,SHOP,-2.00\n")
        self.assertEqual(bank.guess(found, "Australia").order, "dmy")
        self.assertEqual(bank.guess(found, "United States").order, "mdy")
        self.assertTrue(self.plan_of(found).either_way)
        self.assertFalse(self.plan().either_way)

    def plan_of(self, found):
        return bank.plan(self.store, self.led, self.acc, found, bank.guess(found, "Australia"), self.today())


class SignTests(BankCase):
    def test_amount_cells(self):
        self.assertEqual(bank.parse_amount("-24.00"), (bank.Decimal("-24.00"), None))
        self.assertEqual(bank.parse_amount("$1,234.50")[0], bank.Decimal("1234.50"))
        self.assertEqual(bank.parse_amount("(24.00)")[0], bank.Decimal("-24.00"))
        self.assertEqual(bank.parse_amount("-$5")[0], bank.Decimal("-5"))
        self.assertEqual(bank.parse_amount("24.00 DR"), (bank.Decimal("24.00"), "dr"))
        self.assertEqual(bank.parse_amount(""), (None, None))
        for bad in ("abc", "1.234", "12.345"):
            with self.assertRaises(ValueError):
                bank.parse_amount(bad)

    def test_the_minus_sign_can_mean_money_in(self):
        found = sheet(UK)
        layout = bank.guess(found, "United Kingdom")
        layout.signs = "minus_in"
        rows = bank.plan(self.store, self.led, self.acc, found, layout, self.today()).rows
        self.assertEqual([r.direction for r in rows], ["in", "in", "out", "in"])

    def test_rows_that_cannot_be_read_say_why(self):
        found = bank.read(b"Date,Description,Debit,Credit\n01/11/2026,A,1.00,2.00\n02/11/2026,B,,\n"
                          b"03/11/2026,C,abc,\n04/11/2026,D,0.00,\n05/11/2026,E,1.00,\n")
        rows = bank.plan(self.store, self.led, self.acc, found, bank.guess(found, "Australia"), self.today()).rows
        self.assertIn("both Money in and Money out", rows[0].problem)
        self.assertIn("no amount", rows[1].problem)
        self.assertIn("could not be read as money", rows[2].problem)
        self.assertIn("no amount", rows[3].problem)
        self.assertIsNone(rows[4].problem)
        self.assertEqual([r.ticked for r in rows], [False, False, False, False, True])

    def test_another_currency_is_never_converted(self):
        found = bank.read(b"Date,Description,Amount,Currency\n01/11/2026,A,-1.00,AUD\n02/11/2026,B,-2.00,USD\n")
        rows = bank.plan(self.store, self.led, self.acc, found, bank.guess(found, "Australia"), self.today()).rows
        self.assertIsNone(rows[0].problem)
        self.assertIn("is in USD, and this account is in AUD. Nothing is converted", rows[1].problem)


class ScreeningTests(BankCase):
    def test_mask_for_import(self):
        self.assertEqual(fraud_guard.mask_for_import("CARD 4111 1111 1111 1111 SHOP"), ("CARD ••••1111 SHOP", True))
        masked, changed = fraud_guard.mask_for_import("TRANSFER BSB 062-000 account 12345678")
        self.assertTrue(changed)
        self.assertNotIn("12345678", masked)
        self.assertIsNone(fraud_guard.in_any_text(masked))
        self.assertEqual(fraud_guard.mask_for_import("TO 06200098765432")[0], "TO ••••5432")
        self.assertEqual(fraud_guard.mask_for_import("alarm code 4321 fixed")[0], "alarm code •••• fixed")
        self.assertEqual(fraud_guard.mask_for_import("password: hunter2")[0], fraud_guard.DETAILS_LEFT_OUT)
        for kept in ("SAMPLE BUS FARE", "03/11/2026", "2026-11-03", "-1,250.00", "12345678.00"):
            self.assertEqual(fraud_guard.mask_for_import(kept), (kept, False))

    def test_short_labelled_numbers_hide_every_digit_and_keep_ordinary_cells(self):
        for value in ("Account number 7314567", "AcCoUnT No 731 4567", "Policy no 731-4567",
                      "Member no 123", "PIN 1234",
                      "Account 731,4567", "Account 731:4567", "Account 731 (4567)"):
            masked, changed = fraud_guard.mask_for_import(value)
            self.assertTrue(changed)
            self.assertNotIn("731", masked)
            self.assertNotIn("4567", masked)
            self.assertNotIn("123", masked)
            self.assertEqual(masked, fraud_guard.DETAILS_LEFT_OUT)
        for value in ("20/05/27", "20 / 05 / 27", "12.50", "3 tins"):
            self.assertEqual(fraud_guard.mask_for_import(value), (value, False))

    def test_excluded_heading_and_forged_carried_heading_never_reach_preview(self):
        found = bank.read(b"Date,Description,Amount,Account number (7314567)\n20/05/27,Shop,-12.50,7314567\n")
        self.assertEqual(found.left_out, [bank.LEFT_OUT_HEADING])
        self.assertNotIn("7314567", found.carried())
        carried = bank.Sheet.from_carried(found.carried())
        self.assertEqual(carried.left_out, [bank.LEFT_OUT_HEADING])
        forged = found.carried().replace(bank.LEFT_OUT_HEADING, "Account number 7314567")
        with self.assertRaises(bank.FileProblem) as caught:
            bank.Sheet.from_carried(forged)
        self.assertNotIn("7314567", str(caught.exception))

    def test_a_full_card_number_in_a_description_keeps_only_its_last_4_digits(self):
        found = sheet(AU)
        self.assertEqual(found.masked, [2, 8])
        self.assertEqual(found.rows[0][1][1], "EXAMPLE GROCER SAMPLETOWN CARD ••••1111")
        self.assertEqual(found.rows[6][1][1], "DOOR CODE •••• EXAMPLE LOCKSMITH")
        self.bring_in()
        payees = [r["payee"] for r in self.saved()]
        self.assertIn("EXAMPLE GROCER SAMPLETOWN CARD ••••1111", payees)
        everything = "\n".join(str(tuple(r)) for t in (MONEY, LAYOUTS, "core__audit")
                               for r in self.conn.execute(f"SELECT * FROM {t}"))
        everything = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "<id>", everything)  # a random id can hold 4321
        for secret in (FULL_CARD, "1111 1111 1111", FULL_ACCOUNT, "4321"):
            self.assertNotIn(secret, everything)

    def test_a_carried_page_is_screened_again(self):
        found = bank.Sheet.from_carried('{"h":["Date","Description","Amount","BSB"],"r":[[2,["01/11/2026",'
                                        '"CARD 4111111111111111","-1.00","062-000"]]]}')
        self.assertEqual(found.headers, ["Date", "Description", "Amount"])
        self.assertEqual(found.left_out, [bank.LEFT_OUT_HEADING])
        self.assertEqual(found.rows[0][1][1], "CARD ••••1111")


class RepeatTests(BankCase):
    def test_repeats_across_overlapping_downloads_start_unticked(self):
        self.bring_in()
        rows = self.plan(AU_LATER).rows
        self.assertTrue(rows[0].repeat and rows[1].repeat)
        self.assertIn("EXAMPLE EMPLOYER PAY", rows[0].repeat)
        self.assertEqual([r.ticked for r in rows], [False, False, True, True])  # a later bus fare is a new one

    def test_two_real_purchases_on_one_day_are_not_collapsed(self):
        rows = self.plan().rows
        self.assertTrue(rows[3].same_in_file)
        self.assertTrue(rows[2].ticked and rows[3].ticked)  # both bus fares, both ticked
        self.spend(self.everyday, "3.50", day="2026-11-03", payee="Sample bus fare")  # one typed in by hand before
        rows = self.plan().rows
        self.assertTrue(rows[2].repeat)
        self.assertIsNone(rows[3].repeat)  # the one recorded fare matches one row only
        self.assertFalse(rows[2].ticked)
        self.assertTrue(rows[3].ticked)

    def test_a_different_description_on_the_same_day_and_amount_is_not_a_repeat(self):
        self.spend(self.everyday, "24.00", day="2026-11-01", payee="Petrol")
        self.assertIsNone(self.plan().rows[0].repeat)
        self.spend(self.everyday, "24.00", day="2026-11-01", payee="Example Grocer")
        self.assertTrue(self.plan().rows[0].repeat)

    def test_a_move_already_recorded_is_a_likely_repeat(self):
        saving = self.account("Savings", "savings")
        self.store.create(MOVES, {"from_account": self.everyday, "to_account": saving, "happened_on": "2026-11-02",
                                  "amount": "100.00"})
        row = self.plan().rows[1]
        self.assertIn("move between your accounts", row.repeat)
        self.assertFalse(row.ticked)

    def test_rows_before_the_starting_date_are_flagged_and_unticked(self):
        late = self.find_account(self.account("Card", "credit_card", start="", on="2026-11-03"))
        rows = self.plan(account=late).rows
        self.assertEqual([r.early for r in rows[:4]], [True, True, False, False])
        self.assertEqual([r.ticked for r in rows[:4]], [False, False, True, True])


class CategoryTests(BankCase):
    def test_a_category_per_row_is_optional_and_checked(self):
        rows = self.plan(categories={2: "Groceries › Fruit and vegetables", 3: "nonsense", 4: ""}).rows
        self.assertEqual(rows[0].category, "groceries_produce")
        self.assertIn("not one of the categories", rows[1].category_problem)
        self.assertFalse(rows[1].chosen)
        self.assertIsNone(rows[2].category)
        self.assertTrue(rows[2].chosen)


class AddAndUndoTests(BankCase):
    def test_one_transaction_one_history_line_and_one_undo(self):
        kept = self.spend(self.everyday, "9.99", day="2026-10-20", payee="Typed by hand")
        audit_id, run = self.bring_in(categories={2: "Groceries › Fruit and vegetables"})
        self.assertEqual(len(run.chosen), 7)
        self.assertEqual(len(self.saved()), 8)
        self.assertEqual(self.saved()[1]["category"], "groceries_produce")
        lines = self.conn.execute("SELECT COUNT(*) FROM core__audit WHERE action = ?", (bank.ACTION,)).fetchone()[0]
        self.assertEqual(lines, 1)
        actors = {r[0] for r in self.conn.execute(f"SELECT actor FROM core__audit WHERE table_name = ? AND action = "
                                                  f"'create'", (MONEY,))}
        self.assertIn(bank.ACTOR, actors)
        self.assertEqual(self.find_account(self.everyday)["balance"], 100000 - 999 - 2400 - 10000 - 700 + 500 +
                         125000 - 8000)
        self.assertEqual(bank.undo(self.store, self.led, audit_id), 7)
        self.assertEqual([r["payee"] for r in self.saved()], ["Typed by hand"])
        self.assertIsNotNone(self.store.get(MONEY, kept))
        with self.assertRaises(bank.PlainError):
            bank.undo(self.store, self.led, audit_id)

    def test_pressing_twice_adds_once(self):
        found = sheet(UK)
        layout = bank.guess(found, "United Kingdom")
        run = bank.plan(self.store, self.led, self.acc, found, layout, self.today())
        first = bank.add(self.store, self.led, self.acc, run.chosen, layout.names(found.headers), "o" * 20)
        self.assertEqual(bank.add(self.store, self.led, self.acc, run.chosen, layout.names(found.headers), "o" * 20),
                         first)
        self.assertEqual(len(self.saved()), 4)

    def test_undo_is_refused_once_one_was_changed(self):
        audit_id, _run = self.bring_in(UK)
        first = self.conn.execute(f"SELECT id FROM {MONEY} ORDER BY id LIMIT 1").fetchone()[0]
        self.store.update(MONEY, first, {"category": "groceries_produce"})
        found = bank.summary(self.store, self.led, audit_id)
        self.assertIn("changed or deleted since", bank.undo_problem(self.store, self.led, found))


class LayoutMemoryTests(BankCase):
    def test_the_layout_is_remembered_per_account_by_heading(self):
        self.bring_in(US)
        saved = bank.saved_layout(self.conn, self.led, self.everyday)
        self.assertEqual((saved["date_column"], saved["in_column"], saved["out_column"], saved["date_order"]),
                         ("Posted Date", "Credit", "Debit", "mdy"))
        again = bank.from_names(saved, ["Posted Date", "Description", "Debit", "Credit"])
        self.assertTrue(again.remembered)
        self.assertEqual((again.money_out, again.money_in, again.order), (2, 3, "mdy"))
        self.assertIsNone(bank.from_names(saved, ["Date", "Amount"]))  # a different bank's file: guessed afresh
        self.assertIsNone(bank.saved_layout(self.conn, self.led, self.account("Savings", "savings")))

    def test_one_layout_per_account_and_it_never_travels(self):
        self.bring_in(UK)
        self.bring_in(AU_LATER)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {LAYOUTS}").fetchone()[0], 1)
        self.assertEqual(bank.saved_layout(self.conn, self.led, self.everyday)["description_column"], "Description")
        self.assertEqual(sync_sharing.rules(self.conn, self.registry[LAYOUTS]).list, "local")
        self.assertFalse(self.registry[LAYOUTS].table.suggestions)
        problems = self.problems(LAYOUTS, {"account": self.everyday, "date_column": "Date", "amount_column": "A",
                                           "date_order": "dmy", "signs": "minus_out"})
        self.assertIn("already has a bank file layout", problems["account"])

    def test_a_layouts_table_that_could_travel_does_not_load(self):
        import shutil
        folder = self.tmp / "broken" / "money"
        shutil.copytree(ROOT / "modules" / "money", folder)
        text = (folder / "tables.toml").read_text(encoding="utf-8")
        before, after = text.split("[tables.bank_layouts]", 1)  # only the bank file layouts would start shared
        (folder / "tables.toml").write_text(before + "[tables.bank_layouts]" +
                                            after.replace('travels = "never"\n', "", 1), encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        self.assertIn("bank_layouts", " ".join(caught.exception.problems))


class LimitTests(BankCase):
    def test_a_file_over_2_mb_is_refused_in_plain_words(self):
        with self.assertRaises(bank.FileProblem) as caught:
            bank.read(b"Date,Description,Amount\n" + b"01/11/2026,SHOP,-1.00\n" * 100_000)
        self.assertIn("The limit is 2 MB", str(caught.exception))

    def test_more_than_5000_rows_is_refused(self):
        with self.assertRaises(bank.FileProblem) as caught:
            bank.read(b"Date,Description,Amount\n" + b"01/11/2026,S,-1\n" * 5001)
        self.assertIn("more than 5,000 rows", str(caught.exception))
        self.assertEqual(len(bank.read(b"Date,Description,Amount\n" + b"01/11/2026,S,-1\n" * 5000).rows), 5000)

    def test_other_formats_and_empty_files_are_refused(self):
        for data, words in ((b"OFXHEADER:100\nDATA:OFXSGML\n", "OFX file"), (b"!Type:Bank\nD03/11/2026\n", "QIF"),
                            (b"", "empty"), (b"Date,Amount\n", "no rows")):
            with self.assertRaises(bank.FileProblem) as caught:
                bank.read(data)
            self.assertIn(words, str(caught.exception))


class PageTests(BankCase):
    def upload(self, client, path, name="statement.csv"):
        url = f"/ledger/money/account/{self.everyday}/bring-in"
        return client.post(url + "/read", base_url=BASE, content_type="multipart/form-data", data={
            "_csrf": client.csrf, "shown": "1", "file": (io.BytesIO(path.read_bytes()), name)})

    def form_of(self, page):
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

    def test_short_account_details_never_reach_preview_or_carried_page(self):
        client = self.client()
        url = f"/ledger/money/account/{self.everyday}/bring-in"
        client.post(url + "/show", base_url=BASE, data={"_csrf": client.csrf})
        contents = (b"Date,Description,Amount,Account number (7314567)\n"
                    b"20/11/26,Account number 731 4567 sample shop,-12.50,7314567\n")
        response = client.post(url + "/read", base_url=BASE, content_type="multipart/form-data", data={
            "_csrf": client.csrf, "shown": "1", "file": (io.BytesIO(contents), "example.csv")})
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        for secret in ("7314567", "731 4567"):
            self.assertNotIn(secret, page)
        fields = self.form_of(page)
        carried = base64.b64decode(fields["data"]).decode("utf-8")
        self.assertNotIn("7314567", carried)
        self.assertNotIn("731 4567", carried)
        done = client.post(url + "/add", base_url=BASE, data=fields)
        self.assertEqual(done.status_code, 302)
        stored = "\n".join(str(tuple(row)) for table in (MONEY, "core__audit")
                           for row in self.conn.execute(f"SELECT * FROM {table}"))
        self.assertNotIn("7314567", stored)
        self.assertNotIn("731 4567", stored)

    def test_show_first_then_upload_preview_bring_in_and_undo(self):
        client = self.client()
        url = f"/ledger/money/account/{self.everyday}/bring-in"
        first = client.get(url, base_url=BASE).get_data(as_text=True)
        self.assertIn("data-show-bank-file", first)
        self.assertNotIn('type="file"', first)
        self.assertIn('type="file"', client.post(url + "/show", base_url=BASE,
                                                 data={"_csrf": client.csrf}).get_data(as_text=True))
        self.assertEqual(client.post(url + "/read", base_url=BASE, data={"_csrf": client.csrf}).status_code, 400)
        response = self.upload(client, AU)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        page = response.get_data(as_text=True)
        self.assertIn("Not brought in: 1 column of account, card or branch numbers or other private details.", page)
        self.assertNotIn("Account number", page.split("data-left-out", 1)[1].split("</p>", 1)[0])
        self.assertIn("longer numbers may show only the last 4, like ••••1234: rows 2, 8", page)
        self.assertIn("7 transactions ticked to bring in", page)
        for secret in (FULL_CARD, "4111 1111 1111 1111", FULL_ACCOUNT, "4321"):
            self.assertNotIn(secret, page)
        fields = self.form_of(page)
        carried = base64.b64decode(fields["data"]).decode("utf-8")
        for secret in (FULL_CARD, FULL_ACCOUNT, "98765432"):
            self.assertNotIn(secret, carried)
        del fields["take_3"]  # untick the move to Savings
        fields["cat_2"] = "Groceries › Fruit and vegetables"
        done = client.post(url + "/add", base_url=BASE, data=fields)
        self.assertEqual(done.status_code, 302)
        summary = client.get(done.headers["Location"], base_url=BASE).get_data(as_text=True)
        self.assertIn("6 transactions brought in", summary)
        self.assertNotIn("EXAMPLE", summary)
        self.assertEqual(len(self.saved()), 6)
        self.assertEqual(self.saved()[0]["category"], "groceries_produce")
        again = client.post(url + "/add", base_url=BASE, data=fields)  # the same page pressed twice
        self.assertEqual(again.status_code, 302)
        self.assertEqual(len(self.saved()), 6)
        audit_id = int(done.headers["Location"].rsplit("/", 1)[1])
        undone = client.post(url + "/undo", base_url=BASE, data={"_csrf": client.csrf, "bring_in": str(audit_id)})
        self.assertIn("Undone: 6 transactions taken off again", undone.get_data(as_text=True))
        self.assertEqual(self.saved(), [])

    def test_the_next_file_uses_the_remembered_layout(self):
        client = self.client()
        url = f"/ledger/money/account/{self.everyday}/bring-in"
        fields = self.form_of(self.upload(client, AU).get_data(as_text=True))
        client.post(url + "/add", base_url=BASE, data=fields)
        page = self.upload(client, AU_LATER).get_data(as_text=True)
        self.assertIn("These are the columns you chose last time for this account.", page)
        self.assertIn("2 transactions ticked to bring in", page)
        self.assertIn("2 likely already recorded, left unticked.", page)

    def test_a_changed_layout_starts_the_ticks_again_and_needs_a_check(self):
        client = self.client()
        url = f"/ledger/money/account/{self.everyday}/bring-in"
        fields = self.form_of(self.upload(client, UK).get_data(as_text=True))
        fields["signs"] = "minus_in"
        page = client.post(url + "/add", base_url=BASE, data=fields).get_data(as_text=True)
        self.assertIn("The columns changed since the rows were checked", page)
        self.assertEqual(self.saved(), [])

    def test_the_raw_file_is_never_kept(self):
        request = UploadRequest.from_values(path=f"/ledger/money/account/{self.everyday}/bring-in/read",
                                            method="POST")
        self.assertIsInstance(request._get_file_stream(10_000_000, "text/csv", "f.csv"), io.BytesIO)
        self.assertEqual(request.max_content_length, 4 * bank.MAX_BYTES)
        client = self.client()
        url = f"/ledger/money/account/{self.everyday}/bring-in"
        client.post(url + "/add", base_url=BASE, data=self.form_of(self.upload(client, AU, "secret-name.csv")
                                                                   .get_data(as_text=True)))
        self.conn.commit()
        for path in self.data.rglob("*"):
            if path.is_file():
                data = path.read_bytes()
                for secret in (FULL_CARD.encode(), FULL_ACCOUNT.encode(), b"secret-name", b"Account number"):
                    self.assertNotIn(secret, data, path.name)

    def test_too_large_closed_and_unknown(self):
        client = self.client()
        url = f"/ledger/money/account/{self.everyday}/bring-in"
        body = (b"--b\r\nContent-Disposition: form-data; name=\"file\"; filename=\"big.csv\"\r\n\r\n"
                + b"x" * (4 * bank.MAX_BYTES + 10) + b"\r\n--b--\r\n")  # built here, so the test client keeps it in memory
        big = client.post(url + "/read", base_url=BASE, data=body, content_type="multipart/form-data; boundary=b")
        self.assertEqual(big.status_code, 413)
        self.assertIn("The limit is 2 MB", big.get_data(as_text=True))
        self.assertEqual(client.get(f"/ledger/money/account/999/bring-in", base_url=BASE).status_code, 404)
        self.store.update(ACCOUNTS, self.everyday, {"status": "closed"})
        closed = self.upload(client, AU)
        self.assertEqual(closed.status_code, 409)
        self.assertIn("This account is closed", closed.get_data(as_text=True))

    def test_the_account_page_links_here_and_helpers_have_no_way_in(self):
        client = self.client()
        page = client.get(f"/ledger/money/account/{self.everyday}", base_url=BASE).get_data(as_text=True)
        self.assertIn(f"/ledger/money/account/{self.everyday}/bring-in", page)
        from dashboard.web.app import create_app
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = 5147
        outside = app.test_client().get(f"/ledger/money/account/{self.everyday}/bring-in", base_url=BASE)
        self.assertEqual(outside.status_code, 302)  # no session: sent to the start page, as every page
        for name in (MONEY, LAYOUTS):
            self.assertFalse(self.registry[name].table.suggestions)
