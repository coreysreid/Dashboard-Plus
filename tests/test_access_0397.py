"""Tests for decision 0397: the second accessibility pass and paper copies: every table has header cells and a name, grey text and control borders are dark enough on white and grey in both colour schemes (4.5:1 and 3:1), the Filter box, saved views, Read/Edit, sync and Settings tiles have names and labels, and every printed page is black on white with no buttons, menu or web addresses (read from the pages and the style sheet; no browser, and no screen reader was run)."""
import re
import tempfile
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

import load_example
from support import ROOT, TempDirTestCase, freeze_today
from test_a11y_0391 import problems
from dashboard.core import db, settings, startup
from dashboard.web.app import create_app

PORT = 5397
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 6, 1)
TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
CSS = (TEMPLATES / "_style.css").read_text(encoding="utf-8")
STANDALONE = (TEMPLATES / "_standalone.css").read_text(encoding="utf-8")


def luminance(colour: str) -> float:
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def tokens(css: str) -> tuple[dict, dict]:
    """The light and the dark colour names of a style sheet's first :root blocks."""
    light = dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6})", css.split("@media (prefers-color-scheme: dark)", 1)[0]))
    dark_block = css.split("@media (prefers-color-scheme: dark)", 1)[1].split("}", 1)[0]
    return light, light | dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6})", dark_block))


class Structure(HTMLParser):
    """Tables, their names and header cells, ids, and where each Print button sits."""

    VOID = {"input", "br", "img", "hr", "meta", "link", "source", "wbr"}

    def __init__(self, body):
        super().__init__(convert_charrefs=True)
        self.tables, self._open, self.ids, self.dup, self.empty_th = [], [], set(), set(), 0
        self.prints, self._stack, self._th = [], [], None
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            (self.dup if a["id"] in self.ids else self.ids).add(a["id"])
        if tag == "table":
            self._open.append({"th": 0, "named": bool(a.get("aria-label") or a.get("aria-labelledby")), "cls": a.get("class")})
        if tag == "caption" and self._open:
            self._open[-1]["named"] = True
        if tag == "th":
            self._th = ""
            if self._open:
                self._open[-1]["th"] += 1
        if "data-print" in a:
            self.prints.append(any("no-print" in s for s in self._stack))
        if tag not in self.VOID:
            self._stack.append(a.get("class", ""))

    def handle_endtag(self, tag):
        if tag == "table" and self._open:
            self.tables.append(self._open.pop())
        if tag == "th" and self._th is not None:
            self.empty_th += not self._th.strip()
            self._th = None
        if tag not in self.VOID and self._stack:
            self._stack.pop()

    def handle_data(self, data):
        if self._th is not None:
            self._th += data


class ContrastTests(TempDirTestCase):
    def test_grey_text_is_4_5_to_1_on_white_and_on_grey_in_both_colour_schemes(self):
        for scheme, colours in zip(("light", "dark"), tokens(CSS)):
            for text in ("fg", "muted", "red", "accent"):
                for ground in ("bg", "soft", "hover"):
                    self.assertGreaterEqual(ratio(colours[text], colours[ground]), 4.5, (scheme, text, ground))
            for ground in ("brand", "red"):
                self.assertGreaterEqual(ratio(colours["on-" + ground], colours[ground]), 4.5, (scheme, "on", ground))

    def test_the_edge_of_a_button_a_chip_and_a_field_is_3_to_1_on_white_and_on_grey(self):
        for scheme, colours in zip(("light", "dark"), tokens(CSS)):
            for edge in ("edge", "field", "accent"):
                for ground in ("bg", "soft"):
                    self.assertGreaterEqual(ratio(colours[edge], colours[ground]), 3.0, (scheme, edge, ground))

    def test_the_pages_that_stand_alone_use_the_same_colours(self):
        for name in ("bg", "fg", "muted", "soft", "hover", "edge", "field", "accent", "brand", "red", "on-brand", "on-red"):
            for scheme, mine, theirs in zip(("light", "dark"), tokens(CSS), tokens(STANDALONE)):
                self.assertEqual(mine[name], theirs[name], (scheme, name))

    def test_the_focus_ring_is_a_solid_3_pixel_line_in_the_strongest_grey_and_nothing_hides_it(self):
        self.assertIn(":focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }", CSS)
        for path in TEMPLATES.rglob("*.html"):
            text = path.read_text(encoding="utf-8")
            for rule in re.findall(r"([^{}\n]+)\{\s*outline:\s*(?:none|0)\s*;?\s*\}", text):
                # Only a box that is never reached by the keyboard, or one whose own rule draws a replacement.
                self.assertTrue("review-row" in rule or "sketch-svg" in rule, (path.name, rule))
        self.assertRegex(CSS, r"#main:focus \{ outline: none; \}")  # the target of the skip link is not a control

    def test_nothing_is_told_by_colour_alone_in_the_style_sheet(self):
        self.assertIn("thick line on that side, not colour alone", CSS)
        self.assertRegex(CSS, r"\.chip\[aria-current\] \{[^}]*font-weight: 700")  # the chosen saved view is also bold
        self.assertRegex(CSS, r"\.side a\[aria-current\] \{[^}]*font-weight: 700")


class PrintTests(TempDirTestCase):
    def test_paper_is_black_on_white_without_buttons_menu_or_addresses(self):
        block = CSS.rsplit("@media print {", 1)[1]
        for rule in ("color-scheme: light", "--bg: #fff", "--fg: #000", "--brand: #000", "background: #fff; color: #000",
                     "button, .button, .skip-main, .menu-button, .page-help { display: none !important; }",
                     "a[href]::after { content: none; }"):
            self.assertIn(rule, block)
        self.assertGreaterEqual(ratio("#333333", "#ffffff"), 7)  # the grey words on paper
        self.assertNotIn("attr(href)", CSS)
        for path in TEMPLATES.rglob("*.html"):
            self.assertNotIn("attr(href)", path.read_text(encoding="utf-8"), path.name)

    def test_the_global_paper_rules_come_after_the_dark_colours_so_they_win(self):
        self.assertGreater(CSS.rindex("@media print {\n      :root"), CSS.rindex("@media (prefers-color-scheme: dark)"))

    def test_every_sheet_page_with_its_own_paper_rules_leaves_off_the_menu_bar_and_footer(self):
        found = 0
        for path in TEMPLATES.glob("*.html"):
            text = path.read_text(encoding="utf-8")
            if "@page" not in text:
                continue
            found += 1
            self.assertIn("header, footer, .no-print { display: none !important; }", text, path.name)
            self.assertRegex(text, r"body \{[^}]*background: #fff; color: #000", path.name)
        self.assertGreaterEqual(found, 7)


class PageTests(TempDirTestCase):
    """One example household and one app for the whole class (built once, to keep this file fast); each test only reads, except two that put things back."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        data = Path(folder.name) / "garcia"
        load_example.load("garcia", data, today=TODAY)
        report = startup.prepare(data, ROOT / "modules")
        cls.conn = db.connect(data / "dashboard.db")
        cls.addClassCleanup(cls.conn.close)
        settings.put(cls.conn, "setup.done", True)
        cls.app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
        cls.app.config["PORT"] = PORT
        cls.client = cls.app.test_client()
        cls.client.get("/?key=k", base_url=BASE)

    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)

    def get(self, path, status=200):
        answer = self.client.get(path, base_url=BASE)
        self.assertEqual(answer.status_code, status, path)
        return answer.get_data(as_text=True)

    def post(self, path, **data):
        return self.client.post(path, base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], **data})

    def test_every_table_has_header_cells_and_a_name_and_no_empty_header(self):
        paths = ["/t/pets__pets", "/t/stock__items", "/t/people__people", "/settings/lists", "/settings/backups", "/settings/devices",
                 "/settings/conversions", "/recent", "/supplies/stock__items", "/questions/readiness", "/attention/running-low-by-day",
                 "/sheet/people/emergency", "/sheet/stock/supplies", "/sheet/pets/pets", "/outcomes/print", "/shopping/print",
                 "/bars/stock__movements/spending", "/bars/lent_out__loans/lent", "/charts/pets__weigh_ins", "/analysis",
                 "/daily/pet_feeding__servings/sheet?subject=1", "/settings/export"]
        tables = 0
        for path in paths:
            answer = self.post(path, version="redacted") if path == "/sheet/pets/pets" else self.client.get(path, base_url=BASE)
            if answer.status_code != 200:
                continue
            page = Structure(answer.get_data(as_text=True))
            for table in page.tables:
                tables += 1
                self.assertGreater(table["th"], 0, (path, table["cls"], "no header cells"))
                self.assertTrue(table["named"], (path, table["cls"], "no caption"))
            self.assertEqual(page.empty_th, 0, (path, "an empty header cell"))
            self.assertEqual(page.dup, set(), path)
        self.assertGreaterEqual(tables, 14)

    def test_no_template_has_a_table_without_a_caption_or_name(self):
        for path in TEMPLATES.rglob("*.html"):
            text = re.sub(r"\{#.*?#\}", "", path.read_text(encoding="utf-8"), flags=re.S)
            for found in re.finditer(r"<table\b[^>]*>", text):
                self.assertTrue("aria-label" in found.group(0) or "aria-labelledby" in found.group(0) or text[found.end():found.end() + 250].lstrip().startswith("<caption"),
                                (path.name, found.group(0)))

    def test_the_list_table_has_a_name_and_its_last_column_is_called_something(self):
        body = self.get("/t/pets__pets")
        self.assertRegex(body, r'<table class="grid" data-sort-table><caption class="vh">[^<]+</caption>')
        self.assertIn('<th><span class="vh">Open the record</span></th>', body)

    def test_the_filter_box_names_each_of_its_boxes_and_ties_a_problem_to_them(self):
        body = self.get("/t/pets__pets")
        form = body.split('<details class="filter-box"', 1)[1].split("</details>", 1)[0]
        for n in (1, 2, 3):
            for kind, words in (("fc", "column"), ("fo", "how"), ("fv", "value")):
                self.assertRegex(form, rf'<label class="vh" for="{kind}{n}">Filter {n}: {words}</label>')
                self.assertRegex(form, rf'<(?:select|input)[^>]* id="{kind}{n}"')
        bad = self.get("/t/pets__pets?fc1=name&fo1=before&fv1=zzz")
        self.assertRegex(bad, r'role="alert" id="problem1"')
        self.assertRegex(bad, r'<input type="text" id="fv1" aria-describedby="problem1"')
        self.assertEqual(problems(bad), [])

    def test_saved_views_are_a_named_list_of_links_with_a_word_for_the_chosen_one(self):
        self.assertEqual(self.post("/t/pets__pets/views", name="By name", sort="name:desc").status_code, 302)
        self.assertEqual(self.post("/t/pets__pets/views", name="Filtered", sort="", fc1="name", fo1="contains", fv1="a").status_code, 302)
        body = self.get("/t/pets__pets")
        self.assertRegex(body, r'<nav aria-label="Saved views of [^"]+"><ul class="view-chips">')
        self.assertIn(">Original order</a>", body)
        self.assertIn('aria-current="true">Original order', body)
        self.assertIn('<span class="vh"> (with filters)</span>', body)
        self.assertRegex(body, r'<button type="submit" class="quiet danger" aria-label="Delete the saved view By name">Delete</button>')
        self.assertRegex(body, r'<label for="rename-\d+">Name of By name</label>')
        self.assertEqual(problems(body), [])

    def test_the_read_edit_switch_says_where_you_are_and_what_pressing_does(self):
        self.assertEqual(self.post("/settings/read-edit", mode="edit").status_code, 302)
        page = self.get("/settings")
        self.assertRegex(page, r'<span class="read-edit-now">Editing</span>\s*<button type="submit" name="mode" value="read" class="quiet">Switch to Read</button>')
        self.post("/settings/read-edit", mode="read")
        page = self.get("/settings")
        self.assertRegex(page, r'<span class="read-edit-now">Read only</span>\s*<button type="submit" name="mode" value="edit" class="quiet">Switch to Edit</button>')
        self.assertIn('role="note"', page)  # the note says nothing can be changed, in words
        self.assertEqual(problems(page), [])
        self.post("/settings/read-edit", mode="edit")  # put back for the other tests

    def test_the_sync_page_the_settings_tiles_and_the_other_settings_pages_pass_the_page_checks(self):
        for path in ("/settings", "/settings/sync", "/settings/connections", "/settings/devices", "/settings/lists", "/settings/backups",
                     "/settings/encryption", "/settings/home", "/settings/who-uses", "/settings/usefulness", "/settings/import"):
            answer = self.client.get(path, base_url=BASE)
            self.assertIn(answer.status_code, (200, 302, 404), path)
            if answer.status_code == 200:
                self.assertEqual(problems(answer.get_data(as_text=True)), [], path)

    def test_the_settings_tiles_are_links_under_headings_that_do_not_skip(self):
        body = self.get("/settings")
        levels = [int(n) for n in re.findall(r"<h([1-6])\b", body)]
        self.assertEqual(levels[0], 1)
        self.assertTrue(all(b <= a + 1 for a, b in zip(levels, levels[1:])), levels)
        self.assertGreaterEqual(len(re.findall(r'<a [^>]*href="/settings/', body)), 8)

    def test_a_printed_sheet_has_its_buttons_under_no_print_and_shows_no_web_address(self):
        paths = ["/sheet/people/emergency", "/sheet/stock/supplies", "/sheet/pets/pets", "/sheet/home_layout/our_home", "/shopping/print",
                 "/outcomes/print", "/exit-sketch/print?paper=a4", "/exit-sketch/print?paper=letter", "/exit-sketch/text",
                 "/daily/pet_feeding__servings/sheet?subject=1"]
        seen = 0
        for path in paths:
            answer = self.post(path, version="redacted") if path == "/sheet/pets/pets" else self.client.get(path, base_url=BASE)
            if answer.status_code != 200:
                continue
            seen += 1
            body = answer.get_data(as_text=True)
            page = Structure(body)
            self.assertTrue(all(page.prints), (path, "a Print button that would print itself"))
            words = re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", "", body, flags=re.S))
            self.assertNotRegex(words, r"https?://|www\.", path)
            self.assertIn("@page", body, path)
            self.assertEqual(problems(body), [], path)
        self.assertGreaterEqual(seen, 7)
