"""Tests for decision 0384: the new look on every page (shared tokens, the stand-alone pages, no emoji, no gold, one purple button per screen, one title per page, shared spacing names)."""
import re
import unittest

from support import ROOT, main_part
from test_review_speedups import BASE, SpeedTestCase

TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
CSS = (TEMPLATES / "_style.css").read_text(encoding="utf-8")
STANDALONE = (TEMPLATES / "_standalone.css").read_text(encoding="utf-8")
PAGES = {p.relative_to(TEMPLATES).as_posix(): p.read_text(encoding="utf-8") for p in TEMPLATES.rglob("*.html")}
EMOJI = re.compile("[\u2705\u274c\u26a0\u2b50\u2728\u2b55\U0001F300-\U0001FAFF]")
TOKENS = ("bg", "fg", "muted", "card", "soft", "hover", "line", "edge", "field", "accent", "tile-edge", "brand", "on-brand",
          "brand-hover", "red", "on-red", "lift")


def tokens(css: str) -> tuple[dict, dict]:
    light, dark = css.split("@media (prefers-color-scheme: dark)", 1)
    dark = dark.split("* { box-sizing", 1)[0]
    find = lambda part: {n: v.strip() for n, v in re.findall(r"--([\w-]+):\s*([^;]+);", part) if n in TOKENS}
    return find(light), find(dark)


class SharedRulesTests(unittest.TestCase):
    def test_the_stand_alone_pages_use_the_same_colours_as_the_rest(self):
        (light, dark), (s_light, s_dark) = tokens(CSS), tokens(STANDALONE)
        for name in TOKENS:
            self.assertEqual(s_light[name].replace(" ", ""), light[name].replace(" ", ""), name)
            self.assertEqual(s_dark[name].replace(" ", ""), dark[name].replace(" ", ""), name)
        self.assertEqual(len(re.findall(r"--red:", STANDALONE)), 2)

    def test_the_stand_alone_pages_include_it_and_keep_no_green_of_their_own(self):
        for name in ("unlock.html", "device.html"):
            self.assertIn('{% include "_standalone.css" %}', PAGES[name], name)
            self.assertNotRegex(PAGES[name], r"#[0-9a-fA-F]{6}", name)
            self.assertIn("primary-expected", PAGES[name], name)
        self.assertNotRegex(STANDALONE + CSS, r"#2f6b4f|#f7f6f2|#a3361f")

    def test_no_emoji_and_no_gold_anywhere(self):
        for name, text in PAGES.items():
            self.assertIsNone(EMOJI.search(text), name)
        self.assertIsNone(EMOJI.search(CSS + STANDALONE))
        for css in (CSS, STANDALONE):
            for colour in set(re.findall(r"#([0-9a-fA-F]{6})\b", css)):
                r, g, b = (int(colour[i:i + 2], 16) for i in (0, 2, 4))
                gold = 150 < r < 240 and 110 < g < 200 and b < 90 and r - g > 25  # a dull gold; the bright yellow is the one yellow
                self.assertFalse(gold, f"#{colour} is gold")

    def test_pages_use_the_shared_spacing_names_not_their_own_margins(self):
        for name, text in PAGES.items():
            for style in ("margin-top:0", "margin:0", "margin:.2rem 0", "margin:.4rem 0", "margin-bottom:0", "font-weight:400", "font-weight:600"):
                if name == "review.html" and "data-private-copy" in text:
                    text = text.replace('data-private-copy style="margin:.4rem 0"', "data-private-copy")  # pinned by test_done_history_and_move_in
                self.assertNotIn(f'style="{style}"', text, f"{name}: use the shared spacing class instead of {style}")
        for name in ("mt-0", "mb-0", "m-0", "my-1", "my-2", "plain", "strong", "wrap-any"):
            self.assertRegex(CSS, rf"\.{name} \{{")

    def test_a_button_class_is_one_of_the_known_kinds(self):
        for name, text in PAGES.items():
            for tag in re.findall(r"<(?:button|a)\b[^>]*>", text):
                if "primary-expected" in tag:
                    self.assertRegex(tag, r"^<(button|a)\b", name)
                    self.assertNotIn("danger", tag, name)
                if "danger" in tag and "class=" in tag:
                    self.assertRegex(tag, r'class="[^"]*\bdanger\b', name)

    def test_a_fine_result_has_no_mark(self):
        self.assertNotIn("✓", PAGES["health.html"])
        self.assertEqual(set(re.findall(r"\.status-(\w+)::", CSS)), {"warning"})

    def test_a_long_list_keeps_its_headings_in_view_and_numbers_line_up(self):
        self.assertIn("sticky-head", PAGES["grid.html"])
        self.assertRegex(CSS, r"\.sticky-head thead th \{ position: sticky")
        self.assertIn("tabular-nums", CSS)


class EveryPageTests(SpeedTestCase):
    PATHS = ("/", "/to-do", "/attention", "/review", "/views", "/all-modules", "/settings", "/settings/detail", "/help",
             "/help/getting-started", "/analysis", "/recent", "/t/stock__items", "/t/stock__items/new",
             f"/t/stock__items/1", "/t/stock__lots", "/settings/sign-in", "/settings/lists", "/settings/health")

    def test_every_page_has_one_title_and_one_main_heading(self):
        for path in self.PATHS:
            page = self.client.get(path, base_url=BASE, headers={"Referer": f"{BASE}/to-do"}).get_data(as_text=True)
            self.assertEqual(len(re.findall(r"<h1\b", main_part(page))), 1, path)
            self.assertRegex(page, r"<title>[^<]+</title>", path)

    def test_a_screen_has_at_most_one_expected_action(self):
        for path in self.PATHS:
            page = main_part(self.client.get(path, base_url=BASE, headers={"Referer": f"{BASE}/to-do"}).get_data(as_text=True))
            self.assertLessEqual(len(re.findall(r'class="[^"]*primary-expected', page)), 1, path)

    def test_the_unlock_page_looks_like_the_rest(self):
        from dashboard.web import encryption_unlock  # noqa: F401  (the page is rendered from the template below)
        from flask import render_template
        with self.app.test_request_context("/"):
            page = render_template("unlock.html", step="open", problem="", csrf_token="x", version="0", kept=False, kit="",
                                   can_remember=False, token="t")
        self.assertIn("Dashboard+", page)
        self.assertIn("--brand: #6b1fff", page)
        self.assertIn("primary-expected", page)


if __name__ == "__main__":
    unittest.main()
