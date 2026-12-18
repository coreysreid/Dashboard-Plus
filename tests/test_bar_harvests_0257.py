"""Tests for harvests over time (decision 0257): each planting's page draws what was picked per week or month, one unit at a time, with harvests that have no amount counted apart and never read as nothing."""
import re
import shutil

from support import ROOT, TempDirTestCase
from test_bar_charts import BarsTestCase
from dashboard.core import daily, db, modules, records, settings, startup

HARVESTS = "garden__harvests"


class HarvestTestCase(BarsTestCase):
    MODULES = ("people", "stock", "garden")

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
        place = self.store.create("stock__places", {"name": "Back yard"})
        bed = self.store.create("garden__beds", {"name": "Bed 1", "place": place})
        crop = self.store.create("garden__crops", {"name": "Tomato"})
        self.planting = self.store.create("garden__plantings", {"name": "Tomatoes 2026", "bed": bed, "crop": crop,
                                                                "planted_on": "2026-09-01"})

    def pick(self, day, amount=None, unit=None):
        values = {"planting": self.planting, "harvested_on": day}
        if amount is not None:
            values.update(amount=amount, unit=unit)
        return self.store.create(HARVESTS, values)

    def words(self, path: str) -> str:
        page = re.sub(r"<style.*?</style>", " ", self.page(path), flags=re.S)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))


class HarvestTests(HarvestTestCase):
    def test_the_garden_declares_harvests_per_planting_one_unit_at_a_time(self):
        found, failures = modules.discover(ROOT / "modules")
        self.assertEqual(failures, {})
        rule = next(m for m in found if m.name == "garden").tables["harvests"].bars[0]
        self.assertEqual((rule["per"], rule["measure"], rule["amount"], rule["unit"], rule["by"]),
                         ("planting", "sum", "amount", "unit", ["week", "month"]))

    def test_a_plantings_page_draws_what_was_picked_and_links_the_full_page(self):
        self.pick("2026-11-10", 0.5, "kg")
        self.pick("2026-11-17", 1.25, "kg")
        page = self.page(f"/t/garden__plantings/{self.planting}")
        self.assertIn(">Harvested per week in kg</h2>", page)
        self.assertIn(f'href="/bars/{HARVESTS}/picked?subject={self.planting}">Open harvested per week in kg</a>',
                      page)
        month = self.words(f"/bars/{HARVESTS}/picked?subject={self.planting}&by=month&unit=kg")
        self.assertIn("1.75 kg picked, from 2 harvests", month)
        self.assertIn("Only harvests written down are added up, so this may not be everything the planting gave.",
                      month)

    def test_units_are_never_added_and_a_harvest_with_no_amount_is_counted_apart(self):
        self.pick("2026-11-17", 1.25, "kg")
        self.pick("2026-11-17", 6, "items")
        self.pick("2026-11-18")
        text = self.words(f"/bars/{HARVESTS}/picked?subject={self.planting}&by=week&unit=items")
        self.assertIn("6 items picked, from 1 harvest", text)
        self.assertIn("1 harvest has no amount, so it is counted but not added.", text)
        self.assertIn("Also recorded in another unit, not added and never converted: 1.25 kg.", text)
        self.assertNotIn("7.25", text)
