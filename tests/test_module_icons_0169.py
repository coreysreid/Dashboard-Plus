"""Tests for decision 0169: each area's outline beside its name on Home, one per shipped module or deliberately none, hidden from screen readers, under the same Content-Security-Policy."""
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from support import ROOT
from dashboard.web import module_icons
from dashboard.web.module_icons import WITHOUT_ICON, icon_names, module_icon

SHIPPED = {p.name for p in (ROOT / "modules").iterdir() if (p / "module.toml").is_file()}
EXAMPLES = {p.name for p in (ROOT / "examples").iterdir() if (p / "module.toml").is_file()}


class EveryModuleHasAnOutlineOrNone(unittest.TestCase):
    def test_every_shipped_module_has_an_outline_or_is_deliberately_without_one(self):
        missing = SHIPPED - icon_names() - WITHOUT_ICON
        self.assertFalse(missing, f"Draw an outline or add these to WITHOUT_ICON on purpose: {sorted(missing)}")

    def test_no_outline_belongs_to_a_module_that_does_not_exist(self):
        self.assertFalse(icon_names() - SHIPPED - EXAMPLES)
        self.assertFalse(WITHOUT_ICON & icon_names(), "A module cannot both have an outline and go without one.")

    def test_a_module_with_no_outline_shows_nothing(self):
        self.assertEqual(module_icon("no_such_module"), "")

    def test_each_outline_is_plain_decorative_and_in_the_text_colour(self):
        for name in icon_names():
            svg = str(module_icon(name))
            with self.subTest(name):
                self.assertTrue(svg.startswith('<svg class="area-icon" width="24" height="24" '))
                self.assertIn('viewBox="0 0 24 24"', svg)
                self.assertIn('stroke="currentColor"', svg)
                self.assertIn('fill="none"', svg)
                self.assertIn('aria-hidden="true"', svg)
                self.assertIn('focusable="false"', svg)
                for absent in ("<title", "<desc", "<text", "href", "style", "<script", "aria-label", "role="):
                    self.assertNotIn(absent, svg)

    def test_an_outline_that_could_load_or_run_something_is_refused(self):
        base = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                'aria-hidden="true" focusable="false">{}</svg>')
        for inside in ('<script>x()</script>', '<image href="http://example.org/a.png"/>',
                       '<path onload="x()" d="M0 0"/>', '<path style="fill:url(#a)" d="M0 0"/>',
                       '<title>Pets</title>', '<text>Pets</text>'):
            with self.subTest(inside), self.assertRaises(ValueError):
                module_icons._checked("demo", base.format(inside))
        module_icons._checked("demo", base.format('<path d="M0 0h4"/>'))


class OutlinesOnHome(unittest.TestCase):
    def setUp(self):
        from dashboard.core import db, settings, startup
        from dashboard.web.app import create_app
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for name in ("people", "pets"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        report = startup.prepare(self.tmp / "data", self.tmp / "modules")
        conn = db.connect(self.tmp / "data" / "dashboard.db")
        settings.put(conn, "setup.done", True)
        conn.close()
        app = create_app("t", lambda: None, report, data_dir=self.tmp / "data", session_key="k")
        app.config["PORT"] = 5169
        self.base = "http://127.0.0.1:5169"
        self.client = app.test_client()
        self.client.get("/?key=k", base_url=self.base)

    def home(self):
        response = self.client.get("/", base_url=self.base)
        return response, response.get_data(as_text=True)

    def test_each_area_heading_has_its_outline_before_its_unchanged_name(self):
        _, page = self.home()
        for name, title in (("people", "People"), ("pets", "Pets")):
            heading = re.search(rf'<h2 id="area-{name}" class="area-name">(.*?)</h2>', page, re.S).group(1)
            self.assertTrue(heading.startswith(str(module_icon(name))))
            self.assertTrue(heading.endswith(f"<span>{title}</span>"))
            self.assertEqual(re.sub(r"<[^>]+>", "", heading).strip(), title)  # the words, and nothing else, are read

    def test_outlines_are_hidden_and_never_stand_in_for_a_word(self):
        _, page = self.home()
        svgs = re.findall(r'<svg class="area-icon".*?</svg>', page, re.S)
        self.assertEqual(len(svgs), 2)
        for svg in svgs:
            self.assertIn('aria-hidden="true"', svg)
            self.assertIn('focusable="false"', svg)
            self.assertEqual(re.sub(r"<[^>]+>", "", svg).strip(), "")  # no text inside
        # Outlines only sit in area headings: never in a link, a button, a list row or the header.
        self.assertFalse(re.search(r"<a [^>]*>[^<]*<svg class=\"area-icon\"", page))
        self.assertFalse(re.search(r"<button[^>]*>[^<]*<svg class=\"area-icon\"", page))
        header = page.split("<header", 1)[1].split("</header>", 1)[0]
        self.assertNotIn('<svg class="area-icon"', header)  # the All modules link (decision 0337) has its own plain grid icon

    def test_the_policy_still_holds_and_nothing_is_fetched_for_the_outlines(self):
        response, page = self.home()
        policy = response.headers["Content-Security-Policy"]
        self.assertIn("default-src 'self'", policy)
        self.assertIn("script-src 'self'", policy)
        self.assertNotIn("script-src 'self' 'unsafe", policy)
        for svg in re.findall(r'<svg class="area-icon".*?</svg>', page, re.S):
            svg = svg.replace('xmlns="http://www.w3.org/2000/svg"', "")  # a name, never fetched
            self.assertNotRegex(svg, r"https?:|href|url\(|<script|\son\w+=")


if __name__ == "__main__":
    unittest.main()
