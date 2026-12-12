"""Tests for My views' running costs and due-this-month panels (decision 0166): Money out linked to one vehicle by category with amounts only after Show, every list's due dates in one calendar month with private lists counted until Show, empty periods, a deleted vehicle, a module switched off, print, the builder and the example."""
import json
import re
import shutil
import unittest
from datetime import date

from unittest import mock
from support import ROOT, TempDirTestCase
from test_bar_charts import BASE, TODAY, BarsTestCase
from dashboard.core import db, modules, my_views, records, records_ledger, settings, startup
from dashboard.web import my_view_panels as panels

ACCOUNTS, MONEY, CARS = "money__accounts", "money__transactions", "vehicles__vehicles"
SERVICES, JOBS, KITS = "vehicles__services", "home_care__jobs", "medical__kits"
PAYEE = "Example Sentinel Garage"  # an invented payee: never on a view, before or after Show
COSTS = f"costs:{MONEY}:vehicle"

SECRET_MODULE = '''[tables.checks]
title = "Private checks"
description = "Invented private checks for a test."
private = true
columns.name = { type = "text", required = true }
columns.due_on = { type = "date" }

[tables.checks.watch]
expiring = { date = "due_on", warn_days = 30, wording = "due", what = "private check" }
'''


class SourcesCase(BarsTestCase):
    MODULES = ("people", "stock", "pets", "routines", "vehicles", "money", "home_care", "medical")

    def setUp(self):
        TempDirTestCase.setUp(self)
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "household.country", "Australia")
        settings.set_module_enabled(self.conn, "money", True)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.web = self.client()
        self.car = self.store.create(CARS, {"name": "Family car"})
        self.van = self.store.create(CARS, {"name": "Work van"})
        self.aud = self.account("Everyday account", "AUD")
        self.usd = self.account("Travel card", "USD")

    def account(self, name, currency):
        return self.store.create(ACCOUNTS, {"name": name, "kind": "everyday", "currency": currency,
                                            "starting_on": "2026-01-01"})

    def job(self, name, due):
        return self.store.create(JOBS, {"name": name, "kind": "gutters", "next_due": due})

    def money(self, amount, day, category="transport_fuel", vehicle=None, direction="out", account=None):
        values = {"account": account or self.aud, "happened_on": day, "direction": direction, "amount": amount,
                  "category": category, "payee": PAYEE}
        if vehicle is not False:
            values["vehicle"] = vehicle or self.car
        return self.store.create(MONEY, values)

    def post(self, path, data=None, status=302):
        response = self.web.post(path, data=dict(data or {}, _csrf=self.web.csrf), base_url=BASE)
        self.assertEqual(response.status_code, status, f"{path}: {response.get_data(as_text=True)[:400]}")
        return response

    def make(self, name="The car and this month", on_home=False) -> int:
        response = self.post("/views/new", {"name": name, **({"on_home": "1"} if on_home else {})})
        return int(re.search(r"/views/(\d+)/add", response.headers["Location"]).group(1))

    def costs(self, view, period="this", subject=None, status=302):
        return self.post(f"/views/{view}/panels", {"source": COSTS, "subject": subject or self.car, "period": period},
                         status=status)

    def due(self, view, period="this", status=302):
        return self.post(f"/views/{view}/panels", {"source": "due::", "period": period}, status=status)

    def view(self, view_id):
        return self.page(f"/views/{view_id}", self.web)


class RunningCostsTests(SourcesCase):
    def setUp(self):
        super().setUp()
        self.money("68.00", "2026-11-03")
        self.money("249.00", "2026-11-10", category="transport_vehicle_maintenance")
        self.money("72.40", "2026-11-17")
        self.money("812.00", "2026-11-12", category="transport_registration_tax")
        self.money("15.00", "2026-11-18", vehicle=False)  # not linked to a vehicle: never counted
        self.money("40.00", "2026-11-11", vehicle=self.van)  # another vehicle
        self.money("20.00", "2026-11-19", direction="in")  # money in: never taken off
        self.money("55.00", "2026-10-28")  # last month
        self.money("30.00", "2026-11-14", account=self.usd)  # another currency: its own total

    def test_the_core_adds_money_out_by_category_per_currency_in_whole_months(self):
        led = records_ledger.of_module(self.registry, "money")
        blocks = records_ledger.costs(self.conn, led, "vehicle", self.car, date(2026, 11, 1), date(2026, 11, 30))
        self.assertEqual([(b["currency"], b["total"], b["count"]) for b in blocks],
                         [("AUD", 120140, 4), ("USD", 3000, 1)])
        self.assertEqual([(c["name"], c["total"]) for c in blocks[0]["categories"]],
                         [("Getting around › Petrol and diesel", 14040),
                          ("Getting around › Vehicle service and repair", 24900),
                          ("Getting around › Vehicle registration", 81200)])
        self.assertEqual(records_ledger.costs(self.conn, led, "account", self.aud, date(2026, 11, 1),
                                              date(2026, 11, 30)), [], "only a declared link is added up")
        self.assertEqual(my_views.cost_bounds("3", TODAY), (date(2026, 9, 1), date(2026, 11, 30)))
        self.assertEqual(my_views.cost_bounds("last", date(2027, 1, 15)), (date(2026, 12, 1), date(2026, 12, 31)))
        self.assertEqual(my_views.cost_bounds("12", TODAY), (date(2025, 12, 1), date(2026, 11, 30)))
        self.assertEqual(my_views.cost_bounds("last_year", TODAY), (date(2025, 1, 1), date(2025, 12, 31)))

    def test_amounts_only_after_a_pressed_show_and_never_printed(self):
        view = self.make(on_home=True)
        self.costs(view)
        for path in (f"/views/{view}", f"/views/{view}?show=1", "/views", "/", f"/views/{view}/edit"):
            page = self.page(path, self.web)
            for secret in ("1,201.40", "812.00", "68.00", "Petrol and diesel", PAYEE):
                self.assertNotIn(secret, page, path)
        page = self.view(view)
        self.assertIn("Running costs · Family car", page)
        self.assertIn("The car and this month", page, "a view of Money's lists keeps its own name (decision 0159)")
        self.assertIn("5 Money out entries. Amounts are private", page)
        self.assertIn(f'action="/views/{view}/show"', page)
        response = self.post(f"/views/{view}/show", status=200)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        shown = response.get_data(as_text=True)
        for words in ("1,201.40 AUD", "812.00 AUD", "30.00 USD", "Petrol and diesel", "Money back is not taken off"):
            self.assertIn(words, shown)
        self.assertNotIn(PAYEE, shown, "a payee is never part of running costs")
        self.assertNotIn("40.00", shown, "another vehicle's Money out")
        self.assertNotIn("55.00", shown, "last month")
        self.assertIn('class="view-private" data-costs-shown', shown)
        self.assertIn(".view-private { display: none; }", shown)
        self.assertIn("These amounts are not printed.", shown)
        self.assertNotIn("1,201.40", self.view(view), "a reload closes it again")

    def test_an_empty_period_says_so(self):
        view = self.make()
        self.costs(view, period="last_year")
        self.assertIn("No Money out is linked to this in this period.", self.view(view))
        shown = self.post(f"/views/{view}/show", status=200).get_data(as_text=True)
        self.assertIn("No Money out is linked to this in this period.", shown)
        self.assertIn("01/01/25 to 31/12/25", shown)

    def test_a_deleted_vehicle_is_never_replaced_by_one_with_the_same_name(self):
        view = self.make()
        self.costs(view)
        self.store.delete(CARS, self.car)
        twin = self.store.create(CARS, {"name": "Family car"})
        self.money("99.00", "2026-11-15", vehicle=twin)
        page = self.view(view)
        self.assertIn(my_views.GONE_RECORD, page)
        self.assertNotIn("1 Money out entry", page)
        shown = self.post(f"/views/{view}/show", status=200).get_data(as_text=True)
        self.assertNotIn("99.00", shown)
        self.assertIn(my_views.GONE_RECORD, self.page(f"/views/{view}/edit", self.web))

    def test_money_or_vehicles_switched_off_explains_itself_and_keeps_the_view(self):
        view = self.make()
        self.costs(view)
        for module in ("money", "vehicles"):
            settings.set_module_enabled(self.conn, module, False)
            page = self.view(view)
            self.assertIn(my_views.OFF, page, module)
            self.assertNotIn("Money out entries", page, module)
            settings.set_module_enabled(self.conn, module, True)
        self.assertIn("5 Money out entries", self.view(view))
        self.assertEqual(len(my_views.get(self.conn, view)["panels"]), 1)

    def test_the_builder_offers_running_costs_with_plain_words_and_its_periods(self):
        view = self.make()
        page = self.page(f"/views/{view}/add", self.web)
        self.assertIn(f'<option value="{COSTS}">Running costs: Money out for one of vehicles, by category (table)'
                      f'</option>', page)
        page = self.page(f"/views/{view}/add?source={COSTS}", self.web)
        self.assertIn("Amounts are private", page)
        for words in ("This month", "Last month", "This month and the 2 before", "This year"):
            self.assertIn(words, page)
        self.costs(view, period="10y", status=400)
        self.costs(view, subject=99999, status=400)
        self.costs(view)
        self.costs(view, subject=self.van, period="last")
        saved = my_views.get(self.conn, view)["panels"]
        self.assertEqual(saved[0], {"kind": "costs", "table": MONEY, "key": "vehicle", "period": "this",
                                    "subject": my_views.subject_ref(self.conn, CARS, self.car)})
        self.assertNotIn("amount", json.dumps(saved), "a definition holds choices only, never a value")

    def test_a_transaction_names_its_vehicle_only_if_it_wants_to(self):
        plain = self.money("10.00", "2026-11-02", vehicle=False)
        self.assertIsNone(self.store.get(MONEY, plain)["vehicle"])
        self.assertIn('name="vehicle"', self.page(f"/t/{MONEY}/new", self.web))


class CostsDeclarationTests(TempDirTestCase):
    def problems(self, costs: str) -> str:
        folder = self.tmp / str(len(list(self.tmp.iterdir()))) / "money"
        shutil.copytree(ROOT / "modules" / "money", folder)
        path = folder / "tables.toml"
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(r"^costs = .*$", costs, text, flags=re.M), encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        return str(caught.exception)

    def test_money_declares_one_running_costs_link(self):
        found, problems = modules.discover(ROOT / "modules")
        self.assertEqual(problems, {})
        money = next(m for m in found if m.name == "money")
        self.assertEqual(money.tables["transactions"].ledger["costs"], [{"per": "vehicle", "title": "Running costs"}])
        self.assertFalse(money.tables["transactions"].columns["vehicle"].required)
        self.assertIn("vehicles", money.optional_requires)

    def test_a_wrong_costs_declaration_is_explained(self):
        for bad in ('costs = [{ per = "account", title = "Costs" }]', 'costs = [{ per = "payee", title = "Costs" }]',
                    'costs = [{ per = "vehicle", title = "" }]', 'costs = [{ per = "vehicle" }]', 'costs = "vehicle"'):
            self.assertIn("costs", self.problems(bad), bad)


class DueThisMonthTests(SourcesCase):
    def setUp(self):
        super().setUp()
        self.store.update(CARS, self.car, {"registration_due": "2026-11-27"})
        self.service = self.store.create(SERVICES, {"vehicle": self.van, "name": "Brake check",
                                                    "next_due": "2026-11-05"})
        self.gutters = self.job("Clean the gutters", "2026-11-24")
        self.job("Paint the fence", "2026-12-09")
        self.job("Fix the tap", "2026-10-02")  # late from before this month
        self.store.create(KITS, {"name": "Car first aid kit", "kept": "vehicle", "next_check": "2026-11-21"})

    def test_one_table_across_lists_in_this_calendar_month_soonest_first(self):
        view = self.make(on_home=True)
        self.due(view)
        page = self.view(view)
        table = page.split("data-due-table")[1].split("</table>")[0]
        names = re.findall(r'<td data-label="What">([^<]+)</td>', table)
        self.assertEqual(names, ["Work van: Brake check", "Car first aid kit", "Clean the gutters", "Family car"])
        for words in ("05/11/26, late", "Kit check", "Registration or vehicle tax", "Home care", "First aid",
                      "November 2026", "1 more is late from before this month"):
            self.assertIn(words, page)
        self.assertNotIn("Paint the fence", page, "next month")
        self.assertIn("Due this month", self.page("/", self.web))
        self.assertNotIn(f'action="/views/{view}/show"', page, "nothing private here, so no Show")

    def test_next_month_and_an_empty_month(self):
        view = self.make()
        self.due(view, period="next")
        page = self.view(view)
        self.assertIn("Paint the fence", page)
        self.assertIn("December 2026", page)
        self.assertNotIn("Clean the gutters", page)
        self.assertNotIn("late from before", page)
        self.conn.execute(f"UPDATE {JOBS} SET deleted_at = '2026-11-20' WHERE name = 'Paint the fence'")
        page = self.view(view)
        self.assertIn("Nothing due in December 2026, from the dates you recorded. This does not mean every household task is "
                      "done.", page)

    def test_a_module_switched_off_leaves_the_table_and_all_off_explains_itself(self):
        view = self.make()
        self.due(view)
        settings.set_module_enabled(self.conn, "home_care", False)
        page = self.view(view)
        self.assertNotIn("Clean the gutters", page)
        self.assertIn("Car first aid kit", page)
        for module in ("vehicles", "medical", "pets", "routines", "stock"):  # Stock's use-by dates too (0187)
            settings.set_module_enabled(self.conn, module, False)
        self.assertIn(my_views.OFF, self.view(view))
        self.assertEqual(len(my_views.get(self.conn, view)["panels"]), 1)

    def test_a_done_or_deleted_record_leaves_at_once(self):
        view = self.make()
        self.due(view)
        self.store.update(JOBS, self.gutters, {"next_due": "2027-01-10"})
        self.store.delete(SERVICES, self.service)
        page = self.view(view)
        self.assertNotIn("Clean the gutters", page)
        self.assertNotIn("Brake check", page)

    def test_the_builder_offers_one_month_choice_and_no_repeats(self):
        view = self.make()
        page = self.page(f"/views/{view}/add", self.web)
        self.assertIn('<option value="due::">Due in one month, from every list (table)</option>', page)
        page = self.page(f"/views/{view}/add?source=due::", self.web)
        self.assertIn("the same dates as Things to do", page)
        self.assertIn("Due next month", page)
        self.due(view, period="sometime", status=400)
        self.due(view)
        self.assertIn("already has that panel", self.due(view, status=400).get_data(as_text=True))
        self.due(view, period="next")
        self.assertEqual([p["period"] for p in my_views.get(self.conn, view)["panels"]], ["this", "next"])
        self.assertEqual(my_views.get(self.conn, view)["panels"][0], {"kind": "due", "table": "", "period": "this"})

    def test_print_keeps_public_rows_and_the_panel_with_running_costs(self):
        self.money("68.00", "2026-11-03")
        view = self.make()
        self.costs(view)
        self.due(view)
        page = self.view(view)
        self.assertIn("Printed The car and this month. Private details are never printed from a view.", page)
        self.assertIn('data-due-table', page)
        self.assertNotIn('<tr class="view-private"', page)
        shown = self.post(f"/views/{view}/show", status=200).get_data(as_text=True)
        self.assertIn("68.00 AUD", shown)
        self.assertIn("Clean the gutters", shown)


class PrivateDueTests(SourcesCase):
    """A private list can't keep due dates today (the module check below), so the due table never reads one. If a
    later decision allows it, its rows are only counted until a pressed Show: checked here by marking Home care's
    jobs private for one test."""

    def setUp(self):
        super().setUp()
        self.job("Example sentinel private job", "2026-11-23")
        self.job("Example later private job", "2026-11-29")
        self.store.create(KITS, {"name": "Car first aid kit", "kept": "vehicle", "next_check": "2026-11-21"})
        patcher = mock.patch.object(self.registry[JOBS].table, "private", True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_private_list_is_counted_until_a_pressed_show_and_never_printed(self):
        hidden = "Example private month"
        view = self.make(hidden, on_home=True)
        self.due(view)
        for path in (f"/views/{view}", f"/views/{view}?show=1", "/views", f"/views/{view}/edit"):
            page = self.page(path, self.web)
            self.assertNotIn("sentinel private job", page, path)
            self.assertNotIn(hidden, page, path)
            self.assertIn("Private view", page, path)
        home = self.page("/", self.web)
        self.assertNotIn(hidden, home)
        self.assertIn("Private view", home.split('data-home-view')[1].split("</section>")[0])
        page = self.view(view)
        self.assertIn("2 private items also due. Private", page)
        self.assertIn("Car first aid kit", page, "public rows still show")
        response = self.post(f"/views/{view}/show", status=200)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        shown = response.get_data(as_text=True)
        self.assertIn("Example sentinel private job", shown)
        self.assertEqual(shown.count('<tr class="view-private">'), 2)
        self.assertIn("Private items are not printed.", shown)
        self.assertIn(".view-private { display: none; }", shown)
        self.assertNotIn(hidden, shown)
        self.assertNotIn("sentinel private job", self.view(view), "a reload closes it again")

    def test_the_source_is_private_in_the_builder(self):
        self.assertTrue(panels.due_source(self.registry)["private"])
        view = self.make()
        self.assertIn("Private lists show only how many", self.page(f"/views/{view}/add?source=due::", self.web))

    def test_a_private_list_with_due_dates_does_not_load(self):
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(self.make_module("secrets", tables=SECRET_MODULE, labels=None))
        self.assertIn("a private table can't use 'watch'", str(caught.exception))


class ExampleTests(unittest.TestCase):
    def test_the_smiths_have_a_car_and_this_month_view_that_draws(self):
        import tempfile
        from pathlib import Path
        import load_example
        with tempfile.TemporaryDirectory() as folder:
            load_example.load("smith", Path(folder) / "smith", today=TODAY)
            conn = db.connect(Path(folder) / "smith" / "dashboard.db")
            try:
                found, _ = modules.discover(ROOT / "modules")
                store = records.Records(conn, records.build_registry(found))
                known = panels.known_tables(found)
                view = next(v for v in my_views.views(conn) if v["name"] == "The car and this month")
                self.assertFalse(view["on_home"])
                self.assertEqual([p["kind"] for p in view["panels"]], ["costs", "due"])
                self.assertEqual([panels.check(store, p, known)[1] for p in view["panels"]], [None, None])
                closed = panels.render(store, view["panels"][0], known, TODAY)
                self.assertEqual((closed["count"], closed["blocks"]), (3, []))
                shown = panels.render(store, view["panels"][0], known, TODAY, show=True)
                self.assertEqual(shown["blocks"][0]["total"], "210.50 AUD")
                self.assertTrue(panels.render(store, view["panels"][1], known, TODAY)["rows"])
                linked = conn.execute(f"SELECT COUNT(*) FROM {MONEY} WHERE vehicle IS NOT NULL").fetchone()[0]
                self.assertEqual(linked, 3, "the three fuel lines name the car; no line was added")
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
