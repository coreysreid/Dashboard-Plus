"""Tests for the third check before desktop 2.0 (decision 0396), made by using the program in a real browser: no link anywhere from Home or Help is dead, a chart on a record's page goes to its table, Read offers no Mark done, a filtered list shows its rows first, the web library's words never reach a person, and the page works with scripts off and at Largest."""
import re
import unittest
from datetime import date
from html import unescape
from urllib.parse import unquote, urlsplit

import load_example
from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, detail_levels, read_mode, settings, startup
from dashboard.web import read_edit_page
from dashboard.web.app import create_app
from werkzeug.exceptions import HTTPException

PORT = 5396
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 1)
TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
CSS = (TEMPLATES / "_style.css").read_text(encoding="utf-8")
HREF = re.compile(r'<a\b[^>]*?\shref="([^"]*)"')


class SmithCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        self.data = self.tmp / "smith"
        load_example.load("smith", self.data, today=TODAY)
        report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        detail_levels.choose_level(self.conn, None, "advanced")
        self.app = create_app("t", lambda: None, report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def page(self, path, status=200):
        response = self.client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, status, path)
        return response.get_data(as_text=True)


class LinkTests(SmithCase):
    def test_every_link_from_home_and_help_leads_somewhere(self):
        """Each kind of page is opened once (one per route, and per list), and every link on it has to be an address the
        program answers. A link to a place on the same page has to have that place."""
        routes = self.app.url_map.bind("127.0.0.1")
        waiting, opened, dead = ["/", "/help"], set(), []
        while waiting:
            path = waiting.pop(0)
            response = self.client.get(path, base_url=BASE)
            if response.status_code != 200:
                if response.status_code >= 400:
                    dead.append(f"{path} answered {response.status_code}")
                continue
            if response.mimetype != "text/html":
                continue
            page = response.get_data(as_text=True)
            ids = set(re.findall(r'\sid="([^"]+)"', page))
            here = urlsplit(path)
            for href in {unescape(h) for h in HREF.findall(page)}:
                to = urlsplit(href)
                if to.scheme or to.netloc:
                    continue
                if not to.path and not to.query:
                    if to.fragment and to.fragment not in ids:
                        dead.append(f"{path} links to #{to.fragment}, which is not on it")
                    continue
                address = to.path or here.path
                try:
                    endpoint, values = routes.match(unquote(address))
                except HTTPException:
                    dead.append(f"{path} links to {href}")
                    continue
                kind = (endpoint, values.get("table") or values.get("name") or values.get("topic"))
                if kind not in opened:
                    opened.add(kind)
                    waiting.append(address + (f"?{to.query}" if to.query else ""))
        self.assertEqual(dead, [])
        self.assertGreater(len(opened), 100, "the walk reached too few pages to mean anything")

    def test_a_column_on_a_records_page_goes_to_its_row_on_the_charts_own_page(self):
        pet = self.conn.execute("SELECT id FROM pets__pets WHERE name = 'Whiskers'").fetchone()[0]
        car = self.conn.execute("SELECT id FROM vehicles__vehicles WHERE name = 'Family car'").fetchone()[0]
        for path, start in ((f"/t/pets__pets/{pet}", "/compare/"), (f"/t/vehicles__vehicles/{car}", "/compare-months/")):
            with self.subTest(path=path):
                links = [unescape(h) for h in HREF.findall(self.page(path)) if "-row-" in h and h.startswith(start)]
                self.assertTrue(links)
                address, _, row = links[0].partition("#")
                self.assertIn(f'<tr id="{row}"', self.page(address))

    def test_move_money_from_this_account_opens_the_form_for_that_account(self):
        account = self.conn.execute("SELECT id FROM money__accounts").fetchone()[0]
        page = self.page(f"/ledger/money/account/{account}")
        self.assertIn(f'href="/t/money__transfers/new?from_account={account}">Move money from this account', page)


class ReadTests(SmithCase):
    def test_read_offers_nothing_that_opens_an_empty_page(self):
        read_mode.choose(self.conn, None, read_mode.READ)
        self.conn.commit()
        week = self.page("/to-do/week") + self.page("/t/stock__items") + self.page("/t/pets__weigh_ins")
        for start in ('href="/receipt"', 'href="/bring-in/'):
            self.assertNotIn(start, week)
        self.assertNotRegex(week, r'href="/t/[a-z_]+/\d+/do/')
        self.assertIn('title="Switch to Edit to do this">Bring in a receipt</span>', week)

    def test_which_addresses_count_as_a_change(self):
        for address in ("/t/routines__routines/1/do/done?back=/to-do", "/t/medical__kits/1/do/check", "/receipt",
                        "/bring-in/pets__weigh_ins"):
            self.assertRegex(address, read_edit_page.CHANGE_ADDRESS)
        for address in ("/to-do", "/shopping", "/t/documents__documents/2", "/help/bring-in-earlier-entries"):
            self.assertNotRegex(address, read_edit_page.CHANGE_ADDRESS)


class ListTests(SmithCase):
    def test_a_filter_in_use_folds_its_boxes_so_the_rows_come_first(self):
        box = re.compile(r'<details class="filter-box"( open)?>')
        asked = "/t/stock__items?fc1=category&fo1=is&fv1="
        self.assertIsNone(box.search(self.page(asked + "pantry"))[1])
        self.assertTrue(box.search(self.page(asked + "zzz"))[1], "nothing to show, so the boxes stay open to change")
        self.assertTrue(box.search(self.page("/t/stock__items?fc1=quantity&fo1=after&fv1=lots"))[1])

    def test_who_a_saved_view_is_for_is_said_once_and_plainly(self):
        page = self.page("/t/stock__items?sort=name")
        self.assertIn("Everyone here can use it.", page)
        self.assertNotIn("for you only", page)


class RefusedWordsTests(SmithCase):
    def test_the_web_librarys_words_are_never_shown(self):
        page = self.page("/t/stock__items/views", 405)  # the address bar after a form that was refused
        self.assertIn("It is where a form was sent. Nothing was changed.", page)
        self.assertNotIn("requested URL", page)


class LookTests(unittest.TestCase):
    def test_with_scripts_off_the_menu_is_open_at_every_text_size(self):
        base = (TEMPLATES / "base.html").read_text(encoding="utf-8")
        noscript = re.search(r"<noscript><style>(.*?)</style></noscript>", base)[1]
        self.assertIn(".frame > .side { display: block !important; }", noscript)
        self.assertRegex(noscript, r"\.menu-button[^{]*\{ display: none !important; \}")
        self.assertIn("@media screen", noscript, "the menu is never printed")

    def test_forms_and_tables_have_room_at_largest(self):
        self.assertRegex(CSS, r"form\.record \{ display: grid; grid-template-columns: minmax\(0, 1fr\);")
        self.assertIn("input:not([type])", CSS, "a box with no type is styled like every other")
        for size, width in (("larger", 50), ("largest", 60)):
            self.assertRegex(CSS, rf'@media screen and \(max-width: {width}rem\) \{{\s+html\[data-text="{size}"\] \.chart-table thead')
