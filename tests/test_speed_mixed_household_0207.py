"""Tests for the mixed-household speed gate (decision 0207): three years of Money, medicine, receipts, feeding, routines, home care and fuel load once, and each page stays under a query ceiling that does not grow with the years."""
import io
import re
import sqlite3
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from support import ROOT, TempDirTestCase, freeze_today
import load_example
import time_pages
from dashboard.core import db, proposals, receipt_intake as intake, receipts, records, settings, startup

TODAY = date(2026, 11, 20)
MODULES = ("people", "pets", "pet_feeding", "medicine_doses", "medicine_plan", "medical", "money", "vehicles",
           "vehicle_running", "routines", "home_care", "stock")
# A loose backstop only (decision 0202): every page here took well under a second on a Linux laptop.
SECONDS = 4.0
COLOURS = ("red", "green", "blue", "gold", "plain", "small", "large", "fresh", "dried", "whole")
GOODS = ("beans", "rice", "pasta", "oats", "soap", "tissues", "batteries", "bandages", "candles", "teabags", "flour",
         "lentils")
CATEGORIES = ("pantry", "cleaning", "first_aid", "tools", "toiletries")
SPENDING = ("groceries_produce", "groceries_pantry", "groceries_dairy_eggs", "dining_takeaway", "dining_cafe",
            "utilities_electricity", "utilities_internet", "transport_public_transport", "health_pharmacy", "pets_food",
            "home_goods_cleaning_products", "personal_toiletries", None)  # None: not sorted yet


def days(first: date, last: date, every: int = 1):
    """Each day from `first` to `last`, `every` days apart."""
    for n in range(0, (last - first).days + 1, every):
        yield first + timedelta(days=n)


def build(data: Path, years: int = 3) -> dict:
    """Fill an empty data folder with an invented household with three years of records in many modules; return the
    counts made. Every name begins "Example" (nothing real is used) and the same records are made every time.
    `years` shortens or lengthens the history, to see which pages ask more as it grows (decision 0207)."""
    start = TODAY - timedelta(days=365 * years)
    report = startup.prepare(data, ROOT / "modules")
    assert not report.module_problems, report.module_problems
    conn = db.connect(data / "dashboard.db")
    conn.execute("PRAGMA synchronous=OFF")  # a throwaway folder: speed matters more than a crash-proof save
    try:
        registry = records.build_registry(report.loaded)
        for module in (m.name for m in report.loaded):
            settings.set_module_enabled(conn, module, module in MODULES)
        for key, value in (("country", "Australia"), ("time_zone", "UTC"), ("people", 4), ("pets", 2)):
            settings.put(conn, f"household.{key}", value)
        settings.put(conn, "backups.second_copy", False)
        settings.put(conn, "setup.done", True)
        clock = {"at": f"{TODAY.isoformat()}T12:00:00+00:00"}
        store = records.Records(conn, registry, clock=lambda: clock["at"])
        counts: dict[str, int] = {}

        def made(table: str, values: dict, saved: date | None = None) -> int:
            clock["at"] = f"{(saved or start).isoformat()}T12:00:00+00:00"
            counts[table] = counts.get(table, 0) + 1
            return store.create(table, values)

        people = [made("people__people", {"name": f"Example Person {i}", "lives_here": True}) for i in range(1, 5)]
        meds = {p: made("people__important_info", {"person": p, "kind": "medication", "detail": f"Example tablet {i}"})
                for i, p in enumerate(people[:3], 1)}
        # Medicine: a plan for three people, and a morning dose every day for two years (2,190 doses).
        for i, (person, med) in enumerate(meds.items()):
            made("medicine_plan__plans", {"person": person, "medication": med, "times": "08:00",
                                          "starts": start.isoformat(), "amount": 1, "unit": "tablet"})
            for day in days(max(start, TODAY - timedelta(days=729)), TODAY):
                made("medicine_doses__doses", {"recipient": person, "medication": med, "amount": 1, "unit": "tablet",
                                               "given_at": f"{day.isoformat()}T08:{10 + i:02d}:00",
                                               "given_by": people[0]}, day)
        # Pets: two pets fed once a day for three years, weighed every week.
        pets = [made("pets__pets", {"name": f"Example Pet {i}", "species": "dog"}) for i in (1, 2)]
        for i, pet in enumerate(pets):
            for n, day in enumerate(days(start, TODAY)):
                made("pet_feeding__servings", {"pet": pet, "given_at": f"{day.isoformat()}T07:3{i}:00", "kind": "bowl",
                                               "food": "Example kibble", "amount": 200, "unit": "g"}, day)
                if n % 7 == 0:
                    made("pets__weigh_ins", {"pet": pet, "day": day.isoformat(), "weight": 20 + (n % 11) / 10}, day)
        # Routines and Home care with a long Work done history.
        for i in range(10):
            routine = made("routines__routines", {"name": f"Example routine {i + 1}", "who": people[i % 2],
                                                  "repeat_count": 2, "repeat_unit": "weeks",
                                                  "first_due": start.isoformat(), "next_due": TODAY.isoformat()})
            for n, day in enumerate(days(start + timedelta(days=i), TODAY, 14)):
                made("routines__times", {"routine": routine, "outcome": "skipped" if n % 9 == 0 else "done",
                                         "done_on": day.isoformat(), "planned_for": day.isoformat()}, day)
        for i in range(8):
            job = made("home_care__jobs", {"name": f"Example home job {i + 1}", "kind": "other",
                                           "last_done": start.isoformat(), "repeat_count": 1, "repeat_unit": "months",
                                           "next_due": (TODAY + timedelta(days=i)).isoformat()})
            for day in days(start + timedelta(days=i), TODAY, 30):
                made("home_care__work_done", {"job": job, "done_on": day.isoformat()}, day)
        for i in range(2):
            kit = made("medical__kits", {"name": f"Example first aid kit {i + 1}", "kept": "home"})
            for day in days(start + timedelta(days=i), TODAY, 30):
                made("medical__kit_checks", {"kit": kit, "checked_on": day.isoformat()}, day)
        # Vehicles: fuel put in every twelve days with a reading each time, most months checked complete.
        cars = [made("vehicles__vehicles", {"name": f"Example Car {i}"}) for i in (1, 2)]
        for i, car in enumerate(cars):
            for n, day in enumerate(days(start + timedelta(days=i * 5), TODAY, 12)):
                made("vehicle_running__readings", {"vehicle": car, "read_at": f"{day.isoformat()}T17:00:00",
                                                   "distance": 20000 + n * 450, "unit": "km"}, day)
                made("vehicle_running__fuel", {"vehicle": car, "filled_at": f"{day.isoformat()}T17:05:00",
                                               "amount": f"{38 + n % 7}.5", "unit": "litres"}, day)
            for n in range(1, 12 * years):
                month = date(start.year + (start.month - 1 + n) // 12, (start.month - 1 + n) % 12 + 1, 1)
                if n % 5:
                    made("vehicle_running__complete_months", {"vehicle": car, "month_of": month.isoformat()}, month)
        # Money: four accounts, about 2,500 entries over three years, moves, plans, tags and linked money back.
        accounts = {kind: made("money__accounts", {"name": f"Example {words}", "kind": kind, "starting_balance": balance,
                                                   "starting_on": start.isoformat(), "last_digits": f"{1000 + i}"})
                    for i, (kind, words, balance) in enumerate((("everyday", "everyday account", "2400.00"),
                                                                ("savings", "savings", "8000.00"),
                                                                ("credit_card", "card", "-150.00"),
                                                                ("cash", "cash", "60.00")))}
        tags = [made("money__tags", {"name": f"Example tag {i}"}) for i in (1, 2, 3)]
        for scope, amount in (("group:groceries", "700.00"), ("transport_fuel", "180.00"), ("dining_cafe", "60.00"),
                              ("group:utilities", "320.00"), ("pets_food", "90.00")):
            made("money__budgets", {"scope": scope, "amount": amount, "starts_on": start.replace(day=1).isoformat(),
                                    "carry": "no"})
        refunds = []
        for n, day in enumerate(days(start, TODAY)):
            spend = {"account": accounts["credit_card" if n % 3 else "everyday"], "happened_on": day.isoformat(),
                     "direction": "out", "amount": f"{12 + (n * 37) % 140}.{n % 100:02d}",
                     "payee": f"Example shop {n % 9 + 1}", "category": SPENDING[n % len(SPENDING)]}
            if n % 5 == 0:
                spend["tags"] = [tags[n % 3]]
            out = made("money__transactions", spend, day)
            made("money__transactions", {"account": accounts["cash" if n % 4 else "everyday"],
                                         "happened_on": day.isoformat(), "direction": "out",
                                         "amount": f"{4 + n % 20}.50", "payee": "Example cafe",
                                         "category": "dining_cafe"}, day)
            if day.day == 2:
                made("money__transfers", {"from_account": accounts["everyday"], "to_account": accounts["cash"],
                                          "happened_on": day.isoformat(), "amount": "300.00"}, day)
            if n % 12 == 0:
                made("money__transactions", {"account": accounts["everyday"], "happened_on": day.isoformat(),
                                             "direction": "out", "amount": f"{55 + n % 30}.00",
                                             "payee": "Example fuel", "category": "transport_fuel",
                                             "vehicle": cars[n % 2]}, day)
            if n % 14 == 0:
                made("money__transactions", {"account": accounts["everyday"], "happened_on": day.isoformat(),
                                             "direction": "in", "amount": "2150.00", "payee": "Example pay",
                                             "category": "income_wages"}, day)
            if n % 60 == 7:
                back = made("money__transactions", {"account": accounts["credit_card"],
                                                    "happened_on": (day + timedelta(days=3)).isoformat(),
                                                    "direction": "in", "amount": "5.00", "payee": "Example shop 1"},
                                                   day + timedelta(days=3))
                refunds.append((back, out, day + timedelta(days=3)))
            if day.day == 1:
                made("money__transfers", {"from_account": accounts["everyday"], "to_account": accounts["savings"],
                                          "happened_on": day.isoformat(), "amount": "400.00"}, day)
            if day.day == 15:
                made("money__transfers", {"from_account": accounts["everyday"], "to_account": accounts["credit_card"],
                                          "happened_on": day.isoformat(), "amount": "1500.00"}, day)
        for back, out, day in refunds:
            made("money__money_back", {"money_in": back, "money_out": out}, day)
        # Stock: 120 supplies of every kind in five places; a receipt each month brought in through Review and
        # accepted, and the last few receipts and a spreadsheet of 150 rows still waiting.
        places = [made("stock__places", {"name": f"Example {room}"}) for room in
                  ("pantry", "laundry", "garage", "bathroom", "hall cupboard")]
        names = [f"Example {c} {g}" for g in GOODS for c in COLOURS][:120]
        for i, name in enumerate(names):
            made("stock__items", {"name": name, "category": CATEGORIES[i % 5], "unit": "packs", "quantity": 4,
                                  "minimum": 2, "place": places[i % 5]})
        conn.execute("PRAGMA foreign_keys=ON")
        for n, day in enumerate(days(start, TODAY, 30)):
            lines = [f"{names[(n * 7 + k * 13) % 120]} x2 {3 + k}.{n % 10}0" for k in range(8)]
            reading = intake.read("\n".join(lines + ["Unknown example thing 2.00"]))
            intake.match(store, reading)
            entries, problems = intake.build(store, reading, {}, {k: "2" for k in range(1, 10)}, day.isoformat())
            assert not problems, problems
            batch = proposals.stage_receipt(conn, entries, {"purchase_date": day.isoformat(),
                                                            "shop_label": f"Example market {n % 3 + 1}"})
            counts["receipts"] = counts.get("receipts", 0) + 1
            if day < TODAY - timedelta(days=100):  # decided on Review: rows accepted, the unknown line skipped
                proposals.accept_batch(conn, registry, batch)
                for (line_id,) in conn.execute("SELECT id FROM core__proposals WHERE batch_id = ? AND status = "
                                               "'pending'", (batch,)).fetchall():
                    receipts.skip(conn, line_id)
                receipts.finish(conn, batch)
        rows = [(k + 2, "stock__movements", {"item": 1 + k % 120, "reason": "bought", "amount": 1,
                                              "happened_on": (TODAY - timedelta(days=k % 60)).isoformat()})
                for k in range(150)]
        proposals.stage_import(conn, "Example supplies.csv", rows)
        load_example.load_views(conn, registry, [
            {"name": "Example car and pets", "on_home": True, "panels": [
                {"kind": "chart", "source": "pets.weigh_ins", "subject": "Example Pet 1", "period": "1y"},
                {"kind": "costs", "source": "money.transactions", "key": "vehicle", "subject": "Example Car 1",
                 "period": "12"},
                {"kind": "due", "period": "this"}]},
            {"name": "Example jobs and fuel", "on_home": False, "panels": [
                {"kind": "costs", "source": "money.transactions", "key": "vehicle", "subject": "Example Car 2",
                 "period": "36"},
                {"kind": "table", "source": "home_care.jobs", "columns": ["name", "next_due"],
                 "sort": {"column": "next_due", "desc": False}}]}])
        return counts
    finally:
        conn.close()


def bank_file() -> bytes:
    """An invented bank file of 28 rows, for the bring-in preview."""
    return ("Date,Description,Amount\n" + "".join(f"{d:02d}/10/2026,Example shop {d},-{d}.50\n"
                                                  for d in range(1, 29))).encode()


class MixedHouseholdTests(TempDirTestCase):
    """The household is built once for the class (about 10 seconds here) and only read by the tests."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._keep = tempfile.TemporaryDirectory()
        cls.data = Path(cls._keep.name) / "data"
        cls.counts = build(cls.data)
        real = db.connect
        try:
            cls.app, cls.client, cls.bucket = time_pages.client_for(cls.data, ROOT / "modules")
        finally:
            cls.counting, db.connect = staticmethod(db.connect), real  # counting is switched on per test only

    @classmethod
    def tearDownClass(cls):
        cls._keep.cleanup()
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        self.conn = sqlite3.connect(self.data / "dashboard.db")
        self.conn.row_factory = sqlite3.Row
        self.addCleanup(self.conn.close)
        patcher = mock.patch.object(db, "connect", self.counting)
        patcher.start()
        self.addCleanup(patcher.stop)

    def one(self, sql, params=()):
        return self.conn.execute(sql, params).fetchone()[0]

    def open(self, method, path, form=None):
        self.bucket.clear()
        started = time.perf_counter()
        if method == "POST":
            data = dict(form or {}, _csrf=self.app.config["CSRF_TOKEN"])
            if "file" in data:
                data["file"] = (io.BytesIO(data["file"]), "example.csv")
            response = self.client.post(path, base_url=time_pages.BASE, data=data)
        else:
            response = self.client.get(path, base_url=time_pages.BASE)
        seconds = time.perf_counter() - started
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True), len(self.bucket), seconds

    # ----- the household -------------------------------------------------------------------------------------
    def test_the_household_is_as_described(self):
        counts = {t: self.one(f"SELECT COUNT(*) FROM {t} WHERE deleted_at IS NULL") for t in
                  ("money__transactions", "money__transfers", "money__money_back", "medicine_doses__doses",
                   "pet_feeding__servings", "routines__times", "home_care__work_done", "vehicle_running__fuel")}
        self.assertEqual(counts, {"money__transactions": 2382, "money__transfers": 108, "money__money_back": 19,
                                  "medicine_doses__doses": 2190, "pet_feeding__servings": 2192,
                                  "routines__times": 784, "home_care__work_done": 296, "vehicle_running__fuel": 183})
        self.assertEqual(self.one("SELECT COUNT(DISTINCT substr(happened_on, 1, 7)) FROM money__transactions"), 37)
        receipts_in = self.one("SELECT COUNT(*) FROM core__helper_batches WHERE receipt_json IS NOT NULL")
        waiting = self.one("SELECT COUNT(*) FROM core__proposals WHERE status = 'pending'")
        self.assertEqual((receipts_in, waiting), (37, 177))  # 34 receipts decided; 3 (27 rows) and 150 rows waiting
        self.assertGreater(self.one("SELECT COUNT(*) FROM stock__movements WHERE deleted_at IS NULL"), 250)
        names = [r[0] for t in ("people__people", "pets__pets", "vehicles__vehicles", "money__accounts",
                                "stock__items", "routines__routines") for r in self.conn.execute(f"SELECT name FROM {t}")]
        self.assertTrue(all(n.startswith("Example ") for n in names))

    # ----- the gate ------------------------------------------------------------------------------------------
    def pages(self) -> list[tuple[str, str, str, dict, int]]:
        """(label, method, path, form, ceiling on database questions). Each ceiling has room over what was measured
        (decision 0207) and does not grow with the years: the one-year household asked the same on every page."""
        person = self.one("SELECT MIN(id) FROM people__people")
        pet = self.one("SELECT MIN(id) FROM pets__pets")
        car = self.one("SELECT MIN(id) FROM vehicles__vehicles")
        card = self.one("SELECT id FROM money__accounts WHERE kind = 'credit_card'")
        everyday = self.one("SELECT id FROM money__accounts WHERE kind = 'everyday'")
        pay = self.one("SELECT MAX(id) FROM money__transactions WHERE payee = 'Example pay'")
        views = [r[0] for r in self.conn.execute("SELECT id FROM core__views ORDER BY id")]
        return [
            # Home also checks every measure for Noticed in your records (decision 0225): 120 measured, one question
            # per list of records rather than one per record. The pinned view's weights chart drawn on its card
            # (decision 0265) adds 12, so 135 became 150.
            ("Home with This week at a glance", "GET", "/", {}, 166),  # 165 with 0392 plus one for the text size (0391); 166 to 165 with 0392; 153 to 166: Read or Edit, and the data health check once a day (0382); # 150 to 151: the menu lists views on every page (decision 0340); 151 to 152: which lists are not everyone's (0375); 152 to 153: how much this person sees (0379)
            ("Noticed in your records", "GET", "/analysis/noticed", {}, 30),
            ("Needs attention", "GET", "/attention", {}, 40),
            ("Money accounts, shown", "POST", "/ledger/money", {}, 20),
            ("A Money account with three years of entries", "GET", f"/ledger/money/account/{card}", {}, 25),
            ("A Money account, shown", "POST", f"/ledger/money/account/{card}", {}, 30),
            ("Money month", "GET", "/ledger/money/month?month=2026-10", {}, 15),
            ("Money month, shown", "POST", "/ledger/money/month", {"month": "2026-10"}, 25),
            ("Money year", "GET", "/ledger/money/year", {}, 12),
            ("Money year, shown", "POST", "/ledger/money/year", {"year": "2025"}, 25),
            ("Money plan, shown", "POST", "/ledger/money/plan", {"month": "2026-10"}, 40),
            ("Money back: choose the purchase", "POST", f"/ledger/money/money-back/{pay}", {}, 25),
            ("Money back: search the purchases", "POST", f"/ledger/money/money-back/{pay}/pick", {"words": "shop"}, 25),
            ("Transactions list", "GET", "/t/money__transactions", {}, 14),  # 13 to 14: the text size (0391)
            # Each of the file's 28 rows is checked for real before it is shown (decision 0150): this grows with
            # the file, never with the household.
            ("Bank file preview, 28 rows", "POST", f"/ledger/money/account/{everyday}/bring-in/read",
             {"shown": "1", "file": bank_file()}, 425),  # 420 to 425: whether what a new row links to is a sample (0411)
            ("Spent per month", "GET", "/bars/stock__movements/spending?by=month", {}, 15),
            ("Spent per month, shown", "POST", "/bars/stock__movements/spending?by=month", {}, 60),
            ("Dose calendar", "GET", "/calendar/medicine_doses__doses?month=2026-11", {}, 25),
            ("Dose calendar, shown", "POST", "/calendar/medicine_doses__doses", {"month": "2026-11"}, 65),
            ("Dose calendar a year ago, shown", "POST", "/calendar/medicine_doses__doses", {"month": "2025-11"}, 65),
            ("Doses by day", "GET", "/daily/medicine_doses__doses", {}, 21),  # 20 to 21: the text size (0391)
            ("Doses by day, shown", "POST", "/daily/medicine_doses__doses", {"subject": str(person)}, 31),  # 30 to 31: the text size is read once a page (0391)
            ("Review: three receipts and a spreadsheet waiting", "GET", "/review", {}, 60),
            ("Month by month", "GET", "/outcomes", {}, 15),
            ("My views", "GET", "/views", {}, 20),
            ("My view with a chart, running costs and due dates", "GET", f"/views/{views[0]}", {}, 45),
            ("The same view, shown", "POST", f"/views/{views[0]}/show", {}, 55),
            ("My view with three years of running costs, shown", "POST", f"/views/{views[1]}/show", {}, 20),
            ("Person timeline", "GET", f"/timeline/people__people/{person}", {}, 12),
            ("Person timeline, shown", "POST", f"/timeline/people__people/{person}", {}, 70),
            ("Pet timeline", "GET", f"/timeline/pets__pets/{pet}", {}, 20),
            ("Vehicle timeline, Earlier", "GET", f"/timeline/vehicles__vehicles/{car}?before=2025-01-01", {}, 15),
            ("Person page", "GET", f"/t/people__people/{person}", {}, 40),
            ("Pet page", "GET", f"/t/pets__pets/{pet}", {}, 47),  # 46 to 47: the text size (0391)
            ("Vehicle page with Fuel and distance", "GET", f"/t/vehicles__vehicles/{car}", {}, 45),
            ("Fuel and distance", "GET", f"/compare-months/vehicle_running__fuel/distance?subject={car}", {}, 25),
            ("Things to do: Calendar", "GET", "/to-do/calendar?month=2026-11", {}, 50),
        ]

    def test_every_page_stays_under_its_query_ceiling_and_opens_in_time(self):
        for label, method, path, form, ceiling in self.pages():
            with self.subTest(page=label):
                _, asked, seconds = self.open(method, path, form)
                self.assertLessEqual(asked, ceiling, f"{label}: {asked} database questions")
                self.assertLess(seconds, SECONDS, f"{label}: {seconds:.2f} s")

    def test_reading_ahead_shows_exactly_what_reading_one_by_one_showed(self):
        """Pages with reads kept and read ahead in one go (0199, 0202, 0207) against the same pages read one by one."""
        stamp = re.compile(r"\d{1,2}(:|%3A)\d\d( ?[ap]m)?")
        car = self.one("SELECT MIN(id) FROM vehicles__vehicles")
        paths = ["/review", f"/t/vehicles__vehicles/{car}", "/", "/analysis/noticed",
                 "/calendar/medicine_doses__doses?month=2026-11",
                 f"/compare-months/vehicle_running__fuel/distance?subject={car}"]
        ahead = {p: stamp.sub("TIME", self.open("GET", p)[0]) for p in paths}
        with mock.patch.object(db, "keep_reads", lambda conn: None):
            for path in paths:
                self.assertEqual(stamp.sub("TIME", self.open("GET", path)[0]), ahead[path], path)

    # ----- what a household sees -----------------------------------------------------------------------------
    def test_review_lists_every_waiting_receipt_and_row(self):
        page = self.open("GET", "/review")[0]
        self.assertEqual(len(re.findall(r"Example market \d", page)), 3)
        self.assertIn("Import &#39;Example supplies.csv&#39; · 150 rows waiting", page)

    def test_fuel_and_distance_counts_the_checked_months(self):
        car = self.one("SELECT MIN(id) FROM vehicles__vehicles")
        page = self.open("GET", f"/compare-months/vehicle_running__fuel/distance?subject={car}")[0]
        self.assertIn("Example Car 1", page)


if __name__ == "__main__":
    unittest.main()
