"""Tests for Money (decision 0147): accounts with balances from a starting balance, transactions, moves between two accounts left out of the month summary, the guards, starter categories in the household's words, tags, private by default, the pages and the Smith example."""
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, modules, records, records_ledger as ledger, settings, startup, sync_sharing
from dashboard.web.app import create_app
import load_example

PORT = 5147
BASE = f"http://127.0.0.1:{PORT}"
ACCOUNTS, MONEY, MOVES = "money__accounts", "money__transactions", "money__transfers"
CATEGORIES, TAGS = "money__categories", "money__tags"
TODAY = date(2026, 11, 28)
CARD = "4111 1111 1111 1111"  # a test card number that passes the check digit


class MoneyCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        shutil.copytree(ROOT / "modules" / "money", self.tmp / "modules" / "money")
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

    def account(self, name="Everyday account", kind="everyday", start="1000.00", on="2026-11-01", **more):
        return self.store.create(ACCOUNTS, dict(name=name, kind=kind, starting_balance=start, starting_on=on, **more))

    def spend(self, account, amount, day="2026-11-05", direction="out", **more):
        return self.store.create(MONEY, dict(account=account, happened_on=day, direction=direction, amount=amount,
                                             **more))

    def balances(self):
        return {a["name"]: a["balance"] for a in ledger.accounts(self.conn, self.led)}

    def problems(self, table, values, record_id=None):
        with self.assertRaises(records.ValidationError) as caught:
            if record_id is None:
                self.store.create(table, values)
            else:
                self.store.update(table, record_id, values)
        return caught.exception.problems

    def client(self):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client


class LoadingTests(MoneyCase):
    def test_starter_lists_load_with_stable_keys(self):
        self.assertEqual(len(self.led.groups), 15)
        self.assertEqual(len(self.led.leaves), 120)
        self.assertEqual(self.led.leaves["housing_property_tax"]["group"], "housing")
        self.assertIn("rates", self.led.leaves["housing_property_tax"]["also"])
        self.assertTrue(all(sum(1 for c in self.led.leaves.values() if c["group"] == g) == 8 for g in self.led.groups))

    def test_starts_switched_off_where_it_is_first_seen(self):
        other = self.tmp / "fresh"
        report = startup.prepare(other, self.tmp / "modules")
        conn = db.connect(other / "dashboard.db")
        self.addCleanup(conn.close)
        self.assertEqual(report.module_problems, {})
        self.assertNotIn("money", settings.enabled_modules(conn))

    def test_a_ledger_that_could_travel_does_not_load(self):
        folder = self.tmp / "broken" / "money"
        shutil.copytree(ROOT / "modules" / "money", folder)
        text = (folder / "tables.toml").read_text(encoding="utf-8")
        before, after = text.rsplit('travels = "never"\n', 1)  # the tags list would start shared
        (folder / "tables.toml").write_text(before + after, encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        self.assertIn("start Only on this computer", " ".join(caught.exception.problems))

    def test_a_missing_starter_list_is_reported(self):
        folder = self.tmp / "broken" / "money"
        shutil.copytree(ROOT / "modules" / "money", folder)
        (folder / "groups.csv").unlink()
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        self.assertIn("groups.csv", " ".join(caught.exception.problems))


class BalanceTests(MoneyCase):
    def test_balance_starts_from_the_starting_balance(self):
        everyday = self.account(start="1000.00")
        self.spend(everyday, "24.50")
        self.spend(everyday, "200.00", direction="in", category="income_wages")
        self.assertEqual(self.balances(), {"Everyday account": 100000 - 2450 + 20000})

    def test_a_blank_starting_balance_is_zero_and_a_card_reads_as_owed(self):
        card = self.account("Credit card", "credit_card", start="", on="2026-11-01")
        self.spend(card, "30.00")
        found = ledger.accounts(self.conn, self.led)[0]
        self.assertEqual((found["balance"], found["words"]), (-3000, "30.00 AUD owed"))
        self.assertEqual(ledger.balance_words(-3000, "AUD", "everyday", ["credit_card"]), "-30.00 AUD")

    def test_an_entry_before_the_starting_date_is_listed_not_counted(self):
        everyday = self.account(start="50.00", on="2026-11-10")
        self.spend(everyday, "5.00", day="2026-11-09")
        self.spend(everyday, "7.00", day="2026-11-10")
        found = ledger.accounts(self.conn, self.led)[0]
        self.assertEqual((found["balance"], found["counted"], found["earlier"]), (4300, 1, 1))
        entries = ledger.entries(self.conn, self.led, found)
        self.assertEqual([(e["amount"], e["after"]) for e in entries], [(700, 4300), (500, None)])

    def test_running_balance_newest_first_and_corrections_recalculate(self):
        everyday = self.account(start="100.00")
        first = self.spend(everyday, "10.00", day="2026-11-02")
        self.spend(everyday, "20.00", day="2026-11-03")
        account = ledger.accounts(self.conn, self.led)[0]
        self.assertEqual([e["after"] for e in ledger.entries(self.conn, self.led, account)], [7000, 9000])
        self.store.update(MONEY, first, {"amount": "15.00"})
        self.store.delete(MONEY, self.spend(everyday, "1.00"))
        self.assertEqual(self.balances()["Everyday account"], 6500)

    def test_currency_comes_from_settings_and_cannot_change_under_recorded_money(self):
        everyday = self.account()
        self.assertEqual(self.store.get(ACCOUNTS, everyday)["currency"], "AUD")
        self.spend(everyday, "1.00")
        self.assertIn("currency", self.problems(ACCOUNTS, {"currency": "USD"}, everyday))
        self.assertIn("three-letter", self.problems(ACCOUNTS, {"name": "X", "kind": "cash", "currency": "dollars"})
                      ["currency"])
        settings.put(self.conn, "household.country", "Elsewhere")
        self.assertIn("Settings", self.problems(ACCOUNTS, {"name": "X", "kind": "cash"})["currency"])

    def test_amounts_are_whole_cents_and_never_negative_or_blank(self):
        everyday = self.account()
        self.assertEqual(self.store.get(MONEY, self.spend(everyday, "0.10"))["amount"], 10)
        self.assertIn("amount", self.problems(MONEY, {"account": everyday, "happened_on": "2026-11-05",
                                                       "direction": "out", "amount": "-5"}))
        self.assertIn("amount", self.problems(MONEY, {"account": everyday, "happened_on": "2026-11-05",
                                                       "direction": "out"}))

    def test_a_closed_account_takes_no_new_entries(self):
        everyday = self.account()
        saving = self.account("Savings", "savings")
        old = self.spend(everyday, "3.00")
        self.store.update(ACCOUNTS, everyday, {"status": "closed"})
        self.assertIn("closed", self.problems(MONEY, {"account": everyday, "happened_on": "2026-11-06",
                                                       "direction": "out", "amount": "1"})["account"])
        self.assertIn("from_account", self.problems(MOVES, {"from_account": everyday, "to_account": saving,
                                                             "happened_on": "2026-11-06", "amount": "1"}))
        self.store.update(MONEY, old, {"payee": "Corner shop"})  # an old entry can still be corrected


class TransferTests(MoneyCase):
    def test_a_move_changes_both_balances_once(self):
        everyday, saving = self.account(start="500.00"), self.account("Savings", "savings", start="0")
        self.store.create(MOVES, {"from_account": everyday, "to_account": saving, "happened_on": "2026-11-04",
                                  "amount": "100.00"})
        self.assertEqual(self.balances(), {"Everyday account": 40000, "Savings": 10000})
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {MOVES}").fetchone()[0], 1)  # one paired record

    def test_moves_are_left_out_of_the_month_summary(self):
        everyday, saving = self.account(start="500.00"), self.account("Savings", "savings")
        self.spend(everyday, "24.00", category="groceries_produce")
        self.spend(saving, "1.50", direction="in", category="income_interest")
        self.store.create(MOVES, {"from_account": everyday, "to_account": saving, "happened_on": "2026-11-04",
                                  "amount": "100.00"})
        view = ledger.month(self.conn, self.led, date(2026, 11, 1), "AUD")
        self.assertEqual((view["out"]["total"], view["in"]["total"], view["moves"]), (2400, 150, 1))
        self.assertEqual([g["name"] for g in view["out"]["groups"]], ["Groceries"])
        self.assertEqual(ledger.month(self.conn, self.led, date(2026, 10, 1), "AUD")["out"]["count"], 0)

    def test_the_same_account_twice_or_two_currencies_are_refused(self):
        everyday = self.account()
        travel = self.account("Travel money", "cash", currency="USD")
        self.assertIn("to_account", self.problems(MOVES, {"from_account": everyday, "to_account": everyday,
                                                           "happened_on": "2026-11-04", "amount": "1"}))
        refused = self.problems(MOVES, {"from_account": everyday, "to_account": travel, "happened_on": "2026-11-04",
                                        "amount": "1"})
        self.assertIn("different currencies", refused["amount"])

    def test_the_summary_keeps_each_currency_apart(self):
        everyday, travel = self.account(), self.account("Travel money", "cash", currency="USD")
        self.spend(everyday, "10.00")
        self.spend(travel, "99.00")
        self.assertEqual(ledger.month(self.conn, self.led, date(2026, 11, 1), "AUD")["out"]["total"], 1000)
        self.assertEqual(ledger.month(self.conn, self.led, date(2026, 11, 1), "USD")["out"]["total"], 9900)


class GuardTests(MoneyCase):
    def test_last_digits_refuses_a_full_card_number_and_keeps_four(self):
        refused = self.problems(ACCOUNTS, {"name": "Card", "kind": "credit_card", "last_digits": CARD})
        self.assertIn("full card number", refused["last_digits"])
        self.assertIn("last_digits", self.problems(ACCOUNTS, {"name": "Card", "kind": "credit_card",
                                                               "last_digits": "123456"}))
        card = self.account("Card", "credit_card", last_digits="1234")
        self.assertEqual(self.store.get(ACCOUNTS, card)["last_digits"], "••••1234")

    def test_notes_payee_and_tags_refuse_a_card_number(self):
        everyday = self.account()
        for field, value in (("notes", f"card {CARD}"), ("payee", CARD)):
            self.assertIn("card number", self.problems(MONEY, {"account": everyday, "happened_on": "2026-11-05",
                                                                "direction": "out", "amount": "1", field: value})[field])
        self.assertIn("tags", self.problems(MONEY, {"account": everyday, "happened_on": "2026-11-05",
                                                     "direction": "out", "amount": "1", "tags": {"names": [CARD]}}))
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {TAGS}").fetchone()[0], 0)

    def test_a_refused_note_is_never_echoed_on_the_form(self):
        everyday = self.account()
        client = self.client()
        response = client.post(f"/t/{MONEY}/new", base_url=BASE, data={
            "_csrf": client.csrf, "account": str(everyday), "happened_on": "05/11/26", "direction": "out",
            "amount": "1.00", "notes": f"card {CARD}", "then": "done"})
        self.assertEqual(response.status_code, 422)
        page = response.get_data(as_text=True)
        self.assertIn("full card number", page)
        self.assertNotIn("4111", page)


class CategoryTests(MoneyCase):
    def test_regional_words_with_a_fallback(self):
        for country, words in (("Australia", "Council rates"), ("United States", "Property tax"),
                               ("United Kingdom", "Council tax"), ("Elsewhere", "Council tax")):
            settings.put(self.conn, "household.country", country)
            self.assertEqual(ledger.category_names(self.conn, self.led)["housing_property_tax"], words)

    def test_renaming_a_category_keeps_its_key(self):
        everyday = self.account()
        spent = self.spend(everyday, "9.00", category="pets_vet")
        change = self.store.create(CATEGORIES, {"key": "pets_vet", "name": "Rex's vet"})
        self.assertEqual(self.store.get(MONEY, spent)["category"], "pets_vet")
        self.assertEqual(ledger.category_text(self.conn, self.led, "pets_vet"), "Pets › Rex's vet")
        self.assertIn("never changes", self.problems(CATEGORIES, {"key": "pets_food"}, change)["key"])
        self.assertIn("already has", self.problems(CATEGORIES, {"key": "pets_vet", "name": "Again"})["key"])
        settings.put(self.conn, "household.country", "United States")
        self.assertEqual(ledger.category_names(self.conn, self.led)["pets_vet"], "Rex's vet")

    def test_a_put_away_category_keeps_history_but_is_not_offered(self):
        everyday = self.account()
        spent = self.spend(everyday, "9.00", category="dining_pub_bar")
        self.store.create(CATEGORIES, {"key": "dining_pub_bar", "archived": "yes"})
        offered = [k for _, items in ledger.picker(self.conn, self.led) for k, _ in items]
        self.assertNotIn("dining_pub_bar", offered)
        self.assertIn("dining_pub_bar", [k for _, items in ledger.picker(self.conn, self.led, "dining_pub_bar")
                                         for k, _ in items])
        self.assertIn("put away", self.problems(MONEY, {"account": everyday, "happened_on": "2026-11-05",
                                                         "direction": "out", "amount": "1",
                                                         "category": "dining_pub_bar"})["category"])
        self.store.update(MONEY, spent, {"amount": "8.00"})  # the old one keeps its category

    def test_an_unknown_category_is_refused(self):
        everyday = self.account()
        self.assertIn("category", self.problems(MONEY, {"account": everyday, "happened_on": "2026-11-05",
                                                         "direction": "out", "amount": "1", "category": "pizza"}))

    def test_the_categories_page_saves_a_new_name(self):
        client = self.client()
        page = client.get("/ledger/money/categories", base_url=BASE).get_data(as_text=True)
        self.assertIn("Council rates", page)
        response = client.post("/ledger/money/categories/housing_property_tax", base_url=BASE,
                               data={"_csrf": client.csrf, "name": "Rates"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ledger.category_names(self.conn, self.led)["housing_property_tax"], "Rates")
        refused = client.post("/ledger/money/categories/housing_property_tax", base_url=BASE,
                              data={"_csrf": client.csrf, "name": f"card {CARD}"})
        self.assertEqual(refused.status_code, 422)
        self.assertNotIn("4111", refused.get_data(as_text=True))


class TagTests(MoneyCase):
    def test_typed_tags_reuse_existing_ones_whatever_their_case(self):
        everyday = self.account()
        first = self.spend(everyday, "1.00", tags={"names": ["Rex", "Summer trip"]})
        second = self.spend(everyday, "2.00", tags={"names": ledger.tag_names("rex,  summer TRIP , , Garden")})
        names = {r["id"]: r["name"] for r in self.conn.execute(f"SELECT id, name FROM {TAGS}")}
        self.assertEqual(sorted(names.values()), ["Garden", "Rex", "Summer trip"])
        self.assertEqual(self.store.get(MONEY, first)["tags"], self.store.get(MONEY, second)["tags"][:2])

    def test_renaming_a_tag_keeps_it_on_every_transaction(self):
        everyday = self.account()
        spent = self.spend(everyday, "1.00", tags={"names": ["Rex"]})
        tag = self.store.get(MONEY, spent)["tags"][0]
        self.store.update(TAGS, tag, {"name": "Rex the dog"})
        account = ledger.accounts(self.conn, self.led)[0]
        self.assertEqual(ledger.entries(self.conn, self.led, account)[0]["tags"], ["Rex the dog"])
        self.assertIn("already a tag", self.problems(TAGS, {"name": "REX THE DOG"})["name"])

    def test_too_many_or_too_long_tags_are_refused_and_make_none(self):
        everyday = self.account()
        base = {"account": everyday, "happened_on": "2026-11-05", "direction": "out", "amount": "1"}
        self.assertIn("at most 10", self.problems(MONEY, dict(base, tags={"names": [f"t{n}" for n in range(11)]}))
                      ["tags"])
        self.assertIn("40", self.problems(MONEY, dict(base, tags={"names": ["x" * 41]}))["tags"])
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {TAGS}").fetchone()[0], 0)

    def test_the_form_takes_tags_typed_with_commas_and_offers_used_ones(self):
        everyday = self.account()
        self.spend(everyday, "1.00", tags={"names": ["Rex"]})
        client = self.client()
        form = client.get(f"/t/{MONEY}/new?account={everyday}", base_url=BASE).get_data(as_text=True)
        self.assertIn('<option value="Rex"></option>', form)
        self.assertIn('<optgroup label="Groceries">', form)
        response = client.post(f"/t/{MONEY}/new", base_url=BASE, data={
            "_csrf": client.csrf, "account": str(everyday), "happened_on": "06/11/26", "direction": "out",
            "amount": "4.00", "category": "pets_food", "tags": "rex, Whiskers", "then": "back",
            "back": f"/ledger/money/account/{everyday}"})
        self.assertEqual((response.status_code, response.headers["Location"]), (302, f"/ledger/money/account/{everyday}?added=money__transactions:2"))
        saved = self.conn.execute(f"SELECT id FROM {MONEY} ORDER BY id DESC").fetchone()[0]
        names = sorted(r[0] for r in self.conn.execute(
            f"SELECT t.name FROM {MONEY}__tags j JOIN {TAGS} t ON t.id = j.to_id WHERE j.from_id = ?", (saved,)))
        self.assertEqual(names, ["Rex", "Whiskers"])


class PrivacyTests(MoneyCase):
    def test_every_list_starts_only_on_this_computer(self):
        for name in (ACCOUNTS, MONEY, MOVES, CATEGORIES, TAGS):
            self.assertEqual(sync_sharing.rules(self.conn, self.registry[name]).list, "local", name)
            self.assertFalse(self.registry[name].table.suggestions)
        everyday = self.account()
        self.spend(everyday, "1.00", tags={"names": ["Rex"]})
        lines = self.conn.execute("SELECT COUNT(*) FROM core__sync_changes WHERE table_name LIKE 'money__%'")
        self.assertEqual(lines.fetchone()[0], 0)
        self.assertIsNotNone(self.store.get(MONEY, 1)["global_id"])  # a permanent ID all the same

    def test_amounts_are_private_details(self):
        for table, column in ((MONEY, "amount"), (MONEY, "payee"), (MOVES, "amount"), (ACCOUNTS, "starting_balance"),
                              (ACCOUNTS, "last_digits")):
            self.assertTrue(self.registry[table].table.columns[column].sensitive, column)

    def test_pages_show_amounts_only_after_a_pressed_show(self):
        everyday = self.account(start="1234.56", last_digits="9876")
        self.spend(everyday, "24.50", payee="Example Grocer", category="groceries_produce")
        client = self.client()
        for path in ("/ledger/money", f"/ledger/money/account/{everyday}", "/ledger/money/month?month=2026-11"):
            page = client.get(path + ("&" if "?" in path else "?") + "show=1", base_url=BASE).get_data(as_text=True)
            for secret in ("1,234.56", "1,210.06", "24.50", "Example Grocer", "9876"):
                self.assertNotIn(secret, page, path)
        shown = client.post(f"/ledger/money/account/{everyday}", base_url=BASE, data={"_csrf": client.csrf})
        self.assertEqual(shown.headers["Cache-Control"], "no-store")
        page = shown.get_data(as_text=True)
        for words in ("1,210.06 AUD", "24.50 AUD", "Example Grocer", "••••9876"):
            self.assertIn(words, page)
        month = client.post("/ledger/money/month", base_url=BASE,
                            data={"_csrf": client.csrf, "month": "2026-11"}).get_data(as_text=True)
        self.assertIn("24.50 AUD", month)
        self.assertIn("<svg", month)
        self.assertIn("Fruit and vegetables", month)
        self.assertEqual(client.post("/ledger/money", base_url=BASE, data={}).status_code, 400)  # needs the token


class PageTests(MoneyCase):
    def test_every_money_page_renders(self):
        everyday, saving = self.account(), self.account("Savings", "savings")
        spent = self.spend(everyday, "5.00", category="pets_food", tags={"names": ["Rex"]})
        move = self.store.create(MOVES, {"from_account": everyday, "to_account": saving, "happened_on": "2026-11-04",
                                         "amount": "2.00"})
        client = self.client()
        for path in ("/", "/ledger/money", f"/ledger/money/account/{everyday}", "/ledger/money/month",
                     "/ledger/money/month?month=1800-13", "/ledger/money/categories", "/ledger/money/categories/pets_vet",
                     f"/t/{MONEY}", f"/t/{MONEY}/{spent}", f"/t/{MOVES}/{move}", f"/t/{MOVES}/new", f"/t/{ACCOUNTS}/new",
                     f"/t/{TAGS}", f"/t/{CATEGORIES}"):
            self.assertEqual(client.get(path, base_url=BASE).status_code, 200, path)
        self.assertEqual(client.get("/ledger/money/categories/pizza", base_url=BASE).status_code, 404)
        self.assertEqual(client.get("/ledger/nothing", base_url=BASE).status_code, 404)
        account = client.get(f"/ledger/money/account/{saving}", base_url=BASE).get_data(as_text=True)
        self.assertIn("Move from Everyday account", account)
        self.assertIn("not spending", account)
        grid = client.get(f"/t/{MONEY}", base_url=BASE).get_data(as_text=True)
        self.assertIn("Pets › Pet food", grid)
        home = client.get("/", base_url=BASE).get_data(as_text=True)
        self.assertIn("/ledger/money/month", home)

    def test_an_empty_ledger_says_what_it_is_for(self):
        client = self.client()
        self.assertIn("does not connect to a bank", client.get("/ledger/money", base_url=BASE).get_data(as_text=True))
        self.account()
        month = client.get("/ledger/money/month", base_url=BASE).get_data(as_text=True)
        self.assertIn("Nothing in Transactions for this month yet.", month)
        self.assertNotIn("No spending", month)


class ExampleTests(TempDirTestCase):
    def test_the_smith_household_loads_with_accounts_and_two_months(self):
        load_example.load("smith", self.tmp / "smith", today=TODAY)
        conn = db.connect(self.tmp / "smith" / "dashboard.db")
        self.addCleanup(conn.close)
        found, _ = modules.discover(ROOT / "modules")
        registry = records.build_registry(found)
        led = ledger.of_module(registry, "money")
        self.assertIn("money", settings.enabled_modules(conn))
        counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in (ACCOUNTS, MONEY, MOVES, TAGS)}
        self.assertEqual(counts, {ACCOUNTS: 4, MONEY: 28, MOVES: 4, TAGS: 2})  # 28: one refund to the card (0161)
        self.assertEqual(conn.execute(f"SELECT COUNT(DISTINCT name) FROM {ACCOUNTS}").fetchone()[0], 4)
        accounts = {a["name"]: a for a in ledger.accounts(conn, led)}
        self.assertEqual(accounts["Credit card"]["balance"], -32000 + 32000 - 1599 - 24000 - 1599 + 680)
        self.assertTrue(accounts["Credit card"]["words"].endswith("owed"))
        self.assertTrue(all(a["currency"] == "AUD" and a["earlier"] == 0 for a in accounts.values()))
        months = ledger.months_with_entries(conn, led)
        self.assertGreaterEqual(len(months), 2)
        last = date.fromisoformat(months[0] + "-01")
        view = ledger.month(conn, led, last, "AUD")
        self.assertGreater(view["moves"], 0)
        spent = conn.execute(f"SELECT SUM(amount) FROM {MONEY} WHERE direction = 'out' AND happened_on >= ?",
                             (last.isoformat(),)).fetchone()[0]
        self.assertEqual(view["out"]["total"], spent)  # moves never add to it
