"""Tests for seasonal checklists (decision 0188): the right checklist by country and month, seasons swapped south of the equator, national sources only, switched off hides it, Done for this season and Undo."""
import re
import shutil
import tomllib
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, modules, records, seasonal, settings, startup
from dashboard.web.app import create_app

PORT = 5188
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 10, 14)  # southern spring, northern autumn
SHIPPED = [ROOT / "modules" / "routines" / "seasonal.toml", ROOT / "src" / "dashboard" / "core" / "seasonal.py",
           ROOT / "src" / "dashboard" / "web" / "seasonal_pages.py",
           ROOT / "src" / "dashboard" / "web" / "templates" / "seasonal.html",
           ROOT / "src" / "dashboard" / "web" / "templates" / "_seasonal_notice.html"]
# State, province, territory, city and regional agency words that must never appear in shipped seasonal content.
REGIONAL = ("NSW", "New South Wales", "Queensland", "QLD", "Victoria", "Tasmania", "Northern Territory",
            "Western Australia", "South Australia", "Australian Capital Territory", "RFS", "Rural Fire Service",
            "Country Fire Authority", "CFA", "Get Ready", "getready", "rfs.nsw", "qld.gov", "vic.gov", "nsw.gov",
            "Florida", "California", "Texas", "Louisiana", "Hawaii", "Cal Fire", "county", "parish",
            "Scotland", "Wales", "Northern Ireland", "England", "London", "council", "Sydney", "Brisbane",
            "Melbourne", "Perth", "Darwin", "Cairns", "Townsville")
FEAR = ("danger", "deadly", "death", "die ", "fatal", "threat", "panic", "disaster", "catastroph", "urgent",
        "terrif", "devastat", "life-threat", "safe", "ready", "prepared", "risk")


class SeasonalTestCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        for name in ("people", "stock", "routines"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        settings.put(self.conn, "setup.done", True)
        self.country("Australia")

    def country(self, name):
        settings.put(self.conn, "household.country", name)

    def keys(self, day, country):
        return [c.key for c in seasonal.for_country(self.registry, country)
                if seasonal.season_start(c, day) is not None]

    def client(self, today=TODAY):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: today
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def text(self, client, path="/to-do/month"):
        response = client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        page = response.get_data(as_text=True)
        return page[page.index("<main"):page.index("</main>")] if "<main" in page else page

    def post(self, client, path, **form):
        response = client.post(path, base_url=BASE, data={"_csrf": client.csrf, "back": "/to-do/month", **form})
        self.assertEqual(response.status_code, 303)
        return response.headers["Location"]


class ContentTests(SeasonalTestCase):
    def test_shipped_file_loads_with_no_problems_and_every_country_is_known(self):
        problems = []
        found = seasonal.load(ROOT / "modules" / "routines", problems)
        self.assertEqual(problems, [])
        self.assertEqual({c.country for c in found}, {"Australia", "United States", "United Kingdom"})
        for checklist in found:
            self.assertIn(checklist.country, seasonal.HEMISPHERE)

    def test_right_checklist_per_country_and_month(self):
        october, april, july, january = date(2026, 10, 14), date(2027, 4, 14), date(2027, 7, 14), date(2027, 1, 14)
        self.assertEqual(self.keys(october, "Australia"), ["au_before_summer", "au_cyclone"])
        self.assertEqual(self.keys(october, "United States"), ["us_winter"])
        self.assertEqual(self.keys(october, "United Kingdom"), ["uk_winter"])
        self.assertEqual(self.keys(april, "United States"), ["us_hurricane"])
        self.assertEqual(self.keys(april, "Australia"), [])
        self.assertEqual(self.keys(july, "United States"), ["us_heat"])
        self.assertEqual(self.keys(january, "United Kingdom"), [])
        # Never a neighbour's list, and nothing at all for a country without any or with none chosen.
        self.assertEqual(self.keys(october, "New Zealand"), [])
        self.assertEqual(self.keys(october, None), [])
        self.assertNotIn("us_winter", self.keys(october, "United Kingdom"))

    def test_hemisphere_swaps_the_seasons(self):
        self.assertEqual(seasonal.months("spring", "south"), (9, 10, 11))
        self.assertEqual(seasonal.months("spring", "north"), (3, 4, 5))
        self.assertEqual(seasonal.months("summer", "south"), seasonal.months("winter", "north"))
        for season in seasonal.SEASONS:
            self.assertEqual(set(seasonal.months(season, "north")) & set(seasonal.months(season, "south")), set())
        au = next(c for c in seasonal.for_country(self.registry, "Australia") if c.key == "au_before_summer")
        flipped = seasonal.Checklist("flip", "United States", au.season, au.title, au.about, au.items)
        self.assertEqual(seasonal.season_start(au, date(2026, 10, 1)), "2026-09")
        self.assertIsNone(seasonal.season_start(flipped, date(2026, 10, 1)))
        self.assertEqual(seasonal.season_start(flipped, date(2027, 4, 1)), "2027-03")

    def test_a_season_over_new_year_keeps_one_name(self):
        summer = seasonal.Checklist("s", "Australia", "summer", "t", "a", [])
        self.assertEqual(seasonal.season_start(summer, date(2026, 12, 20)), "2026-12")
        self.assertEqual(seasonal.season_start(summer, date(2027, 2, 20)), "2026-12")
        self.assertIsNone(seasonal.season_start(summer, date(2027, 3, 1)))

    def test_no_regional_names_in_shipped_content(self):
        for path in SHIPPED:
            text = path.read_text(encoding="utf-8")
            for word in REGIONAL:
                pattern = rf"\b{re.escape(word)}\b" if word.isalpha() or " " in word else re.escape(word)
                self.assertIsNone(re.search(pattern, text, re.IGNORECASE if not word.isupper() else 0),
                                  f"{path.name} names '{word}'")

    def test_sources_are_national_https_links_and_words_are_plain(self):
        raw = tomllib.loads((ROOT / "modules" / "routines" / "seasonal.toml").read_text(encoding="utf-8"))
        hosts = {re.match(r"https://([^/]+)/", s["url"]).group(1) for s in raw["sources"].values()}
        self.assertEqual(hosts, {"www.bom.gov.au", "www.noaa.gov", "www.cdc.gov", "www.weather.gov",
                                 "weather.metoffice.gov.uk"})
        for checklist in seasonal.load(ROOT / "modules" / "routines", []):
            for words in [checklist.title, checklist.about] + [i.words for i in checklist.items]:
                for fear in FEAR:
                    self.assertNotIn(fear, words.lower(), f"{checklist.key}: '{fear}' in {words!r}")

    def test_a_broken_file_is_a_module_problem(self):
        folder = self.tmp / "modules" / "routines"
        (folder / "seasonal.toml").write_text('schema = 1\n[[checklists]]\nkey = "x"\ncountry = "Atlantis"\n'
                                             'season = "spring"\ntitle = "T"\nabout = "A"\n', encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        self.assertIn("Atlantis", " ".join(caught.exception.problems))


class PageTests(SeasonalTestCase):
    def test_off_until_switched_on_and_switching_off_hides_it(self):
        client = self.client()
        page = self.text(client)
        self.assertNotIn("Before summer", page)  # offered, not forced
        self.assertIn("Seasonal checklists you can switch on or off", page)
        listing = self.text(client, "/to-do/seasonal")
        self.assertIn("Before summer", listing)
        self.assertIn("Before cyclone season", listing)
        self.assertNotIn("Before hurricane season", listing)  # another country's list
        where = self.post(client, "/to-do/seasonal/switch", key="au_before_summer", on="1")
        self.assertTrue(where.startswith("/to-do/month?"))
        page = self.text(client)
        self.assertIn("Before summer", page)
        self.assertIn("For this season, September to November.", page)
        self.assertNotIn("Before cyclone season", page)
        self.post(client, "/to-do/seasonal/switch", key="au_before_summer", on="0")
        self.assertNotIn("Before summer", self.text(client))

    def test_shown_only_in_its_season(self):
        seasonal.switch(self.conn, "au_before_summer", True)
        self.assertIn("Before summer", self.text(self.client(date(2026, 11, 30))))
        self.assertNotIn("Before summer", self.text(self.client(date(2026, 12, 1))))

    def test_another_countrys_list_cannot_be_switched_on(self):
        client = self.client()
        response = client.post("/to-do/seasonal/switch", base_url=BASE,
                               data={"_csrf": client.csrf, "key": "us_winter", "on": "1"})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(seasonal.switched_on(self.conn), set())

    def test_done_for_this_season_and_undo(self):
        seasonal.switch(self.conn, "au_before_summer", True)
        client = self.client()
        before = self.text(client)
        self.assertIn("6 of 6 still to look at.", before)
        where = self.post(client, "/to-do/seasonal/done", item="au_before_summer.bag", season="2026-09")
        page = self.text(client, where)
        self.assertIn("Done for this season.", page)
        self.assertIn("Done for this season on 14/10/26", page)
        self.assertIn("5 of 6 still to look at.", page)
        # A second press saves nothing more.
        self.post(client, "/to-do/seasonal/done", item="au_before_summer.bag", season="2026-09")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__seasonal_ticks").fetchone()[0], 1)
        row = self.conn.execute("SELECT id FROM core__seasonal_ticks").fetchone()[0]
        page = self.text(client, self.post(client, "/to-do/seasonal/undo", row=str(row)))
        self.assertIn("Put back: not done for this season.", page)
        self.assertIn("6 of 6 still to look at.", page)
        # Undo keeps the tick as history, and a second Undo changes nothing.
        self.assertIsNotNone(self.conn.execute("SELECT undone_at FROM core__seasonal_ticks").fetchone()[0])
        self.assertIn("Nothing was saved.", self.text(client, self.post(client, "/to-do/seasonal/undo", row=str(row))))

    def test_a_tick_belongs_to_one_season(self):
        seasonal.switch(self.conn, "au_before_summer", True)
        self.post(self.client(), "/to-do/seasonal/done", item="au_before_summer.bag", season="2026-09")
        next_year = self.text(self.client(date(2027, 9, 10)))
        self.assertIn("6 of 6 still to look at.", next_year)
        # A page left open past the season's end saves nothing.
        client = self.client(date(2026, 12, 1))
        page = self.text(client, self.post(client, "/to-do/seasonal/done", item="au_before_summer.warnings",
                                           season="2026-09"))
        self.assertIn("That season has ended. Nothing was saved.", page)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__seasonal_ticks").fetchone()[0], 1)

    def test_switched_off_keeps_ticks_and_refuses_new_ones(self):
        seasonal.switch(self.conn, "au_before_summer", True)
        client = self.client()
        self.post(client, "/to-do/seasonal/done", item="au_before_summer.bag", season="2026-09")
        seasonal.switch(self.conn, "au_before_summer", False)
        page = self.text(client, self.post(client, "/to-do/seasonal/done", item="au_before_summer.supplies",
                                           season="2026-09"))
        self.assertIn("This checklist is switched off. Nothing was saved.", page)
        seasonal.switch(self.conn, "au_before_summer", True)
        self.assertIn("Done for this season on 14/10/26", self.text(client))

    def test_sources_show_with_their_link_and_check_date(self):
        self.country("United Kingdom")
        seasonal.switch(self.conn, "uk_winter", True)
        page = self.text(self.client())
        self.assertIn("Met Office: things to do before winter", page)
        self.assertIn("(checked 17/11/26)", page)
        self.assertIn('href="https://weather.metoffice.gov.uk/', page)

    def test_month_first_country_and_no_country(self):
        self.country("United States")
        seasonal.switch(self.conn, "us_winter", True)
        client = self.client()
        self.post(client, "/to-do/seasonal/done", item="us_winter.car", season="2026-09")
        self.assertIn("Done for this season on 10/14/26", self.text(client))
        settings.put(self.conn, "household.country", "")
        self.assertIn("Choose your household's country", self.text(client, "/to-do/seasonal"))
        self.assertNotIn("Before winter", self.text(client))

    def test_back_goes_only_to_things_to_do(self):
        client = self.client()
        response = client.post("/to-do/seasonal/switch", base_url=BASE,
                               data={"_csrf": client.csrf, "key": "au_cyclone", "on": "1", "back": "https://x.test/"})
        self.assertTrue(response.headers["Location"].startswith("/to-do/seasonal?"))

    def test_routines_off_takes_the_lists_away(self):
        settings.set_module_enabled(self.conn, "routines", False)
        registry = {k: v for k, v in self.registry.items() if v.module.name != "routines"}
        self.assertEqual(seasonal.for_country(registry, "Australia"), [])

    def test_helpers_have_no_address_for_it(self):
        client = self.client()
        for path in ("/api/v1/seasonal", "/api/v1/to-do/seasonal"):
            self.assertEqual(client.get(path, base_url=BASE).status_code // 100, 4)
        response = client.post("/to-do/seasonal/switch", base_url=BASE, data={"key": "au_cyclone", "on": "1"})
        self.assertEqual(response.status_code // 100, 4)  # no page token, no change
        self.assertEqual(seasonal.switched_on(self.conn), set())
