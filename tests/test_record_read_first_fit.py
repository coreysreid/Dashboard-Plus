"""Tests for record pages that fit the screen: More on a phone, cards that leave no blank grid cell, chosen widths kept (decision 0156)."""
import re
import sqlite3
import unittest

from support import ROOT
from test_bar_charts import BASE, BarsTestCase
from dashboard.core import db, migrations, page_layouts

TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
PETS = page_layouts.record_kind("pets__pets")
PET = [("summary", 2), ("chart", 2), ("feeding", 1), ("calendar", 2), ("bars", 1), ("compare", 1), ("timeline", 1),
       ("details", 1), ("history", 1)]
VEHICLE = [("summary", 2), ("chart", 2), ("timeline", 1), ("details", 1), ("history", 1)]
PERSON = [("summary", 2), ("timeline", 1), ("under", 2), ("details", 1), ("history", 1)]


def cards(widths, chosen=()):
    return [{"kind": kind, "width": width, "chosen": kind in chosen} for kind, width in widths]


def blank_before_last_row(spans, columns):
    """Grid cells left empty before the last row, placing cards in order as the browser does (no dense packing)."""
    blank, fill = 0, 0
    for span in spans:
        if fill + span > columns:
            blank, fill = blank + columns - fill, 0
        fill = (fill + span) % columns
    return blank


def fits(page: str, ident: str) -> str:
    return re.search(rf'id="{ident}" data-fit="([^"]*)"', page).group(1)


class FitTests(unittest.TestCase):
    def test_summary_sits_beside_the_chart_at_three_columns_and_both_are_wide_at_four(self):
        self.assertEqual(page_layouts.fit(cards(PET), 3)[:2], [1, 2])
        self.assertEqual(page_layouts.fit(cards(VEHICLE), 3)[:2], [1, 2])
        self.assertEqual(page_layouts.fit(cards(PET), 4)[:2], [2, 2])
        self.assertEqual(page_layouts.fit(cards(PET), 5)[:3], [2, 2, 1])

    def test_no_blank_cell_before_the_last_row_at_any_column_count(self):
        for name, widths in (("pet", PET), ("vehicle", VEHICLE), ("person", PERSON)):
            for columns in range(2, page_layouts.MOST_COLUMNS + 1):
                spans = page_layouts.fit(cards(widths), columns)
                self.assertEqual(len(spans), len(widths))
                self.assertTrue(all(1 <= s <= columns for s in spans), (name, columns, spans))
                self.assertEqual(blank_before_last_row(spans, columns), 0, (name, columns, spans))

    def test_a_chosen_width_is_kept_and_the_others_fit_around_it(self):
        spans = page_layouts.fit(cards(PET, chosen={"summary"}), 3)
        self.assertEqual(spans[0], 2)
        self.assertEqual(blank_before_last_row(spans, 3), 0)
        chosen = cards(VEHICLE, chosen={"summary", "chart"})
        self.assertEqual(page_layouts.fit(chosen, 3)[:2], [2, 2])  # even when it leaves a gap
        self.assertEqual(page_layouts.fit([{"kind": "chart", "width": 3, "chosen": True}], 2), [2])  # never wider than the grid

    def test_every_column_count_is_written_for_the_page(self):
        words = page_layouts.fitted(cards(VEHICLE))
        self.assertEqual(words[0], "2:2 3:1 4:2 5:2 6:2 7:2 8:2")
        self.assertEqual(page_layouts.fitted([]), [])


class ChosenWidthTests(unittest.TestCase):
    DEFAULTS = [("summary", 2), ("chart:w", 2), ("details", 1)]

    def setUp(self):
        self.conn = sqlite3.connect(":memory:", isolation_level=None)
        self.addCleanup(self.conn.close)
        self.conn.row_factory = sqlite3.Row
        for migration in migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER):
            for statement in db.split_statements(migration.sql):
                self.conn.execute(statement)

    def placed(self):
        return {c["key"]: c for c in page_layouts.arrange(self.DEFAULTS, page_layouts.saved(self.conn, PETS))}

    def test_pressing_a_cards_own_width_saves_it_as_chosen_once(self):
        self.assertFalse(self.placed()["summary"]["chosen"])
        self.assertTrue(page_layouts.change(self.conn, PETS, self.DEFAULTS, "summary", width=2))
        self.assertFalse(page_layouts.change(self.conn, PETS, self.DEFAULTS, "summary", width=2))  # already chosen
        placed = self.placed()
        self.assertEqual((placed["summary"]["width"], placed["summary"]["chosen"]), (2, True))
        self.assertFalse(placed["chart:w"]["chosen"])  # the others still fit the screen
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "details", move="earlier")  # a later save keeps it
        self.assertTrue(self.placed()["summary"]["chosen"])
        page_layouts.reset(self.conn, PETS, self.DEFAULTS)
        self.assertFalse(self.placed()["summary"]["chosen"])


class FitPageTests(BarsTestCase):
    MODULES = ("people", "stock", "pets", "pet_feeding", "routines", "medicine_doses")

    def setUp(self):
        super().setUp()
        self.store.create("pets__weigh_ins", {"pet": self.rex, "day": "2026-11-12", "weight": "31.2"})
        self.web = self.client()
        self.address = f"/t/pets__pets/{self.rex}"

    def press(self, card, **form):
        data = {"_csrf": self.web.csrf, "record": str(self.rex), "card": card, **form}
        self.assertEqual(self.web.post("/t/pets__pets/arrange", base_url=BASE, data=data).status_code, 302)

    def test_the_cards_say_their_span_for_each_column_count(self):
        page = self.page(self.address, self.web)
        self.assertIn('<div class="cards fitted" id="record-cards">', page)
        self.assertIn("3:1", fits(page, "sec-summary").split())
        self.assertIn("3:2", fits(page, "sec-chart-1").split())
        self.assertIn("4:2", fits(page, "sec-summary").split())

    def test_a_pressed_width_is_kept_and_put_back_lets_it_fit_again(self):
        arranging = self.page(self.address + "?mode=arrange", self.web)
        summary = arranging[arranging.index('aria-label="Arrange Summary"'):]
        summary = summary[:summary.index("</form>")]
        self.assertIn("Now: fits the screen", summary)
        self.assertNotIn('aria-pressed="true"', summary)
        self.press("summary", width="2")
        page = self.page(self.address, self.web)
        self.assertEqual(set(fits(page, "sec-summary").split()), {f"{n}:2" for n in range(2, 9)})
        arranging = self.page(self.address + "?mode=arrange", self.web)
        self.assertIn('aria-pressed="true" aria-label="Summary 2 columns wide"', arranging)
        self.web.post("/t/pets__pets/arrange/reset", base_url=BASE, data={"_csrf": self.web.csrf, "record": str(self.rex)})
        self.assertIn("3:1", fits(self.page(self.address, self.web), "sec-summary").split())

    def test_on_a_phone_add_and_arrange_fold_under_more_beside_edit(self):
        page = self.page(self.address, self.web)
        tools = page[page.index('class="actions record-tools"'):]
        tools = tools[:tools.index('<div class="cards')]
        self.assertLess(tools.index('id="edit-record"'), tools.index('class="tools-more"'))
        more = tools[tools.index('class="tools-more"'):tools.index("</details>", tools.index('class="tools-more"'))]
        self.assertIn("<summary>More<span class=\"vh\">: add something linked or arrange this page</span></summary>", more)
        self.assertIn('id="arrange-page-more"', more)
        self.assertIn("Add to Vet visits", more)
        wide = tools[tools.index('class="tools-wide"'):tools.index('class="tools-more"')]
        self.assertIn('id="arrange-page"', wide)
        self.assertEqual(page.count('id="skip-to"'), 1)  # Skip to stays in the page, in its place
        base = (TEMPLATES / "_style.css").read_text(encoding="utf-8")
        self.assertIn(".record-tools .tools-wide { display: none; } .record-tools .tools-more { display: block; }", base)
        self.assertIn("#skip-to:not(:focus-within) { position: absolute;", base)
        self.assertIn(".cards.fitted { container-type: inline-size; }", base)
        self.assertIn('@container (68rem <= width < 91rem) { .fitted > [data-fit~="3:1"] { grid-column: span 1; }', base)
        self.assertNotIn("<script>", page)
