"""Tests for decision 0322: fuel economy in the household's chosen unit (L per 100 km, km per L, miles per US or UK gallon), drawn month by month as dots, independent of the odometer and fuel units, with nothing new stored."""
import re
from datetime import date, datetime, timezone
from decimal import Decimal

from support import freeze_today
from dashboard.core import compare_months as compare, daily, helpers, settings
from dashboard.web.compare_month_pages import number
from test_module_vehicle_running import BASE, READINGS, RunningTestCase

FUEL, MONTHS = "vehicle_running__fuel", "vehicle_running__complete_months"
TODAY = date(2026, 12, 12)
NOW = datetime(2026, 12, 12, 1, 0, tzinfo=timezone.utc)
CHOICES = ("l_per_100km", "km_per_l", "mpg_us", "mpg_uk")
WORDS = {"l_per_100km": "L per 100 km", "km_per_l": "km per L", "mpg_us": "miles per US gallon",
         "mpg_uk": "miles per UK gallon"}
VERDICT = re.compile(r"\b(better|worse|missed|good|bad|improve\w*|efficient)\b", re.I)


def plain(html: str) -> str:
    html = re.sub(r"<svg.*?</svg>", " ", html, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).replace("&#39;", "'")


class EconomyTestCase(RunningTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        settings.put(self.conn, daily.ZONE_KEY, "Australia/Sydney")
        settings.put(self.conn, "household.country", "Australia")
        self.info = self.registry[FUEL]
        self.path = f"/compare-months/{FUEL}/distance?subject={self.car}"

    def client(self):
        client = super().client()
        client.application.config["NOW"] = lambda: NOW
        return client

    def month_of(self, year: int, month: int, start: int, end: int, litres: int, day: str = "15"):
        """A checked month: two readings `end - start` km apart, `litres` put in at the last reading."""
        stamp = f"{year}-{month:02d}"
        self.reading(start, f"{stamp}-02T08:00:00")
        self.reading(end, f"{stamp}-28T18:00:00")
        self.records.create(FUEL, {"vehicle": self.car, "filled_at": f"{stamp}-28T18:00:00", "amount": litres,
                                   "unit": "litres"})
        self.records.create(MONTHS, {"vehicle": self.car, "month_of": f"{stamp}-{day}"})

    def october(self):
        self.month_of(2026, 10, 10000, 10500, 40)  # 40 L over 500 km

    def two_months(self):
        self.october()
        self.month_of(2026, 11, 10500, 11100, 48)  # 48 L over 600 km
        self.reading(11500, "2026-09-05T08:00:00")  # September: one reading and no fuel, nothing to compare

    def build(self):
        return compare.build(self.conn, self.registry, self.info, self.car, 6, TODAY, TODAY)

    def october_month(self) -> compare.Month:
        return next(m for m in self.build().months if m.start == date(2026, 10, 1))

    def economy_svg(self, page: str) -> str:
        found = re.search(r'<svg[^>]*aria-labelledby="[^"]*-economy-title".*?</svg>', page, flags=re.S)
        return found.group(0) if found else ""


class DefaultTests(EconomyTestCase):
    def test_the_default_follows_the_country_until_chosen(self):
        for country, wanted in (("Australia", "l_per_100km"), ("United Kingdom", "l_per_100km"),
                                ("United States", "mpg_us"), ("", "l_per_100km")):
            settings.put(self.conn, "household.country", country)
            self.assertEqual(settings.household_choice(self.conn, "fuel_economy"), wanted, country)
        self.assertEqual(list(settings.HOUSEHOLD_CHOICES["fuel_economy"]), list(CHOICES))
        settings.put(self.conn, "household.country", "United States")
        settings.put(self.conn, "household.fuel_economy", "km_per_l")
        self.assertEqual(settings.household_choice(self.conn, "fuel_economy"), "km_per_l")

    def test_a_mile_and_us_gallon_household_that_chose_nothing_in_australia_sees_litres_per_100_km(self):
        settings.put(self.conn, "household.distance_unit", "mi")
        settings.put(self.conn, "household.fuel_unit", "us_gallons")
        self.october()
        self.assertEqual(self.build().economy, "l_per_100km")


class RateTests(EconomyTestCase):
    def saved(self, client, choice: str):
        reply = client.post("/settings", data={"_csrf": client.csrf, "modules": list(self.MODULES), "people": "2",
                                               "week_starts": "monday", "fuel_economy": choice}, base_url=BASE)
        self.assertEqual(reply.status_code, 302, reply.get_data(as_text=True)[:300])

    def test_saving_each_choice_gives_the_right_rate_for_one_month(self):
        self.october()  # 40 L over 500 km
        client = self.client()
        wanted = {"l_per_100km": Decimal(8), "km_per_l": Decimal("12.5"),
                  "mpg_us": Decimal(500) / Decimal("1.609344") / (Decimal(40) / Decimal("3.785411784")),
                  "mpg_uk": Decimal(500) / Decimal("1.609344") / (Decimal(40) / Decimal("4.54609"))}
        shown = {"l_per_100km": "8 L per 100 km", "km_per_l": "12.5 km per L", "mpg_us": "29.4 miles per US gallon",
                 "mpg_uk": "35.3 miles per UK gallon"}
        for choice in CHOICES:
            self.saved(client, choice)
            self.assertEqual(settings.household_choice(self.conn, "fuel_economy"), choice)
            self.assertEqual(self.october_month().rate, wanted[choice], choice)
            text = plain(self.page(self.path, client))
            self.assertIn(f"October 2026: {shown[choice]}.", text)
        self.assertAlmostEqual(float(wanted["mpg_us"]), 29.4, places=1)
        self.assertAlmostEqual(float(wanted["mpg_uk"]), 35.3, places=1)

    def test_the_unit_is_independent_of_the_odometer_and_fuel_units(self):
        settings.put(self.conn, "household.distance_unit", "mi")
        settings.put(self.conn, "household.fuel_unit", "us_gallons")
        settings.put(self.conn, "household.fuel_economy", "l_per_100km")
        self.october()
        client = self.client()
        text = plain(self.page(self.path, client))
        self.assertEqual(self.october_month().rate, Decimal(8))
        self.assertIn("October 2026: 8 L per 100 km.", text)
        self.assertIn("US gal put in over", text)  # amounts and distance still in the household's own units
        self.assertIn("mi", text)
        self.assertNotIn("miles per", text)
        settings.put(self.conn, "household.distance_unit", "km")
        settings.put(self.conn, "household.fuel_unit", "litres")
        settings.put(self.conn, "household.fuel_economy", "mpg_uk")
        self.assertIn("miles per UK gallon", plain(self.page(self.path, client)))

    def test_nothing_is_rounded_before_it_is_shown(self):
        self.reading(1000, "2026-10-02T08:00:00")
        self.reading(1300, "2026-10-28T08:00:00")
        self.records.create(FUEL, {"vehicle": self.car, "filled_at": "2026-10-28T08:00:00", "amount": 7,
                                   "unit": "litres"})
        self.records.create(MONTHS, {"vehicle": self.car, "month_of": "2026-10-15"})
        month = self.october_month()
        self.assertEqual(month.rate, Decimal(700) / Decimal(300))
        self.assertIn(f"{number(month.rate)} L per 100 km", plain(self.page(self.path)))


class SettingsTests(EconomyTestCase):
    def test_a_bad_value_is_refused_and_nothing_is_saved(self):
        client = self.client()
        reply = client.post("/settings", data={"_csrf": client.csrf, "modules": list(self.MODULES), "people": "2",
                                               "week_starts": "monday", "fuel_economy": "furlongs"}, base_url=BASE)
        self.assertEqual(reply.status_code, 422)
        self.assertIn("Choose one of the listed ways", reply.get_data(as_text=True))
        self.assertIsNone(settings.get(self.conn, "household.fuel_economy"))

    def test_the_field_shows_only_when_a_fuel_list_is_loaded(self):
        page = self.page("/settings/home", self.client())
        self.assertIn("Fuel is usually put in", page)
        self.assertIn('name="fuel_economy"', page)
        self.assertIn("Fuel economy is shown in", page)
        for choice in CHOICES:
            self.assertIn(f'<option value="{choice}"', page)
        self.assertIn("Miles per UK gallon", page)
        for gone in ("vehicle_running",):
            import shutil
            shutil.rmtree(self.tmp / "modules" / gone)
        from dashboard.core import startup
        report = startup.prepare(self.data, self.tmp / "modules")
        from dashboard.web.app import create_app
        app = create_app("t", lambda: None, report, data_dir=self.data, session_key="k")
        app.config["PORT"] = 5141
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        without = client.get("/settings/home", base_url=BASE).get_data(as_text=True)
        self.assertNotIn("Fuel is usually put in", without)
        self.assertNotIn('name="fuel_economy"', without)


class ChartTests(EconomyTestCase):
    def test_nothing_is_drawn_until_a_month_is_compared(self):
        self.reading(10000, "2026-10-02T08:00:00")
        page = self.page(self.path, self.client())
        self.assertEqual(self.economy_svg(page), "")
        self.assertNotIn("Fuel economy", plain(page).replace("Fuel economy is shown in", ""))

    def test_dots_for_compared_months_only_no_line_no_verdict(self):
        self.two_months()
        client = self.client()
        page = self.page(self.path, client)
        svg = self.economy_svg(page)
        self.assertTrue(svg, "a third chart called Fuel economy")
        self.assertIn("Fuel economy", svg)
        self.assertEqual(page.count('class="chart-svg"'), 3)
        self.assertEqual(svg.count('class="chart-dot"'), 2, "October and November only, not September")
        self.assertNotIn("chart-line", svg)
        self.assertNotIn("chart-bar", svg)
        self.assertNotIn("<polyline", svg)
        self.assertIsNone(VERDICT.search(plain(svg + re.sub(r"<[^>]+>", " ", svg))), svg)
        self.assertIsNone(VERDICT.search(plain(page[page.index("data-compare-explain"):page.index("data-compare-advice")])))
        desc = re.search(r'<desc id="[^"]*-economy-desc">(.*?)</desc>', svg).group(1)
        self.assertIn("Fuel economy", desc)
        self.assertIn("not compared", desc)
        self.assertIn("starting at 0", desc)

    def test_the_dots_say_the_same_numbers_as_the_table(self):
        self.two_months()
        client = self.client()
        page = self.page(self.path, client)
        svg = self.economy_svg(page)
        labels = re.findall(r'aria-label="([^"]*)"', svg)
        self.assertEqual(len(labels), 2)
        months = {m.start.month: m for m in self.build().months}
        for label, month in zip(labels, (months[10], months[11])):
            self.assertIn(f"{number(month.rate)} L per 100 km", label)
        table = plain(page[page.index("<table"):page.index("</table>")])
        self.assertIn("8 L per 100 km", table)
        self.assertIn("8 L per 100 km", labels[1])  # 48 L over 600 km is also 8
        for month in (months[10], months[11]):
            self.assertIn(f"{number(month.rate)} L per 100 km", table)
        for href in re.findall(r'<a href="(#[^"]*)"', svg):
            self.assertIn(f'id="{href[1:]}"', page)

    def test_months_not_compared_or_with_nothing_recorded_get_no_dot_never_zero(self):
        self.october()
        self.reading(10600, "2026-11-03T08:00:00")  # November: readings but not checked
        self.reading(10900, "2026-11-20T08:00:00")
        self.records.create(FUEL, {"vehicle": self.car, "filled_at": "2026-11-20T08:00:00", "amount": 20,
                                   "unit": "litres"})
        svg = self.economy_svg(self.page(self.path, self.client()))
        self.assertEqual(svg.count('class="chart-dot"'), 1)
        self.assertNotIn(" 0 L per 100 km", svg)
        self.assertNotIn("cy=\"nan\"", svg)

    def test_the_chart_follows_the_chosen_unit(self):
        self.october()
        settings.put(self.conn, "household.fuel_economy", "mpg_us")
        svg = self.economy_svg(self.page(self.path, self.client()))
        self.assertIn("29.4 miles per US gallon", svg)
        self.assertIn("miles per US gallon", svg)


class StoredTests(EconomyTestCase):
    def snapshot(self):
        return {t: [tuple(r) for r in self.conn.execute(f"SELECT * FROM {t} ORDER BY id")]
                for t in (READINGS, FUEL, MONTHS, "vehicles__vehicles")}

    def test_saved_records_are_unchanged_and_nothing_new_is_stored_per_month(self):
        self.two_months()
        client = self.client()
        before, tables = self.snapshot(), {r[0] for r in self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'")}
        settings_before = {r[0] for r in self.conn.execute("SELECT key FROM core__settings")}
        for choice in CHOICES:
            settings.put(self.conn, "household.fuel_economy", choice)
            self.page(self.path, client)
            self.page(f"/t/vehicles__vehicles/{self.car}", client)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual({r[0] for r in self.conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")},
                         tables)
        self.assertEqual({r[0] for r in self.conn.execute("SELECT key FROM core__settings")},
                         settings_before | {"household.fuel_economy"})

    def test_the_helper_api_and_the_readings_chart_do_not_change_with_the_unit(self):
        self.two_months()
        client = self.client()
        _, key = helpers.issue(self.conn, self.data, "Car reader", "read", ["vehicle_running", "vehicles"])
        auth = {"Authorization": f"Bearer {key}"}

        def seen():
            api = [client.get(f"/api/v1/tables/{t}/records", base_url=BASE, headers=auth).get_data(as_text=True)
                   for t in (FUEL, READINGS)]
            return api, self.page(f"/charts/{READINGS}?subject={self.car}", client)

        before = seen()
        for choice in CHOICES:
            settings.put(self.conn, "household.fuel_economy", choice)
            self.assertEqual(seen(), before, choice)
        self.assertNotIn("fuel_economy", " ".join(before[0]))
