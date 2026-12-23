"""Tests for country packs (decision 0193): the right pack per country, none invented for others, a source and check date on every item, no state or regional names, the due-for-a-re-check line, and the emergency sheet using the pack."""
import re
import shutil
import tomllib
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import country_packs, db, records, settings, startup
from dashboard.web.app import create_app

PORT = 5193
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 11)
PACKS = ROOT / "src" / "dashboard" / "packs"
SHIPPED = sorted(PACKS.glob("*")) + [ROOT / "src" / "dashboard" / "core" / "country_packs.py",
                                     ROOT / "src" / "dashboard" / "web" / "country_pack_pages.py",
                                     ROOT / "src" / "dashboard" / "web" / "templates" / "country_pack.html"]
# State, province, territory, region and city names, and their emergency agencies, that must never appear in a
# shipped pack: packs are national, and naming a place could point at where a household lives (decision 0193).
SUBNATIONAL = (
    # Australia: states and territories, their short forms, emergency services and government sites
    "New South Wales", "NSW", "Queensland", "QLD", "Victoria", "VIC", "Tasmania", "TAS", "South Australia",
    "Western Australia", "Northern Territory", "Australian Capital Territory", "ACT", "Rural Fire Service", "RFS",
    "Country Fire Authority", "CFA", "Fire and Rescue NSW", "State Emergency Service", "SES", "Emergency Services Agency",
    "VicEmergency", "Hazards Near Me", "SecureNT", "Alert SA", "TasALERT", "Emergency WA", "Get Ready Queensland",
    "qld.gov", "nsw.gov", "vic.gov", "sa.gov.au", "wa.gov.au", "tas.gov", "nt.gov", "act.gov", "esa.act",
    "Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide", "Hobart", "Darwin", "Canberra", "Cairns", "Townsville",
    # United States: states, counties and their agencies
    "California", "Texas", "Florida", "New York", "Illinois", "Ohio", "Pennsylvania", "Georgia", "North Carolina",
    "Michigan", "Louisiana", "Hawaii", "Cal Fire", "Cal OES", "AlertFlorida", "county", "parish",
    # United Kingdom: nations within it, their bodies, regions and councils
    "England", "Scotland", "Wales", "Northern Ireland", "Local Resilience Forum", "Scottish Resilience",
    "Civil Contingencies Group", "SEPA", "Natural Resources Wales", "nidirect", "gov.scot", "gov.wales", "London",
    "council",
    # New Zealand: regions and CDEM areas
    "Northland", "Auckland", "Waikato", "Bay of Plenty", "Tairāwhiti", "Gisborne", "Hawke's Bay", "Taranaki",
    "Manawatū", "Whanganui", "Wellington", "Nelson", "Tasman", "Marlborough", "West Coast", "Canterbury", "Otago",
    "Southland", "Chatham Islands", "Christchurch")
ALARM = ("danger", "deadly", "urgent", "warning", "overdue", "expired", "out of date", "stale", "alert", "risk")


def _named(word: str, text: str) -> bool:
    """Whether `word` is in `text`: short capitals exactly as written, other words whole and in any case."""
    if word.isupper():
        return re.search(rf"\b{re.escape(word)}\b", text) is not None
    if "." in word:
        return word.lower() in text.lower()
    return re.search(rf"\b{re.escape(word)}\b", text, re.IGNORECASE) is not None


class ContentTests(TempDirTestCase):
    def test_every_pack_loads_and_there_is_one_per_country(self):
        packs, problems = country_packs.load_all()
        self.assertEqual(problems, ())
        self.assertEqual(sorted(packs), ["Australia", "New Zealand", "United Kingdom", "United States"])
        self.assertEqual(len(list(PACKS.glob("*.toml"))), 4)

    def test_the_right_pack_for_each_country_and_none_invented_for_others(self):
        numbers = {c: [n.number for n in country_packs.for_country(c).numbers]
                   for c in ("Australia", "New Zealand", "United Kingdom", "United States")}
        self.assertEqual(numbers, {"Australia": [], "New Zealand": ["111"], "United Kingdom": ["999", "112"],
                                   "United States": ["911"]})
        water = {c: (p.water.amount, p.water.unit) if p.water else None
                 for c, p in country_packs.load_all()[0].items()}
        self.assertEqual(water, {"Australia": None, "New Zealand": (3, "litres"), "United Kingdom": (3, "litres"),
                                 "United States": (1, "US gallon")})
        self.assertAlmostEqual(country_packs.for_country("United States").water.litres, 3.785, places=3)
        for country in ("Canada", "Ireland", "South Africa", "Atlantis", "", None, "australia"):
            self.assertIsNone(country_packs.for_country(country), country)

    def test_every_item_has_an_https_source_and_a_check_date(self):
        for path in sorted(PACKS.glob("*.toml")):
            raw = tomllib.loads(path.read_text(encoding="utf-8"))
            items = raw.get("number", []) + raw.get("body", []) + ([raw["water"]] if "water" in raw else [])
            self.assertTrue(items, path.name)
            for item in items + [{"source": raw["local_source"]}]:
                source = item["source"]
                self.assertTrue(source["url"].startswith("https://"), path.name)
                self.assertLessEqual(date.fromisoformat(source["checked"]), TODAY, path.name)
            self.assertGreater(raw["review_by"], max(i["source"]["checked"] for i in items), path.name)

    def test_every_pack_ends_with_the_local_authority_question(self):
        for pack in country_packs.load_all()[0].values():
            self.assertTrue(pack.local_question.endswith("?"), pack.country)
            self.assertIn("local emergency authority", pack.local_question)
            self.assertIn("address", pack.local_question)

    def test_no_state_territory_region_or_city_names_in_shipped_packs(self):
        for path in SHIPPED:
            text = path.read_text(encoding="utf-8")
            for word in SUBNATIONAL:
                if word in ("council", "county", "parish") and path.suffix != ".toml":
                    continue  # the plain word is fine in code and pages (decision 0363); a data file never names one
                self.assertFalse(_named(word, text), f"{path.name} names '{word}'")

    def test_no_hazard_is_listed(self):
        """A pack never implies that a hazard applies to the household's address: it lists none."""
        for path in sorted(PACKS.glob("*.toml")):
            self.assertNotIn("hazard", tomllib.loads(path.read_text(encoding="utf-8")), path.name)

    def test_a_broken_pack_is_left_out_whole(self):
        folder = self.tmp / "packs"
        folder.mkdir()
        good = (PACKS / "united_states.toml").read_text(encoding="utf-8")
        (folder / "a.toml").write_text(good.replace('checked = "2026-11-16" }\n\n[[body]]',
                                                    'checked = "" }\n\n[[body]]', 1), encoding="utf-8")
        (folder / "b.toml").write_text(good.replace("United States", "Canada").replace(
            "conditions?", "conditions."), encoding="utf-8")
        (folder / "c.toml").write_text(good.replace("United States", "Ireland").replace(
            'url = "https://www.911.gov/"', 'url = "http://example.com/"'), encoding="utf-8")
        packs, problems = country_packs.load_all(folder)
        self.assertEqual(packs, {})
        self.assertEqual(len(problems), 3, problems)
        self.assertTrue(all(p[0] in "abc" for p in problems), problems)


class PageTestCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        for name in ("people", "stock", "readiness"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        settings.put(self.conn, "setup.done", True)
        store = records.Records(self.conn, self.registry)
        self.person = store.create("people__people", {"name": "Maria Garcia", "lives_here": True,
                                                      "phone": "555 0100"})

    def text(self, path, country, today=TODAY):
        settings.put(self.conn, "household.country", country)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: today
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        reply = client.get(path, base_url=BASE)
        self.assertEqual(reply.status_code, 200, path)
        return reply.get_data(as_text=True).replace("&#39;", "'")


class PackPageTests(PageTestCase):
    def test_the_page_shows_each_item_link_first_with_its_date_and_ends_with_the_question(self):
        page = self.text("/country-pack", "United States")
        self.assertIn("<strong>911</strong> Emergency assistance.", page)
        self.assertIn('<a href="https://www.911.gov/" rel="noopener noreferrer">911.gov</a>', page)
        self.assertIn("Federal Emergency Management Agency (FEMA)", page)
        self.assertIn("1 US gallon a person a day (about 3.8 litres)", page)
        self.assertIn("checked 11/16/26", page)  # the household's own date order
        main = page.split("<main")[1]
        items = re.findall(r"<li data-pack-item>.*?</li>|<p data-pack-item>.*?</p>", main, re.S)
        self.assertEqual(len(items), 4)
        for item in items:
            self.assertIn('href="https://', item)
            self.assertIn("checked ", item)
        self.assertLess(main.index("Emergency numbers"), main.index("National bodies"))
        self.assertGreater(main.index("data-pack-question"), main.index("data-pack-item"))
        self.assertIn("Have you checked your local emergency authority's advice for your address", page)
        self.assertNotIn("Due for a re-check", page)

    def test_australia_shows_only_what_was_checked_nationally(self):
        page = self.text("/country-pack", "Australia")
        self.assertIn("National Emergency Management Agency", page)
        self.assertIn("Not in this pack yet", page)
        self.assertIn("No national amount in this pack yet", page)
        self.assertIn("checked 16/11/26", page)

    def test_a_country_without_a_pack_gets_a_calm_line_and_nothing_invented(self):
        page = self.text("/country-pack", "Canada")
        self.assertIn("No country pack yet for Canada.", page)
        main = page.split("<main")[1]
        for number in ("000", "111", "112", "911", "999"):
            self.assertNotIn(f">{number}<", main)
        self.assertNotIn("data-pack-item", main)
        self.assertIn("Choose your household's country", self.text("/country-pack", ""))

    def test_after_the_review_date_the_pack_is_due_for_a_re_check(self):
        page = self.text("/country-pack", "United Kingdom", today=date(2027, 2, 17))
        self.assertIn("Checked 16/11/26.", page)
        self.assertIn("Due for a re-check.", page)
        line = re.search(r"<p class=\"muted\" data-pack-checked>(.*?)</p>", page, re.S).group(1).lower()
        for word in ALARM:  # said calmly, with no alarm words
            self.assertNotIn(word, line, word)
        self.assertNotIn("Due for a re-check", self.text("/country-pack", "United Kingdom", today=date(2027, 2, 16)))

    def test_needs_attention_names_the_pack_water_amount_with_its_source(self):
        store = records.Records(self.conn, self.registry)
        store.create("stock__items", {"name": "Bottled water", "category": "water", "quantity": 12,
                                      "unit": "litres", "drinking": True})
        settings.put(self.conn, "household.people", 2)
        page = self.text("/attention", "New Zealand")
        self.assertIn("Your country pack: 3 litres a person a day", page)
        self.assertIn("getready.govt.nz</a>, checked 16/11/26", page)
        self.assertNotIn("data-pack-water", self.text("/attention", "Canada"))

    def test_settings_and_the_questions_page_link_to_the_pack(self):
        self.assertIn('href="/country-pack"', self.text("/settings", "Australia"))
        self.assertIn('href="/country-pack"', self.text("/questions/readiness", "Australia"))


class EmergencySheetTests(PageTestCase):
    def sheet_block(self, country, today=TODAY):
        page = self.text("/sheet/people/emergency", country, today)
        self.assertIn("Maria Garcia", page)
        match = re.search(r"<div class=\"sheet-pack\" data-sheet-pack>(.*?)</div>", page, re.S)
        return match.group(1) if match else ""

    def test_the_sheet_prints_the_pack_numbers_with_their_source_and_date(self):
        block = self.sheet_block("United Kingdom")
        self.assertIn("<strong>999</strong> (Emergency services)", block)
        self.assertIn("<strong>112</strong>", block)
        self.assertEqual(block.count("gov.uk</a>, checked 16/11/26"), 1)  # one shared source, said once
        self.assertIn("<strong>911</strong>", self.sheet_block("United States"))
        self.assertIn("<strong>111</strong>", self.sheet_block("New Zealand"))
        self.assertIn("Due for a re-check.", self.sheet_block("United States", today=date(2027, 3, 1)))

    def test_australia_keeps_the_readiness_modules_checked_number(self):
        block = self.sheet_block("Australia")
        self.assertIn("<strong>000</strong>", block)
        self.assertIn("checked 21/11/26", block)

    def test_no_pack_says_so_calmly_and_invents_nothing(self):
        block = self.sheet_block("Canada")
        self.assertIn("No country pack yet for Canada. Call your local emergency number.", block)
        self.assertNotIn("<strong>", block)
        self.assertNotIn("<p", self.sheet_block(""))  # no country: the sheet's own words only

    def test_the_pack_adds_at_most_two_short_lines_so_the_sheet_stays_one_page(self):
        """The browser check prints the sheet to one A4 page; here the pack's part is kept to two short lines."""
        for country in ("Australia", "New Zealand", "United Kingdom", "United States", "Canada"):
            block = self.sheet_block(country)
            printed = re.sub(r'<p class="muted no-print">.*?</p>', "", block, flags=re.S)
            words = re.sub(r"<[^>]+>", "", printed).split()
            self.assertLessEqual(len(words), 25, country)
            self.assertLessEqual(printed.count("<p"), 1, country)
