"""Tests for Arrange this page (decision 0149): the migration, move, hide, show, width, reset, unknown and new cards, the session check and plain forms."""
import re
import sqlite3
import unittest

from support import ROOT
from test_bar_charts import BASE, BarsTestCase
from dashboard.core import db, migrations, page_layouts

TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
PETS = page_layouts.record_kind("pets__pets")


def keys(page: str) -> list[str]:
    """The cards shown on a record's page, in page order."""
    return re.findall(r'data-card="([^"]+)"', page)


class MigrationTests(unittest.TestCase):
    def test_core_0012_makes_the_page_layouts_table_with_its_checks(self):
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.row_factory = sqlite3.Row
        core = migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER)
        self.assertEqual((core[11].number, core[11].name), (12, "page_layouts"))
        for migration in core:
            for statement in db.split_statements(migration.sql):
                conn.execute(statement)
        columns = [r["name"] for r in conn.execute("PRAGMA table_info(core__page_layouts)")]
        self.assertEqual(columns, ["page_kind", "card_key", "position", "hidden", "width", "updated_at"])
        conn.execute("INSERT INTO core__page_layouts VALUES ('record:x', 'summary', 0, 0, NULL, 'now')")
        for bad in ("('record:x', 'details', 1, 2, NULL, 'now')", "('record:x', 'details', 1, 0, 4, 'now')",
                    "('record:x', 'summary', 1, 0, 1, 'now')"):  # hidden 0 or 1, width 1 to 3, one row a card
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(f"INSERT INTO core__page_layouts VALUES {bad}")


class ArrangeTests(unittest.TestCase):
    DEFAULTS = [("summary", 2), ("chart:w", 2), ("timeline", 1), ("details", 1), ("history", 1)]

    def setUp(self):
        self.conn = sqlite3.connect(":memory:", isolation_level=None)  # as db.connect: transactions are explicit
        self.addCleanup(self.conn.close)
        self.conn.row_factory = sqlite3.Row
        for migration in migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER):
            for statement in db.split_statements(migration.sql):
                self.conn.execute(statement)

    def order(self, defaults=None):
        return [c["key"] for c in page_layouts.arrange(defaults or self.DEFAULTS, page_layouts.saved(self.conn, PETS))
                if not c["hidden"]]

    def test_nothing_saved_is_the_programs_own_order(self):
        self.assertEqual(self.order(), [k for k, _ in self.DEFAULTS])

    def test_move_earlier_and_later_hide_show_and_width(self):
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "details", move="earlier")
        self.assertEqual(self.order(), ["summary", "chart:w", "details", "timeline", "history"])
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "summary", move="later")
        self.assertEqual(self.order(), ["chart:w", "summary", "details", "timeline", "history"])
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "summary", hidden=True)
        self.assertEqual(self.order(), ["chart:w", "details", "timeline", "history"])
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "details", move="earlier")  # passes over hidden cards
        self.assertEqual(self.order(), ["details", "chart:w", "timeline", "history"])
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "summary", hidden=False)
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "timeline", width=3)
        widths = {c["key"]: c["width"] for c in page_layouts.arrange(self.DEFAULTS, page_layouts.saved(self.conn, PETS))}
        self.assertEqual((widths["timeline"], widths["chart:w"]), (3, 2))
        stored = self.conn.execute("SELECT width FROM core__page_layouts WHERE card_key = 'chart:w'").fetchone()[0]
        self.assertIsNone(stored)  # its own width is not copied, so it follows the program if that changes

    def test_the_first_card_cannot_move_earlier_and_a_repeat_changes_nothing(self):
        self.assertFalse(page_layouts.change(self.conn, PETS, self.DEFAULTS, "summary", move="earlier"))
        self.assertFalse(page_layouts.change(self.conn, PETS, self.DEFAULTS, "summary", hidden=False))
        self.assertEqual(page_layouts.saved(self.conn, PETS), {})

    def test_every_change_and_the_reset_are_lines_in_history(self):
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "history", hidden=True)
        self.assertTrue(page_layouts.reset(self.conn, PETS, self.DEFAULTS))
        self.assertEqual(self.order(), [k for k, _ in self.DEFAULTS])
        self.assertFalse(page_layouts.reset(self.conn, PETS, self.DEFAULTS))  # nothing left to put back
        lines = page_layouts.history(self.conn, PETS)
        self.assertEqual([l["action"] for l in lines], ["page_layout_reset", "page_layout"])
        self.assertEqual(lines[1]["after"]["hidden"], "history")
        self.assertIn(["history", 1, 1], lines[0]["before"]["cards"])

    def test_a_card_no_longer_on_the_page_is_ignored_and_a_new_card_takes_its_default_place(self):
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "history", move="earlier")
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "history", move="earlier")
        # The chart's module is switched off, and a calendar and a bars card are new since the layout was saved.
        later = [("summary", 2), ("calendar:c", 2), ("bars:b:k", 1), ("timeline", 1), ("details", 1),
                 ("history", 1)]
        self.assertEqual(self.order(later), ["summary", "calendar:c", "bars:b:k", "history", "timeline", "details"])
        self.assertEqual(self.order(), ["summary", "chart:w", "history", "timeline", "details"])  # back on: kept

    def test_a_card_not_on_the_page_and_a_choice_not_offered_are_refused(self):
        with self.assertRaises(page_layouts.LayoutError):
            page_layouts.change(self.conn, PETS, self.DEFAULTS, "chart:gone", hidden=True)
        with self.assertRaises(page_layouts.LayoutError):
            page_layouts.change(self.conn, PETS, self.DEFAULTS, "summary", width=4)
        with self.assertRaises(page_layouts.LayoutError):
            page_layouts.change(self.conn, PETS, self.DEFAULTS, "summary", move="sideways")


class ArrangePagesTests(BarsTestCase):
    MODULES = ("people", "stock", "pets", "pet_feeding", "routines", "medicine_doses")

    def setUp(self):
        super().setUp()
        self.store.create("pets__weigh_ins", {"pet": self.rex, "day": "2026-11-12", "weight": "31.2"})
        self.store.update("pets__pets", self.rex, {"microchip": "900000000000123"})
        self.web = self.client()
        self.address = f"/t/pets__pets/{self.rex}"

    def press(self, card, status=302, **form):
        data = {"_csrf": self.web.csrf, "record": str(self.rex), "card": card, **form}
        reply = self.web.post("/t/pets__pets/arrange", base_url=BASE, data=data)
        self.assertEqual(reply.status_code, status, reply.get_data(as_text=True)[:300])
        return reply

    def test_the_read_view_offers_arrange_and_arrange_mode_has_plain_forms_on_every_card(self):
        page = self.page(self.address, self.web)
        self.assertIn(f'<a class="button quiet" href="{self.address}?mode=arrange" id="arrange-page">Arrange this page</a>',
                      page)
        self.assertNotIn('class="arrange-tools"', page)
        arranging = self.page(self.address + "?mode=arrange", self.web)
        shown = keys(arranging)
        self.assertEqual(shown[0], "summary")
        self.assertIn("chart:pets__weigh_ins", shown)
        forms = re.findall(r'<form method="post" action="/t/pets__pets/arrange" class="arrange-tools"[^>]*>(.*?)</form>',
                           arranging, re.S)
        self.assertEqual(len(forms), len(shown))
        for form in forms:  # a plain form with the session check: it works without the page's scripts
            self.assertIn(f'name="_csrf" value="{self.web.csrf}"', form)
            self.assertIn('name="do" value="hide"', form)
            self.assertEqual(len(re.findall(r'name="width" value="[123]"', form)), 3)
        self.assertNotIn('value="earlier" aria-label="Move Summary earlier"', forms[0])  # nothing before the first
        self.assertIn('aria-label="Move Summary later"', forms[0])
        self.assertNotIn('value="later"', forms[-1])
        self.assertIn('aria-pressed="false" aria-label="Summary 2 columns wide"', forms[0])
        self.assertIn("Now: fits the screen", forms[0])  # no width pressed yet (decision 0156)
        self.assertIn(f'<a class="button" href="{self.address}" id="arrange-done">Done</a>', arranging)
        self.assertNotIn('id="arrange-reset"', arranging)  # nothing to put back yet
        self.assertIn("Nothing is hidden.", arranging)
        self.assertNotIn("<script>", arranging)

    def test_move_hide_show_width_and_reset_through_the_pages(self):
        before = keys(self.page(self.address, self.web))
        reply = self.press("details", do="earlier")
        self.assertTrue(reply.headers["Location"].endswith(f"{self.address}?mode=arrange#sec-details"))
        after = keys(self.page(self.address, self.web))
        self.assertLess(after.index("details"), before.index("details"))
        self.press("chart:pets__weigh_ins", width="3")
        self.assertIn('class="card span-3" id="sec-chart-1"', self.page(self.address, self.web))
        self.press("chart:pets__weigh_ins", width="1")
        self.assertIn('<section class="card" id="sec-chart-1"', self.page(self.address, self.web))
        self.press("history", do="hide")
        page = self.page(self.address, self.web)
        self.assertNotIn('data-card="history"', page)
        self.assertNotIn('href="#sec-history"', page)  # Skip to follows what is shown
        arranging = self.page(self.address + "?mode=arrange", self.web)
        self.assertIn('<li data-hidden-card="history"><span>History</span>', arranging)
        self.assertIn('id="arrange-reset"', arranging)
        self.press("history", do="show")
        self.assertIn('data-card="history"', self.page(self.address, self.web))
        reset = self.web.post("/t/pets__pets/arrange/reset", base_url=BASE,
                              data={"_csrf": self.web.csrf, "record": str(self.rex)})
        self.assertEqual(reset.status_code, 302)
        self.assertIn("Put back as it was.", self.page(self.address + "?mode=arrange&reset=1", self.web))
        self.assertEqual(keys(self.page(self.address, self.web)), before)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__page_layouts").fetchone()[0], 0)

    def test_a_layout_is_shared_by_every_page_of_the_list_and_kept_with_history(self):
        other = self.store.create("pets__pets", {"name": "Example Cat", "species": "cat"})
        self.press("summary", do="later")
        self.assertNotEqual(keys(self.page(f"/t/pets__pets/{other}", self.web))[0], "summary")
        self.assertEqual(page_layouts.history(self.conn, PETS)[0]["after"]["moved"], "later")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__audit WHERE table_name = ?",
                                           (page_layouts.HISTORY,)).fetchone()[0], 1)

    def test_hiding_details_warns_and_keeps_what_is_not_filled_in_within_reach(self):
        self.press("details", do="hide")
        arranging = self.page(self.address + "?mode=arrange", self.web)
        self.assertIn("<strong>Details is hidden.</strong>", arranging)
        page = self.page(self.address, self.web)
        self.assertNotIn('data-card="details"', page)
        hint = page[page.index('id="details-hidden"'):]
        self.assertIn("Not filled in yet: ", hint)
        self.assertIn(f'href="{self.address}?mode=edit"', hint)

    def test_hiding_a_card_never_takes_away_a_private_details_protection(self):
        person = self.store.create("people__people", {"name": "Example Person"})
        address = f"/t/people__people/{person}"
        self.web.post("/t/people__people/arrange", base_url=BASE, data={
            "_csrf": self.web.csrf, "record": str(person), "card": "summary", "do": "hide"})
        page = self.page(address, self.web)
        self.assertNotIn('data-card="summary"', page)
        arranging = self.page(address + "?mode=arrange", self.web)
        hidden = arranging[arranging.index('id="arrange-hidden"'):]
        self.assertIn("<span>Summary</span>", hidden)  # a hidden card is listed by its title only
        self.assertNotIn("<dl", hidden)

    def test_an_unknown_card_is_ignored_and_a_choice_not_offered_is_refused(self):
        reply = self.press("chart:not_a_list", do="hide")
        self.assertTrue(reply.headers["Location"].endswith("#arrange-hidden"))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__page_layouts").fetchone()[0], 0)
        self.press("summary", status=400, do="sideways")
        self.press("summary", status=400, width="4")
        self.press("summary", status=400)
        missing = self.web.post("/t/pets__pets/arrange", base_url=BASE, data={
            "_csrf": self.web.csrf, "record": "99999", "card": "summary", "do": "hide"})
        self.assertEqual(missing.status_code, 404)

    def test_a_press_without_the_session_check_is_refused_and_changes_nothing(self):
        for path in ("/t/pets__pets/arrange", "/t/pets__pets/arrange/reset"):
            reply = self.web.post(path, base_url=BASE, data={"record": str(self.rex), "card": "details",
                                                              "do": "hide"})
            self.assertEqual(reply.status_code, 400)
            wrong = self.web.post(path, base_url=BASE, data={"_csrf": "not-the-token", "record": str(self.rex),
                                                              "card": "details", "do": "hide"})
            self.assertEqual(wrong.status_code, 400)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__page_layouts").fetchone()[0], 0)

    def test_a_private_list_has_no_read_view_to_arrange(self):
        private = [n for n, i in self.registry.items() if i.table.private]
        self.assertTrue(private)
        reply = self.web.post(f"/t/{private[0]}/arrange", base_url=BASE, data={
            "_csrf": self.web.csrf, "record": "1", "card": "summary", "do": "hide"})
        self.assertEqual(reply.status_code, 404)

    def test_widths_never_make_the_page_scroll_sideways_and_the_tools_stay_off_paper(self):
        base = (TEMPLATES / "_style.css").read_text(encoding="utf-8")
        self.assertIn("@container (width >= 45rem) { .cards > .span-2, .cards > .span-3 { grid-column: span 2; } }", base)
        self.assertIn("@container (width >= 68rem) { .cards > .span-3 { grid-column: span 3; } }", base)
        self.assertIn(".arrange-tools, .arrange-bar, #arrange-hidden { display: none; }", base)
