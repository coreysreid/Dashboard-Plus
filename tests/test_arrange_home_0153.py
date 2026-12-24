"""Tests for Arrange Home (decision 0153): Home as one list of cards with stable keys, move, hide, show, width, reset, cards that come and go, the session check and plain forms."""
import re
import sqlite3
import unittest

from support import ROOT, main_part
from test_bar_charts import BASE, BarsTestCase
from dashboard.core import db, migrations, page_layouts, settings
from dashboard.web.home import home_cards

TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
HOME = page_layouts.HOME


def keys(page: str) -> list[str]:
    """The cards shown on Home, in page order."""
    return re.findall(r'data-card="([^"]+)"', page)


def table(name, count=0, empty="Add your first one"):
    return {"name": name, "title": name.title(), "count": count, "empty": empty}


class HomeCardKeysTests(unittest.TestCase):
    """The keys say what a card is, never what it says today."""

    def cards(self, **changes):
        given = {"tables": [], "suggestions": 0, "asked": [], "to_do": None, "daily_cards": [], "my_home": None,
                 "attention": None, "groups": []}
        given.update(changes)
        return [c["key"] for c in home_cards(**given)]

    def test_each_card_has_a_key_that_names_what_it_is(self):
        attention = {"low": [1], "expiring": [], "gaps": [], "supplies": [type("S", (), {"table": "stock__water",
                                                                                        "label": "drinking water"})]}
        found = self.cards(tables=[table("pets__pets")], suggestions=2, asked=["a question"],
                           to_do={"today": 1, "week": 2}, daily_cards=[{"table": "pet_feeding__servings",
                                                                        "title": "Food put out today"}],
                           my_home={"rooms": 0}, attention=attention,
                           groups=[{"name": "people", "title": "People"}, {"name": "pets", "title": "Pets"}])
        self.assertEqual(found, ["start-here", "helpers", "questions", "things-to-do", "daily:pet_feeding__servings",
                                 "my-home", "supplies:stock__water", "needs-attention", "area:people", "area:pets"])

    def test_keys_stay_the_same_as_the_data_changes(self):
        first = self.cards(tables=[table("pets__pets"), table("people__people")], suggestions=1,
                           to_do={"today": 0, "week": 0}, groups=[{"name": "pets", "title": "Pets"}])
        later = self.cards(tables=[table("pets__pets", count=3), table("people__people")], suggestions=7,
                           to_do={"today": 4, "week": 9}, groups=[{"name": "pets", "title": "Our animals"}])
        self.assertEqual(first, later)  # Start here offers another list, the counts and a title changed

    def test_a_card_with_nothing_to_say_is_left_out(self):
        self.assertEqual(self.cards(tables=[table("pets__pets", count=1)],
                                    attention={"low": [], "expiring": [], "gaps": [], "supplies": []}), [])


class ComeAndGoTests(unittest.TestCase):
    """A card that is sometimes not there keeps its saved place; a new card appears in its default place."""
    ALL = [("questions", 1), ("things-to-do", 1), ("needs-attention", 1), ("area:people", 1), ("area:pets", 1)]

    def setUp(self):
        self.conn = sqlite3.connect(":memory:", isolation_level=None)
        self.addCleanup(self.conn.close)
        self.conn.row_factory = sqlite3.Row
        for migration in migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER):
            for statement in db.split_statements(migration.sql):
                self.conn.execute(statement)

    def order(self, defaults):
        return [c["key"] for c in page_layouts.arrange(defaults, page_layouts.saved(self.conn, HOME))
                if not c["hidden"]]

    def without(self, key):
        return [d for d in self.ALL if d[0] != key]

    def test_an_empty_needs_attention_comes_back_where_it_was_after_other_moves(self):
        page_layouts.change(self.conn, HOME, self.ALL, "needs-attention", move="earlier")
        page_layouts.change(self.conn, HOME, self.ALL, "needs-attention", move="earlier")
        self.assertEqual(self.order(self.ALL)[0], "needs-attention")
        quiet = self.without("needs-attention")  # nothing needs attention today
        page_layouts.change(self.conn, HOME, quiet, "area:pets", move="earlier")
        page_layouts.change(self.conn, HOME, quiet, "area:pets", move="earlier")
        self.assertEqual(self.order(quiet), ["questions", "area:pets", "things-to-do", "area:people"])
        self.assertEqual(self.order(self.ALL), ["needs-attention", "questions", "area:pets", "things-to-do",
                                                "area:people"])

    def test_a_switched_off_area_keeps_its_place_and_its_width(self):
        page_layouts.change(self.conn, HOME, self.ALL, "area:pets", width=3)
        page_layouts.change(self.conn, HOME, self.ALL, "area:pets", move="earlier")
        off = self.without("area:pets")
        page_layouts.change(self.conn, HOME, off, "questions", move="later")
        self.assertEqual(self.order(off), ["things-to-do", "questions", "needs-attention", "area:people"])
        back = {c["key"]: c for c in page_layouts.arrange(self.ALL, page_layouts.saved(self.conn, HOME))}
        self.assertEqual(self.order(self.ALL), ["things-to-do", "questions", "needs-attention", "area:pets",
                                                "area:people"])
        self.assertEqual(back["area:pets"]["width"], 3)

    def test_a_press_for_a_card_that_is_not_there_now_is_refused(self):
        with self.assertRaises(page_layouts.LayoutError):
            page_layouts.change(self.conn, HOME, self.without("needs-attention"), "needs-attention", hidden=True)

    def test_a_new_card_appears_in_its_default_place(self):
        page_layouts.change(self.conn, HOME, self.ALL, "area:pets", move="earlier")
        with_helpers = [("helpers", 1)] + self.ALL[:2] + [("daily:x", 1)] + self.ALL[2:]
        self.assertEqual(self.order(with_helpers), ["helpers", "questions", "things-to-do", "daily:x",
                                                    "needs-attention", "area:pets", "area:people"])


class ArrangeHomePagesTests(BarsTestCase):
    MODULES = ("people", "stock", "pets", "pet_feeding", "routines")

    def setUp(self):
        super().setUp()
        self.web = self.client()

    def press(self, card, status=302, **form):
        data = {"_csrf": self.web.csrf, "card": card, **form}
        reply = self.web.post("/arrange-home", base_url=BASE, data=data)
        self.assertEqual(reply.status_code, status, reply.get_data(as_text=True)[:300])
        return reply

    def arranging(self):
        return self.page("/?mode=arrange", self.web)

    def test_home_is_one_list_of_cards_in_todays_order(self):
        page = self.page("/", self.web)
        self.assertEqual(keys(page), ["start-here", "things-to-do", "daily:pet_feeding__servings", "my-home",
                                      "supplies:stock__items", "needs-attention", "area:people", "area:stock",
                                      "area:pets", "area:pet_feeding", "area:routines"])
        self.assertEqual(page.count('<div class="cards home-cards" id="home-cards">'), 1)  # one grid, not three
        for old in ('class="areas"', 'class="tables"', "home-top"):
            self.assertNotIn(old, page)
        for card in re.findall(r'<section class="card[^"]*" id="([^"]+)" data-card="[^"]+" aria-label', page):
            self.assertIn(f'id="{card}"', page)  # each card is a section with a name
        self.assertIn('<h2 id="area-pets" class="area-name">', page)
        self.assertIn('<span>Pets</span></h2>', page)  # the ids other pages and checks look for stay
        self.assertIn('id="to-do"', page)
        self.assertIn('id="my-home"', page)

    def test_home_offers_arrange_and_arrange_mode_has_plain_forms_on_every_card(self):
        page = self.page("/", self.web)
        self.assertIn('<a class="button quiet" href="/?mode=arrange" id="arrange-home">Arrange Home</a>', page)
        self.assertNotIn('class="arrange-tools"', page)
        arranging = self.arranging()
        shown = keys(arranging)
        forms = re.findall(r'<form method="post" action="/arrange-home" class="arrange-tools"[^>]*>(.*?)</form>',
                           arranging, re.S)
        self.assertEqual(len(forms), len(shown))
        for form in forms:  # a plain form with the session check: it works without the page's scripts
            self.assertIn(f'name="_csrf" value="{self.web.csrf}"', form)
            self.assertIn('name="do" value="hide"', form)
            self.assertEqual(len(re.findall(r'name="width" value="[123]"', form)), 3)
        self.assertNotIn('value="earlier"', forms[0])
        self.assertIn('aria-label="Move Start here later"', forms[0])
        self.assertNotIn('value="later"', forms[-1])
        self.assertIn('aria-pressed="true" aria-label="Needs attention 1 column wide"', arranging)
        self.assertIn('<a class="button" href="/" id="arrange-done">Done</a>', arranging)
        self.assertNotIn('id="arrange-reset"', arranging)
        self.assertIn("Nothing is hidden.", arranging)
        self.assertNotIn("<script>", arranging)
        self.assertNotIn('id="arrange-home"', arranging)

    def test_move_hide_show_width_and_reset_through_the_page(self):
        before = keys(self.page("/", self.web))
        reply = self.press("needs-attention", do="earlier")
        self.assertTrue(reply.headers["Location"].endswith("/?mode=arrange#needs-attention"))
        after = keys(self.page("/", self.web))
        self.assertEqual(after.index("needs-attention"), before.index("needs-attention") - 1)
        self.press("area:pets", width="3")
        self.assertIn('class="card span-3 area" id="home-area-pets"', self.page("/", self.web))
        self.press("area:pets", width="1")
        self.assertIn('class="card area" id="home-area-pets"', self.page("/", self.web))
        self.press("start-here", do="hide")
        page = self.page("/", self.web)
        self.assertNotIn('data-card="start-here"', page)
        arranging = self.arranging()
        self.assertIn('<li data-hidden-card="start-here"><span>Start here</span>', arranging)
        self.assertIn('id="arrange-reset"', arranging)
        self.press("start-here", do="show")
        self.assertIn('data-card="start-here"', self.page("/", self.web))
        reset = self.web.post("/arrange-home/reset", base_url=BASE, data={"_csrf": self.web.csrf})
        self.assertEqual(reset.status_code, 302)
        self.assertTrue(reset.headers["Location"].endswith("/?mode=arrange&reset=1#arrange-bar"))
        self.assertIn("Put back as it was.", self.page("/?mode=arrange&reset=1", self.web))
        self.assertEqual(keys(self.page("/", self.web)), before)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__page_layouts").fetchone()[0], 0)
        lines = page_layouts.history(self.conn, HOME)
        self.assertEqual(lines[0]["action"], "page_layout_reset")

    def test_the_page_is_written_in_the_arranged_order_so_tab_and_screen_readers_follow_it(self):
        self.press("area:routines", do="earlier")
        page = main_part(self.page("/", self.web))
        self.assertLess(page.index('id="area-routines"'), page.index('id="area-pet_feeding"'))
        self.assertLess(page.index('href="/t/routines__'), page.index('href="/t/pet_feeding__'))

    def test_a_switched_off_area_keeps_its_place_and_comes_back_there(self):
        for _ in range(8):
            self.press("area:pets", do="earlier")
        self.assertEqual(keys(self.page("/", self.web))[0], "area:pets")
        settings.set_module_enabled(self.conn, "pets", False)  # Pet feeding needs Pets, so it goes too
        off = keys(self.page("/", self.web))
        self.assertNotIn("area:pets", off)
        self.assertNotIn("daily:pet_feeding__servings", off)
        self.press("area:pets", do="later")  # a card that is not on Home now: nothing changes
        self.press("area:stock", do="earlier")
        settings.set_module_enabled(self.conn, "pets", True)
        back = keys(self.page("/", self.web))
        self.assertEqual(back[0], "area:pets")
        self.assertIn("daily:pet_feeding__servings", back)
        self.assertLess(back.index("area:stock"), back.index("area:people"))

    def test_a_card_that_appears_later_takes_its_default_place(self):
        settings.set_module_enabled(self.conn, "pets", False)  # off before Home was ever arranged
        self.press("area:routines", do="earlier")
        self.press("area:routines", do="earlier")
        settings.set_module_enabled(self.conn, "pets", True)
        shown = keys(self.page("/", self.web))
        self.assertEqual(shown[shown.index("things-to-do") + 1], "daily:pet_feeding__servings")
        self.assertEqual(shown[-5:], ["area:routines", "area:people", "area:stock", "area:pets", "area:pet_feeding"])

    def test_hiding_needs_attention_warns_and_keeps_it_one_link_away(self):
        self.press("needs-attention", do="hide")
        self.assertIn("<strong>Needs attention is hidden.</strong>", self.arranging())
        page = self.page("/", self.web)
        self.assertNotIn('data-card="needs-attention"', page)
        hint = page[page.index('id="attention-hidden"'):]
        self.assertIn('<a href="/attention">See what needs attention</a>', hint)
        self.assertIn('<a href="/?mode=arrange">Arrange Home</a>', hint)
        # near the top, before the first card, so a phone does not scroll past every card to find it (0159)
        self.assertLess(page.index('id="attention-hidden"'), page.index('id="home-cards"'))

    def test_a_hidden_card_is_listed_by_its_title_only(self):
        self.press("needs-attention", do="hide")
        arranging = self.arranging()
        hidden = arranging[arranging.index('id="arrange-hidden"'):]
        self.assertIn("<span>Needs attention</span>", hidden)
        self.assertNotIn("running low", hidden)

    def test_an_unknown_card_is_ignored_and_a_choice_not_offered_is_refused(self):
        reply = self.press("area:not_a_module", do="hide")
        self.assertTrue(reply.headers["Location"].endswith("#arrange-hidden"))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__page_layouts").fetchone()[0], 0)
        self.press("needs-attention", status=400, do="sideways")
        self.press("needs-attention", status=400, width="4")
        self.press("needs-attention", status=400)

    def test_a_press_without_the_session_check_is_refused_and_changes_nothing(self):
        for path in ("/arrange-home", "/arrange-home/reset"):
            reply = self.web.post(path, base_url=BASE, data={"card": "needs-attention", "do": "hide"})
            self.assertEqual(reply.status_code, 400)
            wrong = self.web.post(path, base_url=BASE, data={"_csrf": "not-the-token", "card": "needs-attention",
                                                              "do": "hide"})
            self.assertEqual(wrong.status_code, 400)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__page_layouts").fetchone()[0], 0)

    def test_home_and_record_pages_keep_separate_layouts(self):
        self.press("needs-attention", do="earlier")
        self.assertEqual({r[0] for r in self.conn.execute("SELECT page_kind FROM core__page_layouts")}, {"home"})
        record = keys(self.page(f"/t/pets__pets/{self.rex}", self.web))
        self.assertEqual(record[0], "summary")

    def test_the_grid_uses_the_full_width_and_one_column_on_a_phone(self):
        base = (TEMPLATES / "_style.css").read_text(encoding="utf-8")
        self.assertIn("body.wide { --wide: 160rem; }", base)
        self.assertIn("grid-template-columns: repeat(auto-fill, minmax(min(100%, 22rem), 1fr))", base)
        self.assertIn(".home-tools", base[base.index("@media print"):])
        home = (TEMPLATES / "home.html").read_text(encoding="utf-8")
        self.assertIn('{% block body_class %} class="wide"{% endblock %}', home)
