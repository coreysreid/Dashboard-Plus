"""Tests for decision 0391: Text size (Normal, Larger, Largest, kept per person or per household, one root size, rem layout) and a structural accessibility pass over the example household's pages (language, title, landmarks, headings, labels, names, charts, status words, reduced motion)."""
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

import load_example
from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, settings, startup, text_size
from dashboard.web.app import create_app
from dashboard.web.settings_tiles_page import TILES

PORT = 5391
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 6, 1)
CSS = (ROOT / "src" / "dashboard" / "web" / "templates" / "_style.css").read_text(encoding="utf-8")


class Page(HTMLParser):
    """The few facts about a page that the checks below need."""

    def __init__(self, body):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = ""
        self._in_title = False
        self.count = {}
        self.headings = []
        self.ids = set()
        self.label_for = set()
        self._label = 0
        self.controls = []
        self.svgs = []
        self._open = []
        self.names = []  # finished buttons, links and summaries: (tag, attrs, words)
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.count[tag] = self.count.get(tag, 0) + 1
        if tag == "html":
            self.lang = a.get("lang")
        self._in_title = tag == "title" or self._in_title
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "label":
            self._label += 1
            if "for" in a:
                self.label_for.add(a["for"])
        if tag in ("input", "select", "textarea") and "hidden" not in a and a.get("type", "text") not in ("hidden", "submit", "button", "image"):
            self.controls.append((tag, a, self._label > 0))
        if tag == "svg":
            self.svgs.append(a)
        if tag in ("button", "a", "summary", "h1", "h2", "h3", "h4"):
            self._open.append([tag, a, a.get("aria-label", "")])
        if tag == "img" and self._open:
            self._open[-1][2] += " " + a.get("alt", "")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "label":
            self._label -= 1
        if self._open and self._open[-1][0] == tag:
            kind, a, words = self._open.pop()
            if tag[0] == "h":
                self.headings.append((int(tag[1]), words.strip()))
            else:
                self.names.append((kind, a, words.strip()))

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        for item in self._open:
            item[2] += data


def problems(body: str) -> list[str]:
    """What is wrong with one finished page, in words."""
    page = Page(body)
    found = []
    if page.lang != "en":
        found.append("no page language")
    if not page.title.strip():
        found.append("no title")
    for tag in ("main", "header", "nav", "footer"):
        if page.count.get(tag, 0) < 1:
            found.append(f"no <{tag}> landmark")
    if page.count.get("main") != 1:
        found.append("not exactly one main")
    if [h for h in page.headings if h[0] == 1].__len__() != 1:
        found.append("not exactly one h1")
    levels = [h[0] for h in page.headings]
    if any(b > a + 1 for a, b in zip(levels, levels[1:])):
        found.append("a heading level is skipped")
    for tag, a, wrapped in page.controls:
        if not (a.get("aria-label") or a.get("aria-labelledby") or wrapped or a.get("id") in page.label_for):
            found.append(f"{tag} {a.get('name')} has no label")
        for ref in (a.get("aria-describedby", "") + " " + a.get("aria-labelledby", "")).split():
            if ref not in page.ids:
                found.append(f"{tag} {a.get('name')} points at missing #{ref}")
    for kind, a, words in page.names:
        if not words and not a.get("title"):
            found.append(f"a {kind} with no name: {a.get('href') or a.get('class')}")
    for a in page.svgs:
        if a.get("aria-hidden") != "true" and not (a.get("aria-label") or a.get("aria-labelledby")):
            found.append(f"an unnamed picture {a.get('class')}")
    if 'class="skip-main" href="#main"' not in body or 'id="main"' not in body:
        found.append("no working skip link")
    return found


class TextSizeTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        self.data = self.tmp / "garcia"
        load_example.load("garcia", self.data, today=TODAY)
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def get(self, path, status=200):
        answer = self.client.get(path, base_url=BASE)
        self.assertEqual(answer.status_code, status, path)
        return answer.get_data(as_text=True)

    def post(self, path, **data):
        return self.client.post(path, base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], **data})

    # ----- Text size -------------------------------------------------------------------------------------------

    def test_a_household_starts_at_normal_and_a_choice_is_remembered(self):
        self.assertIn('<html lang="en" data-text="normal">', self.get("/"))
        answer = self.post("/settings/text-size", size="largest")
        self.assertEqual(answer.status_code, 302)
        for path in ("/", "/settings", "/help"):
            self.assertIn('data-text="largest"', self.get(path), path)
        self.assertIn("Your text size now", self.get("/settings/text-size?done=1"))

    def test_a_size_that_is_not_offered_is_refused_and_changes_nothing(self):
        self.post("/settings/text-size", size="larger")
        answer = self.post("/settings/text-size", size="huge")
        self.assertEqual(answer.status_code, 422)
        self.assertIn('data-text="larger"', self.get("/"))

    def test_each_person_has_their_own_and_follows_the_household_until_they_choose(self):
        text_size.choose(self.conn, None, "larger")
        self.assertEqual([text_size.read(self.conn, who) for who in ("a", None)], ["larger", "larger"])
        text_size.choose(self.conn, "a", "largest")
        self.assertEqual([text_size.read(self.conn, who) for who in ("a", "b", None)], ["largest", "larger", "larger"])
        with self.assertRaises(ValueError):
            text_size.choose(self.conn, None, "huge")

    def test_what_cannot_be_read_is_normal(self):
        for saved in (3, {"size": "larger"}, "enormous", None):
            settings.put(self.conn, "text_size.household", saved)
            self.assertEqual(text_size.read(self.conn), "normal", saved)

    def test_the_settings_tile_is_under_look_and_feel_and_works_in_read(self):
        tile = next(t for t in TILES if t.key == "text_size")
        self.assertEqual((tile.group, tile.href), ("Look and feel", "/settings/text-size"))
        self.assertIn("/settings/text-size", self.get("/settings"))
        self.post("/settings/read-edit", mode="read")
        self.assertEqual(self.post("/settings/text-size", size="larger").status_code, 302)  # a display choice, not a change

    def test_one_root_size_and_a_layout_in_rem(self):
        self.assertRegex(CSS, r'html\[data-text="larger"\]\s*\{\s*font-size:\s*125%')
        self.assertRegex(CSS, r'html\[data-text="largest"\]\s*\{\s*font-size:\s*150%')
        self.assertRegex(CSS, r"@media print \{ html, html\[data-text\] \{ font-size: 100%")  # paper keeps its size
        self.assertIn("font: 1.0625rem/1.5", CSS)
        # No font size in px anywhere, and nothing a person must press is a fixed number of pixels tall.
        self.assertFalse(re.search(r"font(-size)?:[^;}]*\d\s*px", CSS))
        self.assertFalse(re.search(r"min-height:\s*\d{2,}px", CSS))
        sizes = {s.key: s.percent for s in text_size.SIZES}
        self.assertEqual(sizes, {"normal": 100, "larger": 125, "largest": 150})

    def test_the_menu_folds_earlier_when_the_text_is_bigger(self):
        self.assertIn('@media screen and (max-width: 70rem)', CSS)
        self.assertIn('@media screen and (max-width: 84rem)', CSS)

    def test_charts_scale_with_the_root_size(self):
        self.assertRegex(CSS, r"\.chart-svg \{[^}]*max-width: 30rem")

    def test_help_has_a_page_and_the_page_links_to_it(self):
        self.assertIn('href="/help/text-size"', self.get("/settings/text-size"))
        self.assertIn("Use Largest", self.get("/help/text-size"))
        self.assertIn('href="/help/text-size"', self.get("/help"))

    # ----- the accessibility pass --------------------------------------------------------------------------------

    def test_every_kind_of_page_has_the_basics(self):
        records = self.conn.execute("SELECT id FROM pets__pets LIMIT 1").fetchone()
        paths = ["/", "/settings", "/settings/text-size", "/settings/detail", "/to-do", "/attention", "/all-modules",
                 "/help", "/help/text-size", "/review", "/analysis", "/views", "/recent", "/t/pets__pets", "/t/pets__pets/new",
                 "/settings/health", "/settings/sharing", "/settings/password", "/settings/export", "/charts/pets__weigh_ins"]
        if records:
            paths += [f"/t/pets__pets/{records['id']}", f"/t/pets__pets/{records['id']}?mode=edit"]
        checked = 0
        for path in paths:
            answer = self.client.get(path, base_url=BASE)
            if answer.status_code != 200:
                continue
            checked += 1
            self.assertEqual(problems(answer.get_data(as_text=True)), [], path)
        self.assertGreaterEqual(checked, 16)

    def test_a_refused_form_ties_each_error_to_its_field(self):
        body = self.client.post("/t/pets__pets/new", base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"]},
                                 headers={"Referer": f"{BASE}/t/pets__pets/new"}).get_data(as_text=True)
        self.assertIn('aria-invalid="true"', body)
        for ref in re.findall(r'aria-describedby="([^"]+)"', body):
            for one in ref.split():
                self.assertIn(f'id="{one}"', body)
        self.assertEqual(problems(body), [])

    def test_the_header_controls_have_names_a_screen_reader_can_say(self):
        body = self.get("/")
        self.assertRegex(body, r'<button type="button" class="menu-button" aria-expanded="false" aria-controls="side">Menu</button>')
        self.assertIn('aria-label="Dashboard+, go to the page it opens on"', body)
        self.assertIn("Switch to Read", body)

    def test_the_status_dot_is_always_with_its_word(self):
        status = (ROOT / "src" / "dashboard" / "web" / "templates" / "_status.html").read_text(encoding="utf-8")
        self.assertIn("or not words", status)  # a light without a word is refused
        for path in ("/attention", "/"):
            for words in re.findall(r'<span class="[^"]*\bstatus-(?:issue|warning)"[^>]*>(.*?)</span>', self.get(path), re.S):
                self.assertTrue(words.strip(), path)

    def test_a_chart_has_words_and_its_table_to_reach(self):
        body = self.get("/charts/pets__weigh_ins")
        svg = re.search(r'<svg[^>]*class="chart-svg"[^>]*>', body).group(0)
        for attribute in ("aria-labelledby", "aria-describedby"):  # a title and a description in words
            ref = re.search(attribute + r'="([^"]+)"', svg).group(1)
            self.assertRegex(body, rf'id="{re.escape(ref)}"[^>]*>[^<]+<')
        self.assertIn('<table class="grid chart-table">', body)  # the same numbers as a table, one Tab away

    def test_nothing_moves_and_reduced_motion_is_respected(self):
        self.assertFalse(re.search(r"\banimation\s*:|@keyframes", CSS.split("prefers-reduced-motion", 1)[1][300:]))
        self.assertIn("@media (prefers-reduced-motion: reduce)", CSS)

    def test_touch_targets_are_tall_enough_in_rem(self):
        for rule in (r"button, \.button \{[^}]*min-height: 2\.75rem", r"min-height: 2\.75rem; padding: \.5rem \.8re"):
            self.assertRegex(CSS, rule)
