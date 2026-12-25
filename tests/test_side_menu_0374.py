"""Tests for decision 0374, stage 1: the shared look (one red, no green status, dots with words, one expected action), the menu on the left and the Dashboard+ button."""
import re
import unittest
from types import SimpleNamespace

from support import ROOT, main_part
from test_review_speedups import BASE, SpeedTestCase
from dashboard.core import settings
from dashboard.web import side_menu

TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
CSS = (TEMPLATES / "_style.css").read_text(encoding="utf-8")
PAGES = {p.relative_to(TEMPLATES).as_posix(): p.read_text(encoding="utf-8") for p in TEMPLATES.rglob("*.html")}
LIGHT, DARK = CSS.split("@media (prefers-color-scheme: dark)", 1)
DARK = DARK.split("* { box-sizing", 1)[0]


def token(name: str, scheme: str) -> str:
    return re.search(rf"--{name}: (#[0-9a-f]{{6}});", scheme).group(1)


def contrast(first: str, second: str) -> float:
    import a11y
    colours = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (1.0,) for c in (first, second)]
    return a11y.contrast(*colours)


class SharedLookTests(unittest.TestCase):
    def test_there_is_one_red_and_every_red_thing_uses_it(self):
        self.assertEqual(len(re.findall(r"--red:", CSS)), 2)  # light and dark
        for word in ("--bad", "--good", "--red-"):
            self.assertNotIn(word, CSS)
            for name, text in PAGES.items():
                self.assertNotIn(word, text, name)
        rest = CSS.replace(token("red", LIGHT), "").replace(token("red", DARK), "")
        for colour in re.findall(r"#[0-9a-f]{6}\b", rest):
            r, g, b = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
            self.assertFalse(r > 130 and r > g + 60 and r > b + 60 and g < 130, f"{colour} is a second red")
        lights = re.findall(r"\.status(?:-\w+)?::before[^{]*\{([^}]*)\}", CSS)
        self.assertIn("background: var(--red)", lights[0])

    def test_no_green_status_is_left(self):
        for name, text in {**PAGES, "_style.css": CSS}.items():
            self.assertNotRegex(text, r"status-(ok|good|green|fine|done)\b", name)
        self.assertEqual(set(re.findall(r"\.status-(\w+)::", CSS)), {"warning"})  # red is the light itself, yellow the other
        self.assertEqual(CSS.count("var(--icon-green)"), 2)  # only in the area pictures

    def test_a_light_always_has_a_word_and_only_two_kinds_exist(self):
        from jinja2 import Environment, FileSystemLoader
        macro = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True).get_template("_status.html").module.status
        self.assertEqual(str(macro("issue", "Overdue")), '<span class="status status-issue">Overdue</span>')
        self.assertIn(">Low</span>", str(macro("warning", "Low")))
        with self.assertRaises(Exception):
            str(macro("ok", "In range"))
        for name, text in PAGES.items():
            self.assertNotRegex(text, r'class="[^"]*\bstatus\b[^"]*"[^>]*>\s*</', name)

    def test_words_and_buttons_can_be_read(self):
        for scheme in (LIGHT, DARK):
            for text, behind in (("fg", "bg"), ("muted", "bg"), ("muted", "soft"), ("brand", "bg"), ("red", "bg"),
                                 ("on-brand", "brand"), ("on-red", "red"), ("on-brand", "brand-hover")):
                self.assertGreaterEqual(contrast(token(text, scheme), token(behind, scheme)), 4.5, f"{text} on {behind}")

    def test_forced_colours_and_print_keep_the_edges(self):
        self.assertIn(".card { border: 1px solid CanvasText; }", CSS)
        self.assertIn("button, .button, .brand { border: 1px solid ButtonText; }", CSS)
        self.assertRegex(CSS, r"forced-colors: active\) \{ \.status::before[^}]*background: CanvasText")
        self.assertIn("@media print { .side, .menu-button", CSS)

    def test_purple_is_only_for_the_name_and_the_expected_action(self):
        used = [line for line in CSS.splitlines() if "var(--brand" in line]
        self.assertTrue(all(".primary-expected" in line or "color: var(--brand); background: var(--bg)" in line for line in used), used)
        for name, text in PAGES.items():
            self.assertNotIn("--brand", text, name)

    def test_an_expected_action_is_never_repeated_in_a_list_or_red_as_well(self):
        for name, text in PAGES.items():
            depth = 0
            for part in re.findall(r"\{%-?\s*(?:for|endfor)\b|<(?:button|a)\b[^>]*primary-expected[^>]*>", text):
                if part.startswith("{%"):
                    depth += -1 if "endfor" in part else 1
                else:
                    self.assertEqual(depth, 0, f"{name}: one purple button per row would be many on a screen")
                    self.assertNotIn("danger", part, name)
        for name in ("erase.html", "restore_preview.html", "setup_sensitive_take_off.html"):
            self.assertIn('class="danger confirm"', PAGES[name], name)
            self.assertNotIn("primary-expected", PAGES[name], name)


class MenuTests(SpeedTestCase):
    def get(self, path):
        return self.client.get(path, base_url=BASE, headers={"Referer": f"{BASE}/to-do"})

    def page(self, path):
        return self.get(path).get_data(as_text=True)

    def side(self, path):
        return self.page(path).split('<nav class="side"', 1)[1].split("</nav>", 1)[0]

    def test_the_menu_lists_every_area_home_shows(self):
        home = main_part(self.page("/"))
        areas = re.findall(r'<h2 id="area-(\w+)" class="area-name">.*?<span>([^<]+)</span>', home, re.S)
        self.assertTrue(areas)
        side = self.side("/to-do")
        for name, title in areas:
            self.assertRegex(side, rf'<a href="/t/{name}__\w+">.*?<span>{re.escape(title)}</span></a>')
        for href in ("/", "/to-do", "/attention", "/views", "/review", "/all-modules", "/settings", "/help", "/close"):
            self.assertIn(f'href="{href}"', side)

    def test_the_menu_marks_where_you_are(self):
        self.assertIn('<a href="/to-do" aria-current="page">', self.side("/to-do"))
        self.assertIn('<a href="/t/stock__items" aria-current="page">', self.side("/t/stock__items"))
        self.assertIn('<a href="/t/stock__items" aria-current="true">', self.side("/t/stock__items/new"))
        self.assertNotIn("aria-current", self.side("/close").replace('href="/close"', ""))

    def test_an_address_belongs_to_its_area(self):
        for path, area in (("/t/pet_feeding__servings/3", "pet_feeding"), ("/calendar/garden__jobs", "garden"),
                           ("/ledger/money/month", "money"), ("/questions/medical", "medical"), ("/settings", ""), ("/", "")):
            self.assertEqual(side_menu.area_of(path), area, path)

    def test_a_passed_date_is_an_issue_and_a_coming_one_a_warning(self):
        self.assertEqual([side_menu.urgency(SimpleNamespace(sort_key=d)) for d in (-1, 0, 5)], ["issue", "warning", "warning"])

    def test_the_dashboard_button_opens_the_launch_page(self):
        page = self.page("/settings")
        self.assertRegex(page, r'<a class="brand" href="/open"[^>]*>Dashboard\+</a>')
        self.assertNotIn("<svg", page.split("<header", 1)[1].split("</header>", 1)[0])  # no logo mark
        self.assertEqual(self.get("/open").headers["Location"], "/")
        settings.put(self.conn, "household.landing_page", "attention")
        self.assertEqual(self.get("/open").headers["Location"], "/attention")
        self.assertEqual(self.get("/").status_code, 200)  # Home in the menu still goes to Home
        settings.put(self.conn, "household.landing_page", "gone")
        self.assertEqual(self.get("/open").headers["Location"], "/")

    def test_the_menu_button_names_what_it_opens_and_works_without_a_script(self):
        page = self.page("/")
        self.assertIn('<button type="button" class="menu-button" aria-expanded="false" aria-controls="side">Menu</button>', page)
        self.assertIn('id="side"', page)
        self.assertRegex(page, r"<noscript><style>[^<]*\.side \{ display: block !important; \}")

    def test_no_screen_has_more_than_one_expected_action(self):
        seen = 0
        for path in ("/", "/to-do", "/attention", "/views", "/review", "/settings", "/settings/connections", "/settings/sharing",
                     "/settings/export", "/settings/import", "/all-modules", "/shopping", "/receipt", "/close", "/t/stock__items",
                     "/t/stock__items/new", "/help"):
            reply = self.get(path)
            self.assertEqual(reply.status_code, 200, path)
            count = len(re.findall(r'class="[^"]*primary-expected', main_part(reply.get_data(as_text=True))))
            self.assertLessEqual(count, 1, path)
            seen += count
        self.assertGreaterEqual(seen, 6)

    def test_a_browser_not_opened_by_the_shortcut_is_told_no_area(self):
        page = self.app.test_client().get("/start", base_url=BASE).get_data(as_text=True)
        self.assertNotIn("Your areas", page)


if __name__ == "__main__":
    unittest.main()
