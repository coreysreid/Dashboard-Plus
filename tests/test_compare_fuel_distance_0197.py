"""Tests for Fuel and distance (decision 0197): fuel put in between a month's first and last odometer reading beside the distance between them, gaps kept as gaps, exact unit conversion, no causation words, "Not enough to compare yet", private lists refused and helpers kept out."""
import re
import shutil
from datetime import date, datetime, timezone
from decimal import Decimal

from support import ROOT, freeze_today
from dashboard.core import compare_months as compare, daily, helpers, modules, proposals, settings
from dashboard.web.app import create_app
from dashboard.web.compare_month_pages import number
from test_module_vehicle_running import BASE, PORT, READINGS, RunningTestCase
import load_example

FUEL, MONTHS = "vehicle_running__fuel", "vehicle_running__complete_months"
TODAY = date(2026, 12, 12)
NOW = datetime(2026, 12, 12, 1, 0, tzinfo=timezone.utc)  # Saturday 12 Dec 2026, 12:00 in Sydney
NOT_YET = "Not enough to compare yet"
ADVICE = re.compile(r"\b(should|try|recommend|better|worse|improve|efficient|save fuel|good|bad)\b", re.I)


def words(page: str) -> str:
    main = page[page.index("<main>"):page.index("</main>")] if "<main>" in page else page
    main = re.sub(r"<svg.*?</svg>", " ", main, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'")


class FuelTestCase(RunningTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        settings.put(self.conn, daily.ZONE_KEY, "Australia/Sydney")
        settings.put(self.conn, "household.country", "Australia")
        self.info = self.registry[FUEL]

    def fill(self, amount, at, unit="litres", vehicle=None, **values):
        return self.records.create(FUEL, {"vehicle": vehicle or self.car, "filled_at": at, "amount": amount,
                                          "unit": unit, **values})

    def check(self, day: str, vehicle=None):
        return self.records.create(MONTHS, {"vehicle": vehicle or self.car, "month_of": day})

    def october(self):
        """October: readings on the 2nd and 30th, 600 km apart; 40 L at the first reading (not counted), 20 L between
        and 25 L at the last reading (counted), so 45 L over 600 km; checked complete."""
        self.reading(10000, "2026-10-02T08:00:00")
        self.reading(10600, "2026-10-30T18:00:00")
        self.fill(40, "2026-10-02T08:00:00")
        self.fill(20, "2026-10-15T12:00:00")
        self.fill(25, "2026-10-30T18:00:00")
        self.check("2026-10-20")

    def build(self, count=6):
        return compare.build(self.conn, self.registry, self.info, self.car, count, TODAY, TODAY)

    def month(self, year, month, **args) -> compare.Month:
        return next(m for m in self.build(**args).months if m.start == date(year, month, 1))

    def client(self):
        client = super().client()
        client.application.config["NOW"] = lambda: NOW
        return client

    def section(self, page: str) -> str:
        begin = page.index("data-compare-explain")
        return page[begin:page.index("data-compare-advice", begin) + 200]


class MonthTests(FuelTestCase):
    def test_a_checked_month_with_two_readings_is_compared_from_the_fuel_between_them(self):
        self.october()
        month = self.month(2026, 10)
        self.assertEqual(month.status, compare.COMPLETE)
        self.assertEqual((month.total, month.between, month.distance), (Decimal(85), Decimal(45), Decimal(600)))
        self.assertEqual(month.rate, Decimal("7.5"))  # 45 L per 600 km = 7.5 L per 100 km
        text = words(self.page(f"/compare-months/{FUEL}/distance?subject={self.car}", self.client()))
        self.assertIn("October 2026: 7.5 L per 100 km. 45 L put in over 600 km, between the readings on 02/10/26 "
                      "and 30/10/26.", text)
        self.assertIn("Based on 1 complete month.", text)

    def test_gaps_are_gaps_never_zero(self):
        self.october()
        self.fill(30, "2026-08-10T08:00:00")  # August: fuel, nobody checked it
        self.check("2026-08-12")
        page = self.page(f"/compare-months/{FUEL}/distance?subject={self.car}", self.client())
        text = words(page)
        september = re.search(r"September 2026 (.*?) October 2026", text).group(1)
        self.assertIn("No entries", september)
        self.assertIn("No odometer reading recorded", september)
        self.assertNotIn("0 L", september)
        self.assertNotIn("0 km", september)
        self.assertEqual(self.month(2026, 9).status, compare.NONE)
        self.assertIsNone(self.month(2026, 9).total)
        # August has a checked fuel log but no readings: not compared, and said so.
        self.assertEqual(self.month(2026, 8).status, compare.FEW_READINGS)
        self.assertIn(f"{NOT_YET}: it needs two odometer readings in the month", text)
        # The September column is a dashed box on both charts, never a bar of height zero.
        svg = page[page.index("<svg"):page.rindex("</svg>")]
        self.assertGreaterEqual(svg.count('class="chart-none"'), 2)

    def test_partial_waiting_changed_and_still_going_months_are_never_compared(self):
        self.october()
        self.reading(11000, "2026-11-03T08:00:00")
        self.reading(11400, "2026-11-25T08:00:00")
        self.fill(30, "2026-11-10T08:00:00")  # November: not checked
        self.assertEqual(self.month(2026, 11).status, compare.UNCHECKED)
        self.fill(10, "2026-12-05T08:00:00")
        self.assertEqual(self.month(2026, 12).status, compare.SO_FAR)
        helper, _ = helpers.issue(self.conn, self.data, "Car helper", "suggest", ["vehicles", "vehicle_running"])
        proposals.submit(self.conn, self.registry, helper, {"request_key": "f1", "why": "From the receipt", "entries": [
            {"table": FUEL, "values": {"vehicle": self.car, "filled_at": "2026-11-12T08:00:00", "amount": 12,
                                       "unit": "litres"}}]})
        self.check("2026-11-28")
        self.assertEqual(self.month(2026, 11).status, compare.WAITING, "a fill waiting on Review is never counted")
        # Change an October fill after its check: the month needs checking again (as decision 0162's weeks).
        october_fill = self.conn.execute(f"SELECT id FROM {FUEL} WHERE filled_at LIKE '2026-10-15%'").fetchone()[0]
        self.records.update(FUEL, october_fill, {"amount": 22})
        self.assertEqual(self.month(2026, 10).status, compare.CHANGED)
        text = words(self.page(f"/compare-months/{FUEL}/distance?subject={self.car}", self.client()))
        self.assertIn("Needs checking again", text)
        self.assertIn("No: waiting on Review", text)
        self.assertIn("No: this month is still going on", text)
        self.assertIn(NOT_YET, text)

    def test_a_lower_last_reading_or_no_fuel_between_is_not_enough(self):
        self.reading(10000, "2026-10-02T08:00:00")
        self.reading(9990, "2026-10-30T18:00:00")
        self.fill(20, "2026-10-15T12:00:00")
        self.check("2026-10-20")
        self.assertEqual(self.month(2026, 10).status, compare.NOT_UP)
        self.reading(10500, "2026-11-02T08:00:00")
        self.reading(10900, "2026-11-20T08:00:00")
        self.fill(30, "2026-11-01T08:00:00")  # before the first reading: nothing between them
        self.check("2026-11-05")
        self.assertEqual(self.month(2026, 11).status, compare.NOTHING_BETWEEN)
        text = words(self.page(f"/compare-months/{FUEL}/distance?subject={self.car}", self.client()))
        self.assertIn(f"{NOT_YET}: the last reading is not higher than the first", text)
        self.assertIn(f"{NOT_YET}: no fuel put in between the first and last reading", text)


class UnitTests(FuelTestCase):
    def test_miles_and_gallons_are_converted_exactly(self):
        self.reading(100, "2026-10-02T08:00:00", unit="mi")
        self.reading(200, "2026-10-30T08:00:00", unit="mi")
        self.fill(10, "2026-10-30T08:00:00", unit="uk_gallons")
        self.check("2026-10-05")
        month = self.month(2026, 10)  # the household's units are km and litres (Australia)
        self.assertEqual(month.distance, Decimal("160.9344"))
        self.assertEqual(month.between, Decimal("45.4609"))
        self.assertEqual(month.rate, Decimal("45.4609") * 100 / Decimal("160.9344"))
        settings.put(self.conn, "household.distance_unit", "mi")
        settings.put(self.conn, "household.fuel_unit", "us_gallons")
        settings.put(self.conn, "household.fuel_economy", "mpg_us")  # decision 0322: the economy is its own choice
        month = self.month(2026, 10)
        self.assertEqual(month.distance, Decimal(100))
        self.assertEqual(month.between, Decimal("45.4609") / Decimal("3.785411784"))
        self.assertEqual(month.rate, Decimal(100) / (Decimal("45.4609") / Decimal("3.785411784")))
        text = words(self.page(f"/compare-months/{FUEL}/distance?subject={self.car}", self.client()))
        self.assertIn(f"October 2026: {number(month.rate)} miles per US gallon.", text)
        self.assertIn("12 US gal put in over 100 mi", text)  # 45.4609 L is 12.0095... US gallons, shown rounded
        self.assertIn("1 mile = 1.609344 km", text)

    def test_mixed_units_in_one_month_are_converted_not_dropped(self):
        self.reading(10000, "2026-10-02T08:00:00", unit="km")
        self.reading(6300, "2026-10-30T08:00:00", unit="mi")  # 6,300 mi is 10,138.8672 km
        self.fill(5, "2026-10-10T08:00:00", unit="us_gallons")
        self.fill(2, "2026-10-30T08:00:00", unit="litres")
        self.check("2026-10-05")
        month = self.month(2026, 10)
        self.assertEqual(month.distance, Decimal("138.8672"))
        self.assertEqual(month.between, Decimal("18.92705892") + 2)

    def test_settings_offers_the_fuel_unit_and_the_country_sets_it_until_then(self):
        self.assertEqual(settings.household_choice(self.conn, "fuel_unit"), "litres")
        settings.put(self.conn, "household.country", "United States")
        self.assertEqual(settings.household_choice(self.conn, "fuel_unit"), "us_gallons")
        page = self.page("/settings/home", self.client())
        self.assertIn("Fuel is usually put in", page)
        self.assertIn("UK gallons", page)


class WordsTests(FuelTestCase):
    def test_no_causation_or_advice_words_in_either_state(self):
        client = self.client()
        before = self.section(self.page(f"/compare-months/{FUEL}/distance?subject={self.car}", client))
        self.october()
        after = self.section(self.page(f"/compare-months/{FUEL}/distance?subject={self.car}", client))
        card = self.section(self.page(f"/t/vehicles__vehicles/{self.car}", client))
        for text in (before, after, card):
            plain = words(text)
            self.assertIsNone(modules.CAUSE_WORDS.search(plain), plain)
            self.assertIsNone(ADVICE.search(plain.replace("not driving or servicing advice", "")), plain)
            self.assertIn("This is a record of what was written down, not driving or servicing advice.", plain)
        self.assertIn("These records happened in the same month. They cannot tell why Family car used more or less "
                      "fuel.", words(after))

    def test_not_enough_to_compare_yet_says_the_counts_and_draws_nothing(self):
        self.reading(10000, "2026-10-02T08:00:00")
        self.fill(20, "2026-10-15T12:00:00")
        page = self.page(f"/compare-months/{FUEL}/distance?subject={self.car}", self.client())
        text = words(self.section(page))
        self.assertIn(f"{NOT_YET}. Of the last 6 months, 0 have a fuel log checked as complete and 0 have two "
                      f"odometer readings. A month is compared only when it has both. Nothing is being counted as "
                      f"zero.", text)
        self.assertNotIn("<svg", self.section(page))
        self.assertIn("fuel put in per month", text)  # each on its own instead
        card = self.section(self.page(f"/t/vehicles__vehicles/{self.car}", self.client()))
        self.assertIn(NOT_YET, words(card))
        self.assertIn('data-card="compare:vehicle_running__fuel:distance"', self.page(f"/t/vehicles__vehicles/{self.car}"))

    def test_the_checker_refuses_cause_words(self):
        folder = self.tmp / "copy" / "vehicle_running"
        shutil.copytree(ROOT / "modules" / "vehicle_running", folder)
        tables = folder / "tables.toml"
        text = tables.read_text(encoding="utf-8")
        tables.write_text(text.replace("They cannot tell why {name} used more or less fuel.",
                                       "{name} used more fuel because of the weather."), encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        self.assertIn("must not say what caused what", str(caught.exception))


class PrivacyTests(FuelTestCase):
    def declare(self, old: str, new: str) -> str:
        folder = self.tmp / "copy" / "vehicle_running"
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(ROOT / "modules" / "vehicle_running", folder)
        tables = folder / "tables.toml"
        text = tables.read_text(encoding="utf-8")
        self.assertIn(old, text)
        tables.write_text(text.replace(old, new), encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        return str(caught.exception)

    def test_private_lists_and_amounts_are_never_compared(self):
        self.assertIn("a private table can't be compared", self.declare(
            'title = "Fuel put in"\ndescription', 'title = "Fuel put in"\nprivate = true\ndescription'))
        self.assertIn("'bars' must name this table's bars that add up an amount for one subject by month", self.declare(
            'columns.amount = { type = "decimal", required = true, min = 0.01 }',
            'columns.amount = { type = "decimal", required = true, min = 0.01, sensitive = true }'))
        self.assertIn("only a person can say a month is complete", self.declare(
            'title = "Fuel months checked complete"', 'title = "Fuel months checked complete"\nprivate = true'))
        self.assertIn("units of a known exact size", self.declare('{ key = "uk_gallons", label = "UK gal" }',
                                                                  '{ key = "cans", label = "cans" }'))
        found, failed = modules.discover(ROOT / "modules")
        self.assertEqual(failed, {})
        running = next(m for m in found if m.name == "vehicle_running")
        by_name = {m.name: m for m in found}
        self.assertEqual(modules._cross_module_compare_problems(running, by_name), [])
        running.tables["readings"].columns["distance"].sensitive = True
        self.assertIn("private number", modules._cross_module_compare_problems(running, by_name)[0])

    def test_notes_never_show(self):
        self.october()
        self.fill(5, "2026-10-20T08:00:00", notes="SENTINEL fuel note")
        client = self.client()
        for path in (f"/compare-months/{FUEL}/distance?subject={self.car}", f"/t/vehicles__vehicles/{self.car}"):
            self.assertNotIn("SENTINEL", self.section(self.page(path, client)))


class HelperTests(FuelTestCase):
    def test_helpers_cannot_check_a_month_or_open_the_page(self):
        self.october()
        helper, key = helpers.issue(self.conn, self.data, "Car helper", "suggest", ["vehicles", "vehicle_running"])
        with self.assertRaises(proposals.ProposalError):
            proposals.submit(self.conn, self.registry, helper, {"request_key": "m1", "why": "Looks complete",
                                                                "entries": [{"table": MONTHS, "values": {
                                                                    "vehicle": self.car, "month_of": "2026-11-02"}}]})
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        web = app.test_client()
        auth = {"Authorization": f"Bearer {key}"}
        page = web.get(f"/compare-months/{FUEL}/distance?subject={self.car}", headers=auth, base_url=BASE)
        self.assertNotIn("data-compare-explain", page.get_data(as_text=True))
        pressed = web.post(f"/compare-months/{FUEL}/distance/check", data={"subject": self.car, "month": "2026-11-01"},
                           headers=auth, base_url=BASE)
        self.assertIn(pressed.status_code, (302, 303, 400, 403))
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {MONTHS} WHERE month_of LIKE '2026-11%'").fetchone()[0], 0)

    def test_a_person_checks_and_takes_back_a_month_with_history(self):
        self.reading(10000, "2026-10-02T08:00:00")
        self.reading(10600, "2026-10-30T18:00:00")
        self.fill(45, "2026-10-30T18:00:00")
        client = self.client()
        path = f"/compare-months/{FUEL}/distance"
        done = self.post(client, f"{path}/check", subject=self.car, month="2026-10-01")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.month(2026, 10).status, compare.COMPLETE)
        self.assertIn("Checked as complete: October 2026.", words(self.page(done.headers["Location"], client)))
        self.post(client, f"{path}/uncheck", subject=self.car, month="2026-10-01")
        self.assertEqual(self.month(2026, 10).status, compare.UNCHECKED)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {MONTHS} WHERE deleted_at IS NOT NULL").fetchone()[0], 1)
        self.post(client, f"{path}/check", subject=self.car, month="2026-09-01")  # nothing recorded: not checked
        self.assertEqual(self.count(MONTHS), 0)


class ExampleTests(FuelTestCase):
    def test_the_smith_family_car_has_months_to_compare(self):
        data = self.tmp / "smith"
        load_example.load("smith", data, today=TODAY)
        from dashboard.core import db, records, startup
        report = startup.prepare(data, ROOT / "modules")
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        registry = records.build_registry(report.loaded)
        car = conn.execute("SELECT id FROM vehicles__vehicles WHERE name = 'Family car'").fetchone()[0]
        found = compare.build(conn, registry, registry[FUEL], car, 6, TODAY, TODAY)
        self.assertGreaterEqual(len(found.compared), 2)
        for month in found.compared:
            self.assertTrue(Decimal(6) < month.rate < Decimal(9), month)
        self.assertTrue(conn.execute(f"SELECT COUNT(*) FROM {READINGS}").fetchone()[0] >= 14)
