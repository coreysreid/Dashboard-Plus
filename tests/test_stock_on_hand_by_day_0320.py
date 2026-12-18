"""Tests for an item's amount on hand by day (decision 0320): one dot for each day its records changed, at the amount at the end of that day, an equal table, a labelled Keep at least line, the current unit only, and no prices or forecasts."""
import html
import re
import shutil
import xml.etree.ElementTree as ET

from support import ROOT, TempDirTestCase
from test_bar_charts import TODAY, BarsTestCase
from dashboard.core import actions, analysis, daily, db, levels, modules, records, settings, startup, unit_change

ITEMS, LOTS, MOVES = "stock__items", "stock__lots", "stock__movements"
SVG = "{http://www.w3.org/2000/svg}"


class OnHandCase(BarsTestCase):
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

    def saved_on(self, day, hour=1):
        """Saves from now on happen on `day` at `hour` in UTC (the same day in Sydney before 13:00 UTC)."""
        self.store.clock = lambda: f"{day}T{hour:02d}:00:00+00:00"

    def item(self, day="2026-11-10", **values):
        self.saved_on(day)
        return self.store.create(ITEMS, dict({"name": "Rice", "unit": "tins"}, **values))

    def move(self, item, day, amount, reason="bought", hour=1, **extra):
        self.saved_on(day, hour)
        return self.store.create(MOVES, dict({"item": item, "reason": reason, "amount": amount,
                                              "happened_on": day}, **extra))

    def card(self, item) -> str:
        page = self.page(f"/t/{ITEMS}/{item}")
        if "data-on-hand-by-day" not in page:
            return ""
        start = page.index("data-on-hand-by-day")
        return page[start:page.index("</section>", start)]

    def svg(self, card: str) -> ET.Element:
        begin = card.index("<svg")
        return ET.fromstring(card[begin:card.index("</svg>", begin) + 6])

    def dot_words(self, card: str) -> list[str]:
        return [a.get("aria-label") for a in self.svg(card).iter(f"{SVG}a")]

    def rows(self, card: str) -> list[list[str]]:
        body = card[card.index("<tbody>"):card.index("</tbody>")]
        return [[re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", cell)).strip()
                 for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
                for row in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S)]

    @staticmethod
    def text(card: str) -> str:
        return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", card)))


class DeclarationTests(TempDirTestCase):
    TABLES = '''[tables.items]
title = "Items"
columns.name = { type = "text", required = true }
columns.quantity = { type = "decimal", min = 0 }
columns.unit = { type = "text" }
columns.minimum = { type = "decimal", min = 0 }
columns.note = { type = "text" }
columns.secret = { type = "decimal", sensitive = true, travels = "never" }

[tables.lots]
title = "Lots"
columns.item = { type = "link", to = "items", required = true, on_delete = "cascade" }
columns.quantity = { type = "decimal", required = true, min = 0 }

[tables.lots.total]
link = "item"
amount = "quantity"
into = "quantity"
'''

    def problems(self, level: str) -> list[str]:
        self.make_module("demo", tables=self.TABLES + "\n[tables.items.level]\n" + level, labels=None)
        found, failures = modules.discover(self.tmp / "modules")
        return failures.get("demo", [])

    def test_stock_declares_its_level_and_it_loads(self):
        found, failures = modules.discover(ROOT / "modules")
        self.assertEqual(failures, {})
        stock = next(m for m in found if m.name == "stock")
        self.assertEqual(stock.tables["items"].level,
                         {"amount": "quantity", "unit": "unit", "keep_at_least": "minimum"})
        self.assertEqual(self.problems('amount = "quantity"\nunit = "unit"\nkeep_at_least = "minimum"\n'), [])

    def test_a_private_or_wrong_column_does_not_load(self):
        for level in ('amount = "secret"\n', 'amount = "note"\n', 'amount = "minimum"\n',
                      'amount = "quantity"\nkeep_at_least = "secret"\n',
                      'amount = "quantity"\nkeep_at_least = "note"\n', 'amount = "quantity"\nunit = "minimum"\n',
                      'amount = "quantity"\ncolour = "red"\n'):
            with self.subTest(level=level):
                found = self.problems(level)
                self.assertTrue(found, level)
                self.assertTrue(any("level" in p for p in found), found)
        self.assertIn("added up into", " ".join(self.problems('amount = "minimum"\n')))


class OnHandTests(OnHandCase):
    def test_bought_used_and_counted_fewer_draw_three_dots_equal_to_the_table(self):
        rice = self.item(minimum=4)
        self.move(rice, "2026-11-10", 6)
        self.move(rice, "2026-11-11", 2, "used")
        lot = self.conn.execute(f"SELECT id FROM {LOTS} WHERE item = ?", (rice,)).fetchone()[0]
        self.move(rice, "2026-11-12", 1, "counted_less", lot=lot)
        found = levels.by_day(self.store.history(ITEMS, rice), self.registry[ITEMS].table.level,
                              daily.household_zone(self.conn),
                              TODAY)
        self.assertEqual([(d.day.isoformat(), float(d.amount), d.unit) for d in found],
                         [("2026-11-10", 6.0, "tins"), ("2026-11-11", 4.0, "tins"), ("2026-11-12", 3.0, "tins")])
        card = self.card(rice)
        dots = self.dot_words(card)
        self.assertEqual(len(dots), 3)
        self.assertEqual(self.svg(card).findall(f".//{SVG}polyline"), [], "no line between dots")
        rows = self.rows(card)
        self.assertEqual([r[1] for r in rows], ["6 tins", "4 tins", "3 tins"])
        self.assertEqual([f"{r[0]}: {r[1]}" + (", below Keep at least" if r[2].startswith("Below") else "")
                          for r in rows], dots)
        self.assertEqual([r[2] for r in rows], ["Not below", "Not below", "Below Keep at least"])
        words = self.text(card)
        self.assertIn("as your records showed it at the end of each day", words)
        self.assertIn("Scale starts at", self.svg(card).find(f"{SVG}desc").text + "".join(self.svg(card).itertext()))

    def test_several_saves_on_one_day_make_one_dot_at_the_end_of_that_day(self):
        rice = self.item()
        self.move(rice, "2026-11-10", 6, hour=0)
        self.move(rice, "2026-11-10", 1, "used", hour=3)
        self.move(rice, "2026-11-10", 1, "used", hour=5)
        self.move(rice, "2026-11-12", 1, "used")
        card = self.card(rice)
        self.assertEqual([r[1] for r in self.rows(card)], ["4 tins", "3 tins"])
        self.assertEqual(len(self.dot_words(card)), 2)

    def test_the_day_is_the_day_it_was_saved_not_the_day_it_happened(self):
        rice = self.item()
        self.move(rice, "2026-11-10", 6)
        self.saved_on("2026-11-14")
        self.store.create(MOVES, {"item": rice, "reason": "used", "amount": 1, "happened_on": "2026-11-11"})
        self.assertIn("14/11/26", self.rows(self.card(rice))[-1][0])

    def test_after_a_unit_change_only_the_new_unit_is_drawn_and_older_days_keep_theirs(self):
        rice = self.item(minimum=1)
        self.move(rice, "2026-11-10", 6)
        self.move(rice, "2026-11-11", 2, "used")
        self.saved_on("2026-11-12")
        rev = unit_change.revision(self.store, self.registry[ITEMS], rice)
        unit_change.apply(self.store, ITEMS, rice, "packs", "convert", rev, actions.new_operation(), factor="0.5")
        self.move(rice, "2026-11-13", 1, "used")
        card = self.card(rice)
        self.assertEqual([r[1] for r in self.rows(card)], ["6 tins", "4 tins", "2 packs", "1 pack"])
        self.assertEqual(len(self.dot_words(card)), 2)
        self.assertTrue(all("pack" in d for d in self.dot_words(card)))
        self.assertIn("Counted in tins then", self.rows(card)[0][2])
        self.assertIn("Only the days counted in packs are drawn", self.text(card))

    def test_fewer_than_two_days_draws_nothing_and_says_so(self):
        rice = self.item()
        self.move(rice, "2026-11-10", 6)
        card = self.card(rice)
        self.assertNotIn("<svg", card)
        self.assertIn("Nothing is drawn until your records of Rice have changed on at least two days.",
                      self.text(card))
        self.assertEqual([r[1] for r in self.rows(card)], ["6 tins"])

    def test_no_amount_ever_means_no_card(self):
        self.assertEqual(self.card(self.item()), "")

    def test_the_keep_at_least_line_is_labelled_in_words_and_absent_without_a_minimum(self):
        rice = self.item(minimum=4)
        self.move(rice, "2026-11-10", 6)
        self.move(rice, "2026-11-11", 3, "used")
        svg = self.svg(self.card(rice))
        self.assertEqual(len(svg.findall(f".//{SVG}line[@stroke-dasharray]")), 1)
        self.assertIn("Keep at least 4 tins (today's)", "".join(svg.itertext()))
        self.assertIn("uses today's Keep at least", self.text(self.card(rice)))
        beans = self.item(name="Beans")
        self.move(beans, "2026-11-10", 6)
        self.move(beans, "2026-11-11", 3, "used")
        card = self.card(beans)
        self.assertEqual(self.svg(card).findall(f".//{SVG}line[@stroke-dasharray]"), [])
        self.assertNotIn("Keep at least", "".join(self.svg(card).itertext()))
        self.assertEqual({r[2] for r in self.rows(card)}, {"No Keep at least set"})

    def test_a_priced_stock_in_leaks_no_price_and_no_forbidden_words(self):
        rice = self.item(minimum=10)
        self.move(rice, "2026-11-10", 6, price="7.35", price_basis="total", currency="AUD")
        self.move(rice, "2026-11-11", 6, "used")
        page = self.page(f"/t/{ITEMS}/{rice}")
        card = self.card(rice)
        self.assertNotIn("7.35", page)
        self.assertNotIn("AUD", card)
        self.assertNotIn("$", self.text(card))
        lower = self.text(card).lower()
        for word in ("missed", "ran out because", "forecast", "will run out", "expected", "predict"):
            self.assertNotIn(word, lower)
        self.assertIn("No dot on a day means your records did not change that day.", self.text(card))

    def test_a_deleted_batch_shows_as_the_drop_it_made_and_a_deleted_item_has_no_card(self):
        rice = self.item()
        self.move(rice, "2026-11-10", 6)
        self.move(rice, "2026-11-11", 2)
        second = self.conn.execute(f"SELECT MAX(id) FROM {LOTS} WHERE item = ?", (rice,)).fetchone()[0]
        self.saved_on("2026-11-12")
        self.store.delete(LOTS, second)
        self.assertEqual([r[1] for r in self.rows(self.card(rice))], ["6 tins", "8 tins", "6 tins"])
        self.saved_on("2026-11-13")
        self.store.delete(ITEMS, rice)
        self.assertEqual(self.card(rice), "")

    def test_older_than_a_year_is_left_out(self):
        rice = self.item(day="2025-06-01")
        self.move(rice, "2025-06-01", 6)
        self.move(rice, "2026-11-10", 1, "used")
        self.move(rice, "2026-11-11", 1, "used")
        self.assertEqual([r[1] for r in self.rows(self.card(rice))], ["5 tins", "4 tins"])

    def test_the_picture_has_a_title_and_description_and_fits_a_phone(self):
        rice = self.item(minimum=2)
        self.move(rice, "2026-11-10", 6)
        self.move(rice, "2026-11-11", 2, "used")
        card = self.card(rice)
        svg = self.svg(card)
        self.assertIn("Amount on hand by day, Rice", svg.find(f"{SVG}title").text)
        self.assertIn("The dashed line is Keep at least 2 tins", svg.find(f"{SVG}desc").text)
        self.assertEqual(svg.get("viewBox").split()[2], "340")
        for text in svg.iter(f"{SVG}text"):
            self.assertLessEqual(float(text.get("x")), 340)
            self.assertGreaterEqual(float(text.get("x")), 0)

    def test_not_offered_to_analysis(self):
        self.assertFalse([m for m in analysis.measures(self.registry) if m.info.name == ITEMS])

