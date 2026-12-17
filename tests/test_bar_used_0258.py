"""Tests for Stock used over time (decision 0258): each item's page draws how much was marked used per week or month, in the unit saved on each Stock out, with thrown away, given away and stocktake corrections left out."""
import re
import shutil

from support import ROOT, TempDirTestCase
from test_bar_charts import BarsTestCase
from dashboard.core import daily, db, modules, records, settings, startup

MOVES = "stock__movements"


class UsedTestCase(BarsTestCase):
    MODULES = ("people", "stock")

    def setUp(self):
        TempDirTestCase.setUp(self)
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        settings.put(self.conn, daily.ZONE_KEY, "Australia/Sydney")
        self.rice = self.store.create("stock__items", {"name": "Rice", "quantity": 20, "unit": "kg"})

    def move(self, day, amount, reason="used"):
        return self.store.create(MOVES, {"item": self.rice, "reason": reason, "amount": amount, "happened_on": day})

    def words(self, path: str) -> str:
        page = re.sub(r"<style.*?</style>", " ", self.page(path), flags=re.S)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))


class UsedTests(UsedTestCase):
    def test_stock_declares_used_per_item_after_spending(self):
        found, failures = modules.discover(ROOT / "modules")
        self.assertEqual(failures, {})
        rules = next(m for m in found if m.name == "stock").tables["movements"].bars
        self.assertEqual([r["key"] for r in rules], ["spending", "used", "wasted", "bought"])
        used = rules[1]
        self.assertEqual((used["per"], used["measure"], used["unit"], used["where"], used["by"]),
                         ("item", "sum", "unit", {"reason": "used"}, ["week", "month"]))

    def test_an_items_page_draws_what_was_used_and_links_the_full_page(self):
        self.move("2026-11-10", 1)
        self.move("2026-11-17", 1.5)
        page = self.page(f"/t/stock__items/{self.rice}")
        self.assertIn(">Used per week in kg</h2>", page)
        self.assertIn(f'href="/bars/{MOVES}/used?subject={self.rice}">Open used per week in kg</a>', page)
        month = self.words(f"/bars/{MOVES}/used?subject={self.rice}&by=month&unit=kg")
        self.assertIn("2.5 kg used, from 2 Stock outs", month)
        self.assertIn("Only Stock outs marked used are added up", month)

    def test_thrown_away_given_away_and_other_stock_outs_are_not_use(self):
        self.move("2026-11-17", 1)
        for reason in ("thrown_away", "given_away", "expired", "returned", "bought"):
            self.move("2026-11-17", 4, reason)
        month = self.words(f"/bars/{MOVES}/used?subject={self.rice}&by=month&unit=kg")
        self.assertIn("1 kg used, from 1 Stock out", month)
        self.assertNotRegex(month, r"\b(5|17) kg used")
