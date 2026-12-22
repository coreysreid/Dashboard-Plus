"""Tests for decision 0346: Money's accounts page, its month, year and plan pages, an account's page and the lists of Money and Bills and insurance all say "Nothing in <name> yet." when empty."""
import html
import re
import shutil

from support import ROOT
from test_module_money import BASE, MoneyCase
from dashboard.core import settings, startup

OLD = ("Nothing recorded here yet", "No accounts yet", "No transactions recorded", "No plans cover",
       "No Money entries recorded")


def text_of(page: str) -> str:
    main = page[page.index("<main>"):page.index("</main>")]
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)))


class MoneyNothingYetTests(MoneyCase):
    def setUp(self):
        super().setUp()
        self.shut = None

    def say(self, path):
        page = self.client().get(path, base_url=BASE).get_data(as_text=True)
        said = text_of(page)
        for old in OLD:
            self.assertNotIn(old, said, path)
        return said

    def test_pages_with_no_accounts_say_nothing_in_accounts_yet(self):
        for path in ("/ledger/money", "/ledger/money/year", f"/t/{self.led.table('accounts')}"):
            self.assertIn("Nothing in Accounts yet.", self.say(path), path)

    def test_an_account_with_no_entries_a_month_and_a_year_with_none(self):
        account = self.account()
        self.assertIn("Nothing in Transactions for Everyday account yet.", self.say(f"/ledger/money/account/{account}"))
        self.assertIn("Nothing in Transactions for this month yet.", self.say("/ledger/money/month"))
        self.assertIn("Nothing in Transactions for this period yet.", self.say("/ledger/money/year"))

    def test_a_month_with_no_plans_and_the_lists(self):
        self.account()
        self.assertIn("Nothing in Money plans for", self.say("/ledger/money/plan?month=2026-01"))
        self.assertIn("Nothing in Money plans yet.", self.say(f"/t/{self.led.table('budgets')}"))


class BillsNothingYetTests(MoneyCase):
    def setUp(self):  # a household with Bills and insurance switched on as well, empty
        super().setUp()
        shutil.copytree(ROOT / "modules" / "people", self.tmp / "modules" / "people")
        shutil.copytree(ROOT / "modules" / "bills_insurance", self.tmp / "modules" / "bills_insurance")
        self.report = startup.prepare(self.data, self.tmp / "modules")
        settings.set_module_enabled(self.conn, "bills_insurance", True)

    def test_the_bills_and_insurance_list_says_nothing_in_it_yet(self):
        page = self.client().get("/t/bills_insurance__commitments", base_url=BASE).get_data(as_text=True)
        self.assertIn("Nothing in Bills and policies yet.", text_of(page))
