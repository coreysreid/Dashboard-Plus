"""Tests for the large-household speed gate (decision 0202): 600 places five deep, 2,000 Stock items and 3,600 movements load once, and each page stays under a query ceiling and a loose time limit, shows the same as before, and finds every place."""
import re
import sqlite3
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from support import ROOT, TempDirTestCase, freeze_today
import load_example
import time_pages
from dashboard.core import db, records, startup, suggest

TODAY = date(2026, 11, 20)
LEVELS = (20, 40, 80, 160, 300)  # places at each depth, 600 in all
SEPARATOR = " › "
# A loose backstop only: every page here took under 0.35 s on a Linux laptop. CI on Windows is several times slower.
SECONDS = 4.0


def large_household() -> dict:
    """Lane B's invented speed fixture (workbench/drafts/speed_fixture/large_household.toml), made here instead of
    stored: the same 6,270 records exactly (checked once against the file, decision 0202). Every name is invented and
    begins "Example" or "Level"; nothing real is used."""
    people = [f"Example Resident {i:03d}" for i in range(1, 61)]
    pets = [f"Example Pet {i:02d}" for i in range(1, 11)]
    places = []
    for level, size in enumerate(LEVELS, 1):
        for k in range(1, size + 1):
            place = {"name": f"Level {level} place {k:03d}"}
            if level > 1:  # spread evenly over the level above
                place["inside"] = f"Level {level - 1} place {(k - 1) * LEVELS[level - 2] // size + 1:03d}"
            places.append(place)
    items = [{"name": f"Example supply {i + 1:04d}", "category": "pantry", "quantity": 20, "unit": "packs",
              "minimum": 5, "place": f"Level 5 place {i % 300 + 1:03d}", "expires": f"2027-{i % 12 + 1:02d}-20"}
             for i in range(2000)]
    movements = []
    for j in range(3600):  # 100 a month for 36 months from December 2023, used and bought in turn
        month = j // 100
        year, number = 2023 + (11 + month) // 12, (11 + month) % 12 + 1
        day = (j % 100) % (17 if month == 35 else 28) + 1  # the last month stops on 17 November 2026
        movements.append({"item": f"Example supply {j % 2000 + 1:04d}", "reason": "bought" if month % 2 else "used",
                          "amount": 1, "happened_on": date(year, number, day).isoformat()})
    return {"title": "The Example Large Household",
            "summary": "A synthetic speed fixture: 2,000 items, 600 nested places, 60 people, 10 pets, "
                       "36 months of Stock use.",
            "setup": {"people": people, "pets": [{"name": p, "kind": "dog"} for p in pets], "country": "Australia",
                      "region": "New South Wales", "home_type": "house", "storeys": 2, "mobility_needs": False,
                      "hazards": [], "modules": ["people", "pets", "stock"]},
            "people": {"people": [{"name": n, "relationship": "other"} for n in people]},
            "pets": {"pets": [{"name": p, "species": "dog"} for p in pets]},
            "stock": {"places": places, "items": items, "movements": movements}}


def deepest_path(n: int) -> str:
    """The full path of "Level 5 place n", worked out from the rule above."""
    parts, k = [], n
    for level in range(5, 0, -1):
        parts.append(f"Level {level} place {k:03d}")
        if level > 1:
            k = (k - 1) * LEVELS[level - 2] // LEVELS[level - 1] + 1
    return SEPARATOR.join(reversed(parts))


class LargeHouseholdTests(TempDirTestCase):
    """The household is loaded once for the class (about 9 seconds here) and only read by the tests."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._keep = tempfile.TemporaryDirectory()
        cls.data = Path(cls._keep.name) / "data"
        report = startup.prepare(cls.data, ROOT / "modules")
        conn = db.connect(cls.data / "dashboard.db")
        try:
            conn.execute("PRAGMA synchronous=OFF")  # a throwaway folder: speed matters more than a crash-proof save
            registry = records.build_registry(report.loaded)
            household = large_household()
            load_example.apply_setup(conn, registry, [m.name for m in report.loaded], household["setup"])
            cls.loaded = load_example.load_records(conn, registry, household, TODAY)
        finally:
            conn.close()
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

    def get(self, path):
        self.bucket.clear()
        started = time.perf_counter()
        response = self.client.get(path, base_url=time_pages.BASE)
        seconds = time.perf_counter() - started
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True), len(self.bucket), seconds

    # ----- the fixture ---------------------------------------------------------------------------------------
    def test_the_household_is_as_described(self):
        self.assertEqual(self.loaded, 6270)
        counts = {t: self.one(f"SELECT COUNT(*) FROM {t} WHERE deleted_at IS NULL") for t in
                  ("people__people", "pets__pets", "stock__places", "stock__items", "stock__lots", "stock__movements")}
        self.assertEqual(counts, {"people__people": 60, "pets__pets": 10, "stock__places": 600, "stock__items": 2000,
                                  "stock__lots": 2000, "stock__movements": 3600})
        deepest = self.one("WITH RECURSIVE up(id, depth) AS (SELECT id, 1 FROM stock__places WHERE inside IS NULL "
                           "UNION ALL SELECT p.id, up.depth + 1 FROM stock__places p JOIN up ON p.inside = up.id) "
                           "SELECT MAX(depth) FROM up")
        self.assertEqual(deepest, 5)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT substr(happened_on, 1, 7)) FROM stock__movements"), 36)
        names = [r[0] for t in ("people__people", "pets__pets", "stock__places", "stock__items")
                 for r in self.conn.execute(f"SELECT name FROM {t}")]
        self.assertTrue(all(n.startswith(("Example ", "Level ")) for n in names))

    # ----- the gate ------------------------------------------------------------------------------------------
    def pages(self) -> list[tuple[str, str, int]]:
        """(label, path, ceiling on database questions). Each ceiling has room over what was measured (decision
        0202) and does not grow with the household: a page that asks once per row breaks it at once."""
        item = self.one("SELECT id FROM stock__items WHERE name = 'Example supply 0150'")
        place = self.one("SELECT id FROM stock__places WHERE name = 'Level 5 place 150'")
        return [
            ("Home", "/", 78),  # 77 with 0392 plus one for the text size read once a page (0391); 78 to 77 with 0392 (nothing rewritten when a kept figure is the same); 66 to 78: Read or Edit, and the data health check once a day (0382); # 61 since On order is one more Stock list on Home (decision 0324); 62 to 64: the menu lists views on every page (0340) and Home reads the planned-dose choice (0348); 64 to 65: which lists are not everyone's (0375); 65 to 66: how much this person sees (0379)
            ("Needs attention", "/attention", 30),
            ("Stock list", "/t/stock__items", 16),  # 13 to 16: the counts on the Stock views above it (0412); 12 to 13: the text size (0391)
            ("Stock list sorted by name, last first", "/t/stock__items?sort=name&desc=1", 16),  # 13 to 16: the counts on the Stock views above it (0412); 12 to 13: the text size (0391)
            ("Stock list sorted by amount", "/t/stock__items?sort=quantity", 16),  # 13 to 16: the counts on the Stock views above it (0412); 12 to 13: the text size (0391)
            ("Stock list, last rows", "/t/stock__items/rows?offset=1950", 12),
            ("Stock search", "/t/stock__items/suggest?column=name&q=supply 1234", 10),
            ("Place search by a middle name", "/t/stock__places/suggest?column=name&q=Level 3 place 040", 10),
            ("Stock item page", f"/t/stock__items/{item}", 33),  # 32 to 33: the text size (0391); # 31 to 32: Read or Edit (0382); # 26 to 27: On order (0324); 27 to 28: 0343 to 0345; 28 to 29: the menu lists views (0340); 29 to 30: which lists are not everyone's (0375); 30 to 31: how much this person sees (0379)
            ("Add a Stock item (600 places to choose from)", "/t/stock__items/new", 12),
            ("Place page", f"/t/stock__places/{place}", 30),
            ("Batches", "/t/stock__lots", 20),
            ("Movements, first page", "/t/stock__movements", 20),
            ("Movements, last page", "/t/stock__movements/rows?offset=3550", 20),
            ("Printed supplies sheet", "/sheet/stock/supplies", 30),
            ("Places", "/t/stock__places", 15),
            ("Places, last page", "/t/stock__places/rows?offset=550", 15),
            ("Set up my home", "/set-up-home", 12),
            ("Change one place (Set up my home)", "/set-up-home/places/600", 12),
            ("Shopping list", "/shopping", 15),
        ]

    def test_every_page_stays_under_its_query_ceiling_and_opens_in_time(self):
        for label, path, ceiling in self.pages():
            with self.subTest(page=label):
                _, asked, seconds = self.get(path)
                self.assertLessEqual(asked, ceiling, f"{label}: {asked} database questions")
                self.assertLess(seconds, SECONDS, f"{label}: {seconds:.2f} s")

    def test_reading_ahead_shows_exactly_what_reading_one_by_one_showed(self):
        """Pages with reads kept and read ahead in one go (0199, 0202) against the same pages read one by one."""
        stamp = re.compile(r"\d{1,2}(:|%3A)\d\d( ?[ap]m)?")
        paths = ["/t/stock__movements", "/t/stock__movements/rows?offset=1800", "/t/stock__lots",
                 "/t/stock__lots/rows?offset=1000", "/t/stock__lots?sort=place", "/sheet/stock/supplies",
                 "/t/stock__places", "/t/stock__places/rows?offset=300", "/t/stock__items/1", "/t/stock__lots/7",
                 "/t/stock__places/600", "/set-up-home"]
        ahead = {p: stamp.sub("TIME", self.get(p)[0]) for p in paths}
        with mock.patch.object(db, "keep_reads", lambda conn: None):
            for path in paths:
                self.assertEqual(stamp.sub("TIME", self.get(path)[0]), ahead[path], path)

    # ----- what a household sees -----------------------------------------------------------------------------
    def test_a_five_deep_place_path_is_shown_on_the_item_batches_movements_and_sheet(self):
        path = deepest_path(1)
        self.assertEqual(path, "Level 1 place 001 › Level 2 place 001 › Level 3 place 001 › Level 4 place 001 › "
                               "Level 5 place 001")
        item = self.one("SELECT id FROM stock__items WHERE name = 'Example supply 0001'")
        self.assertIn(path, self.get(f"/t/stock__items/{item}")[0])
        self.assertIn(path, self.get("/t/stock__lots")[0])
        self.assertIn(path, self.get("/t/stock__movements")[0])  # through each batch's name
        sheet = self.get("/sheet/stock/supplies")[0]
        self.assertIn(path, sheet)
        self.assertIn("only the first 200 of 2000 are printed here", sheet)

    def test_a_middle_place_name_finds_every_place_under_it(self):
        found = self.client.get("/t/stock__places/suggest?column=name&q=Level 3 place 040",
                                base_url=time_pages.BASE).get_json()
        names = [f["name"] for f in found]
        self.assertTrue(names)
        self.assertTrue(all("Level 3 place 040" in n for n in names), names)
        self.assertIn("Level 1 place 010 › Level 2 place 020 › Level 3 place 040", names)
        self.assertTrue(any(n.count(SEPARATOR) == 4 for n in names), names)  # down to the fifth level
        deep = self.client.get("/t/stock__places/suggest?column=name&q=Level 5 place 300",
                               base_url=time_pages.BASE).get_json()  # a place past the first 500
        self.assertEqual([f["name"] for f in deep][:1], [deepest_path(300)])

    def test_a_supply_is_found_by_its_number_among_two_thousand(self):
        found = self.client.get("/t/stock__items/suggest?column=name&q=supply 1234",
                                base_url=time_pages.BASE).get_json()
        self.assertEqual(found[0], {"name": "Example supply 1234", "existing_id":
                                    self.one("SELECT id FROM stock__items WHERE name = 'Example supply 1234'")})

    def test_the_places_list_reaches_all_600_places(self):
        seen = []
        first, _, _ = self.get("/t/stock__places")
        seen += re.findall(r'href="/t/stock__places/(\d+)" aria-label="Open', first)
        for offset in range(50, 600, 50):
            seen += re.findall(r'href="/t/stock__places/(\d+)" aria-label="Open', self.get(
                f"/t/stock__places/rows?offset={offset}")[0])
        self.assertEqual(len(seen), 600)
        self.assertEqual(len(set(seen)), 600)
        last = self.get("/t/stock__places/rows?offset=550")[0]
        self.assertIn(deepest_path(300), last)  # the list is in path order: Level 1 place 020's branch comes last

    def test_movements_open_on_their_first_and_last_page(self):
        first = self.get("/t/stock__movements")[0]
        self.assertIn("3600 records", first)
        self.assertEqual(len(re.findall(r'href="/t/stock__movements/\d+" aria-label="Open', first)), 50)
        last = self.get("/t/stock__movements/rows?offset=3550")[0]
        self.assertEqual(len(re.findall(r'href="/t/stock__movements/\d+" aria-label="Open', last)), 50)
        self.assertNotIn("data-next", last)

    def test_set_up_my_home_links_each_place_to_its_own_change_form(self):
        page, _, _ = self.get("/set-up-home")
        self.assertLess(len(page), 500_000)  # 44 MB with every place in every list, 3.7 MB with a form each (0207)
        self.assertIn("20 rooms or areas · 580 storage spots", page)
        self.assertEqual(len(re.findall(r'data-place-form="change-\d+"', page)), 600)
        self.assertNotIn('id="inside-', page)  # no rename form held on the page
        self.assertIn('<script src="/static/place-change.js" defer></script>', page)
        room = self.one("SELECT id FROM stock__places WHERE name = 'Level 1 place 020'")
        joins = page.split(f'id="join-{room}"')[1].split("</select>")[0]
        offered = re.findall(r"<option value=\"\d+\"[^>]*>([^<]+)</option>", joins)
        self.assertEqual(len([n for n in offered if SEPARATOR not in n]), 19)  # every other room
        self.assertTrue(all(n.startswith("Level 1 place 020") for n in offered if SEPARATOR in n))
        spot = self.one("SELECT id FROM stock__places WHERE name = 'Level 5 place 300'")
        self.assertIn(f'href="/set-up-home/places/{spot}" data-place-form="change-{spot}"', page)
        form, asked, _ = self.get(f"/set-up-home/places/{spot}")
        choices = form.split(f'id="inside-{spot}"')[1].split("</select>")[0]
        offered = re.findall(r"<option value=\"(\d*)\"[^>]*>", choices)
        self.assertEqual(len(offered), 600)  # Nothing, and every other place: any place in one save
        self.assertIn(f'<option value="{self.one("SELECT inside FROM stock__places WHERE id = ?", (spot,))}" selected>',
                      choices)
        self.assertIn(deepest_path(1), choices)  # a spot in another room
        self.assertIn(f'action="/set-up-home/places/{spot}/delete"', form)


class MatchingTests(unittest.TestCase):
    def test_several_words_match_from_any_word_in_a_name(self):
        own = [{"id": 1, "name": "Garage › Top shelf"}, {"id": 2, "name": "Kitchen › Pantry"},
               {"id": 3, "name": "Shelf top box"}]
        self.assertEqual([f["existing_id"] for f in suggest.suggestions("top shelf", own, [])], [1])
        self.assertEqual([f["existing_id"] for f in suggest.suggestions("pan", own, [])], [2])
        self.assertEqual(suggest.suggestions("op shelf", own, []), [])  # from the start of a word only


if __name__ == "__main__":
    unittest.main()
