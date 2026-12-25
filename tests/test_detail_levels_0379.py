"""Tests for decision 0379: Simple, Standard and Advanced. Each level shows its own features and those before it, a person's switch wins, what is left out still opens with a note, and no safety page is ever left out."""
import re
import unittest
from datetime import date
from unittest import mock

import load_example
from support import ROOT, TempDirTestCase, freeze_today, main_part
from test_owners_groups_0375 import OwnersTestCase
from dashboard.core import backups, db, detail_levels as levels, helpers, records, settings, startup, users_sign_in as sign_in
from dashboard.web.app import create_app

PORT = 5379
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 6, 1)
WHAT = {level: {f.key for f in levels.FEATURES if f.level == level} for level in levels.ORDER}
EVERYTHING = "Show everything for this page"


def real_default(test):
    """Every other test starts at Advanced (tests/support.py); these start where a household does."""
    patcher = mock.patch.object(levels, "DEFAULT", "standard")
    patcher.start()
    test.addCleanup(patcher.stop)


class RegistryTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        real_default(self)

    def on(self, level, **switches):
        choice = levels.Choice(level, switches)
        return {f.key for f in levels.FEATURES if choice.on(f.key)}

    def test_each_level_has_exactly_its_own_and_those_before(self):
        self.assertEqual(self.on("simple"), WHAT["simple"])
        self.assertEqual(self.on("standard"), WHAT["simple"] | WHAT["standard"])
        self.assertEqual(self.on("advanced"), set(levels.BY_KEY))
        self.assertEqual(WHAT["simple"], {"questions", "print_sheets"})
        self.assertEqual(WHAT["standard"], {"my_views", "review", "connections", "week", "sorting", "charts", "calendars",
                                            "history", "months", "side_by_side", "patterns"})
        self.assertEqual(WHAT["advanced"], {"scatter", "correlation", "smoothed", "trends", "noticed", "filters", "tables",
                                            "data_details", "health_details", "export_choices", "usefulness"})

    def test_a_switch_wins_over_the_level_both_ways(self):
        self.assertEqual(self.on("simple", scatter=True), WHAT["simple"] | {"scatter"})
        self.assertEqual(self.on("advanced", charts=False), set(levels.BY_KEY) - {"charts"})

    def test_every_feature_says_what_it_is(self):
        self.assertEqual(len(levels.BY_KEY), len(levels.FEATURES))
        for f in levels.FEATURES:
            self.assertIn(f.level, levels.ORDER, f.key)
            self.assertTrue(f.name and f.words.endswith("."), f.key)

    def test_no_safety_page_belongs_to_a_feature(self):
        for path in levels.NEVER_HIDDEN + ("/settings/backups/main/x.db", "/settings/connections/approve/x", "/sign-in",
                                           "/settings/connections/1/crossed", "/t/stock__items/1/erase", "/unlock"):
            self.assertIsNone(levels.page_feature(path), path)


class SavingTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        real_default(self)
        startup.prepare(self.tmp / "data", self.tmp / "none")
        self.conn = db.connect(self.tmp / "data" / "dashboard.db")
        self.addCleanup(self.conn.close)

    def test_a_household_starts_at_standard(self):
        self.assertEqual(levels.read(self.conn), levels.Choice("standard", {}))
        self.assertEqual(levels.read(self.conn, "anybody"), levels.Choice("standard", {}))

    def test_an_older_data_file_needs_no_step_and_starts_at_standard(self):
        """Nothing is saved until somebody chooses, so a file from before the levels is already right."""
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__settings WHERE key LIKE 'detail.%'").fetchone()[0], 0)
        self.conn.execute("PRAGMA query_only = 1")  # and asking saves nothing either
        self.assertEqual(levels.read(self.conn).level, "standard")

    def test_each_person_has_their_own_and_follows_the_household_until_they_choose(self):
        levels.choose_level(self.conn, None, "simple")
        self.assertEqual(levels.read(self.conn, "a").level, "simple")
        levels.choose_level(self.conn, "a", "advanced")
        self.assertEqual([levels.read(self.conn, who).level for who in ("a", "b", None)], ["advanced", "simple", "simple"])

    def test_a_switch_is_kept_only_while_it_differs_and_through_a_change_of_level(self):
        levels.set_switches(self.conn, None, {"scatter": True, "charts": True, "not_a_switch": True})
        self.assertEqual(levels.read(self.conn).switches, {"scatter": True})
        self.assertEqual(levels.choose_level(self.conn, None, "simple"), levels.Choice("simple", {"scatter": True}))
        self.assertEqual(levels.clear_switches(self.conn, None), levels.Choice("simple", {}))

    def test_what_cannot_be_read_is_standard(self):
        for saved in ("simple", {"level": "expert"}, {}, 3, {"switches": {"charts": False}}):
            settings.put(self.conn, "detail.household", saved)
            self.assertEqual(levels.read(self.conn), levels.Choice("standard", {}), saved)
        settings.put(self.conn, "detail.household", {"level": "simple", "switches": {"gone": True, "charts": "yes"}})
        self.assertEqual(levels.read(self.conn), levels.Choice("simple", {}))
        with self.assertRaises(ValueError):
            levels.choose_level(self.conn, None, "expert")


class PageTests(TempDirTestCase):
    """The made-up Smith household with every module switched on."""

    def setUp(self):
        super().setUp()
        real_default(self)
        freeze_today(self, TODAY)
        self.data = self.tmp / "smith"
        load_example.load("smith", self.data, today=TODAY)
        report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        self.conn.execute("UPDATE core__modules SET enabled = 1")
        self.conn.commit()
        backups.daily(self.data, today=TODAY)
        self.registry = records.build_registry(report.loaded)
        self.app = create_app("t", lambda: None, report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        self.pet = self.conn.execute("SELECT pet FROM pets__weigh_ins GROUP BY pet ORDER BY COUNT(*) DESC").fetchone()[0]

    def level(self, name, **switches):
        settings.put(self.conn, "detail.household", {"level": name, "switches": switches})

    def get(self, path, status=200):
        answer = self.client.get(path, base_url=BASE, headers={"Referer": f"{BASE}/to-do"})
        self.assertEqual(answer.status_code, status, path)
        return answer.get_data(as_text=True)

    def post(self, path, **data):
        return self.client.post(path, base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], **data})

    def side(self):
        return self.get("/to-do").split('<nav class="side"', 1)[1].split("</nav>", 1)[0]

    def ending(self, page):
        found = re.search(r'<p class="detail-note" id="detail-ending">(.*?)</p>', page, re.S)
        return found.group(1) if found else ""

    def pages(self):
        """One address for each kind of page a feature has."""
        return {"my_views": "/views", "charts": f"/charts/pets__weigh_ins?subject={self.pet}",
                "calendars": f"/calendar/pet_feeding__servings?subject={self.pet}", "history": "/recent",
                "months": "/outcomes", "side_by_side": "/analysis", "patterns": "/analysis/days-of-the-week",
                "scatter": "/analysis/scatter-plot", "smoothed": "/analysis/smoothed",
                "trends": "/analysis/when-it-changed", "noticed": "/analysis/noticed", "usefulness": "/settings/usefulness"}

    # ----- pages opened by their address ------------------------------------------------------------------------------

    def test_a_page_left_out_opens_by_its_address_with_a_note(self):
        self.assertEqual(set(self.pages()), {f.key for f in levels.FEATURES if f.pages})
        for level in levels.ORDER:
            self.level(level)
            for key, path in self.pages().items():
                page = self.get(path)
                noted = '<p class="detail-note" role="note">' in page
                self.assertEqual(noted, not levels.level_has(level, levels.BY_KEY[key]), f"{key} at {level}")
                if noted:
                    self.assertIn(f"Shown at {levels.NAMES[levels.BY_KEY[key].level]}. You see {levels.NAMES[level]}.", page)
                    self.assertIn('<a href="/settings/detail">Change how much you see</a>', page)

    def test_a_page_somebody_switched_off_says_so(self):
        self.level("advanced", smoothed=False)
        self.assertIn("You switched Moving averages off", self.get("/analysis/smoothed"))

    def test_the_chart_itself_is_drawn_on_its_own_page(self):
        self.level("simple")
        self.assertIn('class="chart-svg', self.get(self.pages()["charts"]))

    # ----- parts of pages ---------------------------------------------------------------------------------------------

    def test_home_at_each_level(self):
        shown = {}
        for level in levels.ORDER:
            self.level(level)
            home = main_part(self.get("/"))
            shown[level] = {name for name, words in {
                "week": 'data-card="week-glance"', "history": 'href="/recent"', "months": 'id="month-by-month"',
                "side_by_side": 'href="/analysis"', "charts": 'href="/bars/', "my_views": ">Pin to a view<",
                "noticed": 'href="/analysis/noticed"', "data_details": "Your data file is ready",
                "print_sheets": ">Print: "}.items() if words in home}
            for always in ('data-card="needs-attention"', 'data-card="things-to-do"', 'data-card="area:stock"', "Last backup"):
                self.assertIn(always, home, level)
        standard = {"print_sheets", "week", "history", "months", "side_by_side", "charts", "my_views"}
        self.assertEqual(shown, {"simple": {"print_sheets"}, "standard": standard,
                                 "advanced": standard | {"noticed", "data_details"}})

    def test_a_record_keeps_its_summary_and_its_add_buttons_at_simple(self):
        path = f"/t/pets__pets/{self.pet}"
        self.level("advanced")
        full = main_part(self.get(path))
        self.level("simple")
        page = main_part(self.get(path))
        for card in ("chart:pets__weigh_ins", "history", "timeline"):
            self.assertIn(f'data-card="{card}"', full)
            self.assertNotIn(f'data-card="{card}"', page)
        for card in ("summary", "details"):
            self.assertIn(f'data-card="{card}"', page)
        measure = re.search(r"<div data-measure>.*?</div>", full, re.S).group(0)
        self.assertIn(measure, page)  # the latest weight is still said
        self.assertIn(f'href="/t/pets__weigh_ins/new?pet={self.pet}"', page)
        self.assertIn("Charts and bars", self.ending(page))

    def test_a_list_sorts_from_standard(self):
        for level, sorts in (("simple", False), ("standard", True)):
            self.level(level)
            page = self.get("/t/stock__items")
            self.assertEqual('<a href="?sort=' in page, sorts, level)
            self.assertIn('href="/t/stock__items/new"', page)

    def test_tables_under_charts_are_folded_and_never_missing(self):
        path = self.pages()["charts"]
        for level, folded in (("standard", True), ("advanced", False)):
            self.level(level)
            page = self.get(path)
            self.assertEqual('<details class="numbers-fold"' in page, folded, level)
            self.assertIn('<table class="grid chart-table">', page)

    def test_exact_dates_show_at_advanced_or_while_in_use(self):
        path = self.pages()["charts"]
        self.assertNotIn('id="c-from"', self.get(path))
        self.assertIn('id="c-from"', self.get(path + "&from=01/01/26"))
        self.level("advanced")
        self.assertIn('id="c-from"', self.get(path))

    def test_the_scatter_plots_line_and_number_have_their_own_switch(self):
        from dashboard.web import chart_analysis, chart_scatter
        food, weight = (next(c["value"] for c in chart_analysis._choices(self.conn, self.registry) if word in c["value"])
                        for word in ("pet_feeding__servings", "pets__weigh_ins"))
        with mock.patch.object(chart_scatter, "closeness", lambda xs, ys: ("Across 40 days they move closely together (correlation 0.72).", 0.72)):
            views = [chart_scatter.scatter_view(self.conn, self.registry, food, weight, "all", TODAY, numbers=lambda on=on: on)
                     for on in (True, False)]
        self.assertIn("(correlation 0.72)", views[0]["close"])
        self.assertEqual(views[1]["close"], views[0]["close"])  # the number shows at every level (decision 0385)
        self.assertFalse(views[1]["line"])

    def test_links_between_analysis_pages_follow_the_level(self):
        for level in levels.ORDER:
            self.level(level)
            page = main_part(self.get("/analysis"))
            for key, path in self.pages().items():
                if path in ("/analysis/days-of-the-week", "/analysis/scatter-plot", "/analysis/smoothed", "/analysis/when-it-changed"):
                    self.assertEqual(f'href="{path}"' in page, levels.level_has(level, levels.BY_KEY[key]), f"{path} at {level}")

    # ----- Show everything --------------------------------------------------------------------------------------------

    def test_show_everything_brings_back_every_part_of_one_page(self):
        self.level("advanced")
        full = main_part(self.get("/"))
        self.assertEqual(self.ending(full), "")
        self.level("simple")
        page = self.get("/")
        self.assertIn("Not shown at Simple:", self.ending(page))
        self.assertIn(f'<a href="/?everything=1">{EVERYTHING}</a>', self.ending(page))
        shown = main_part(self.get("/?everything=1"))
        self.assertEqual(re.findall(r'data-card="([^"]+)"', shown), re.findall(r'data-card="([^"]+)"', full))
        self.assertIn('<a href="/">Back to Simple</a>', self.ending(shown))
        self.assertIn("Not shown at Simple:", self.ending(self.get("/")))  # that one time only

    def test_it_keeps_the_pages_own_choices(self):
        path = self.pages()["charts"]
        self.assertIn(path.replace("&", "&amp;") + "&amp;everything=1", self.ending(self.get(path)))
        shown = self.get(path + "&everything=1")
        self.assertIn('id="c-from"', shown)
        self.assertIn('<input type="hidden" name="everything" value="1">', shown)

    def test_after_a_pressed_show_it_leads_to_a_page_that_opens(self):
        self.level("simple")
        for path in ("/t/bills_insurance__commitments/1/set-aside",):
            page = self.post(path)
            if page.status_code == 200 and (end := self.ending(page.get_data(as_text=True))):
                self.get(re.search(r'href="([^"]+)">' + EVERYTHING, end).group(1))
        with self.app.test_request_context("/t/medicine_doses__doses/show", method="POST", base_url=BASE):
            from dashboard.web.settings_detail_page import _page_address
            self.assertEqual(_page_address(), "/t/medicine_doses__doses")

    # ----- the menu ---------------------------------------------------------------------------------------------------

    def test_the_menu_at_each_level(self):
        for level in levels.ORDER:
            self.level(level)
            side = self.side()
            for path in ("/views", "/review"):
                self.assertEqual(f'href="{path}"' in side, level != "simple", f"{path} at {level}")
            for path in ("/", "/to-do", "/attention", "/all-modules", "/settings", "/help", "/close", "/settings/detail"):
                self.assertIn(f'href="{path}"', side, level)
            self.assertIn(f"Detail: {levels.NAMES[level]}", side)
        self.level("simple")
        self.assertNotIn("Review", self.ending(self.get("/to-do")))  # the menu is not a part left out of a page

    # ----- safety -----------------------------------------------------------------------------------------------------

    def test_no_safety_page_or_way_to_one_is_left_out_at_any_level(self):
        off = {key: False for key in levels.BY_KEY}
        for level, switches in (("simple", {}), ("standard", {}), ("simple", off)):
            self.level(level, **switches)
            for path in levels.NEVER_HIDDEN:
                answer = self.client.get(path, base_url=BASE)
                self.assertIn(answer.status_code, (200, 302), path)
                self.assertNotIn('<p class="detail-note" role="note">', answer.get_data(as_text=True), path)
            links = self.get("/settings")
            for path in ("/settings/backups", "/settings/export", "/settings/sharing", "/settings/sensitive", "/settings/import",
                         "/settings/who-uses", "/settings/password", "/settings/sign-in", "/settings/devices", "/settings/lists",
                         "/settings/sync", "/settings/groups", "/settings/encryption", "/settings/detail",
                         "/settings/conversions"):
                self.assertIn(f'href="{path}"', links, f"{path} at {level}")  # the Settings tiles (decision 0389); Connections has its own test
            self.assertIn('id="erase_for_good"', self.get("/settings/home"))
            export = self.get("/settings/export")
            for words in ("Download redacted records", "Download detailed records", 'name="include_health"'):
                self.assertIn(words, export)
            self.assertIn("/t/people__people", self.side())

    def test_a_connection_or_something_waiting_brings_its_link_back(self):
        self.level("simple")
        self.assertNotIn('href="/settings/connections"', main_part(self.get("/settings")))
        helper = helpers.issue(self.conn, self.data, "Pantry helper", "suggest", ["stock"])[0]
        self.assertIn('href="/settings/connections"', main_part(self.get("/settings")))
        from dashboard.core import proposals
        proposals.submit(self.conn, self.registry, helper, {"request_key": "a", "why": "Invented", "entries": [
            {"table": "stock__items", "values": {"name": "Red lentils", "category": "pantry", "unit": "bags"}}]})
        self.assertIn('href="/review"', self.side())
        self.assertIn('data-card="helpers"', self.get("/"))

    def test_a_deleted_record_keeps_its_history_and_restore(self):
        self.level("simple")
        item = self.conn.execute("SELECT id FROM documents__documents ORDER BY id").fetchone()
        self.post(f"/t/documents__documents/{item[0]}/delete")
        page = self.get(f"/t/documents__documents/{item[0]}")
        self.assertIn("Restore it", page)
        self.assertIn("<h2>History</h2>", page)

    # ----- the settings page ------------------------------------------------------------------------------------------

    def test_the_settings_page_changes_the_level_and_the_switches(self):
        page = self.get("/settings/detail")
        self.assertIn("Your level is <strong>Standard</strong>", page)
        for f in levels.FEATURES:
            self.assertIn(f'value="{f.key}"', page)
            self.assertEqual(bool(re.search(rf'value="{f.key}"[^>]* checked', page)), f.level != "advanced", f.key)
        self.assertEqual(len(re.findall("primary-expected", main_part(page))), 1)
        self.assertEqual(self.post("/settings/detail/level", level="simple").status_code, 302)
        ticked = ["questions", "print_sheets", "charts"]
        self.assertEqual(self.post("/settings/detail/switches", level="simple", on=ticked).status_code, 302)
        self.assertEqual(levels.read(self.conn), levels.Choice("simple", {"charts": True}))
        self.assertIn("(you chose this)", self.get("/settings/detail"))
        self.post("/settings/detail/follow")
        self.assertEqual(levels.read(self.conn), levels.Choice("simple", {}))

    def test_a_wrong_level_or_an_old_page_changes_nothing(self):
        self.assertEqual(self.post("/settings/detail/level", level="expert").status_code, 422)
        self.level("simple")
        answer = self.post("/settings/detail/switches", level="advanced", on=["charts"])  # opened before the level changed
        self.assertEqual(answer.status_code, 422)
        self.assertEqual(levels.read(self.conn), levels.Choice("simple", {}))
        self.assertEqual(self.client.post("/settings/detail/level", base_url=BASE, data={"level": "advanced"}).status_code, 400)


class PersonTests(OwnersTestCase):
    def setUp(self):
        super().setUp()
        real_default(self)

    def test_each_person_signed_in_sees_their_own_level(self):
        self.press(self.leo, "/settings/detail/level", level="simple")
        self.press(self.ines, "/settings/detail/level", level="advanced")
        for uid, name in ((self.rosa, "Standard"), (self.leo, "Simple"), (self.ines, "Advanced")):
            page = self.see(uid, "/to-do")
            self.assertIn(f"Detail: {name}", page)
        self.assertIn("This is only for you, ", self.see(self.leo, "/settings/detail"))
        self.assertEqual(levels.read(self.conn).level, "standard")  # the household's own is untouched

    def test_nobody_signed_in_is_told_no_choice(self):
        levels.choose_level(self.conn, None, "simple")
        self.assertIn("Detail: Standard", self.browser().get("/sign-in", base_url="http://127.0.0.1:%d" % self.app.config["PORT"])
                      .get_data(as_text=True))
        self.assertTrue(sign_in.is_on(self.data))


if __name__ == "__main__":
    unittest.main()
