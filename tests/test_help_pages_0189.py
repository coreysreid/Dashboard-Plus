"""Tests for Help (decision 0189): every topic opens from the index, the header and Settings, works offline, prints cleanly, and each control name it quotes in bold still exists in the app."""
import html
import re
from datetime import date
from pathlib import Path

import load_example
from markupsafe import escape
from support import TempDirTestCase
from dashboard.core import db, settings, startup
from dashboard.web.app import create_app
from dashboard.web.help_page import BY_SLUG, TOPICS

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "src" / "dashboard" / "web"
HELP_TEMPLATES = WEB / "templates" / "help"
PORT = 5189
BASE = f"http://127.0.0.1:{PORT}"
ARTICLE = re.compile(r'<article class="help-page">(.*?)</article>', re.S)
BOLD = re.compile(r"<strong>(.*?)</strong>", re.S)


def squash(text: str) -> str:
    """One space between words, so a name split over two lines in a template still matches."""
    return " ".join(text.split())


def app_words() -> str:
    """Every word the app itself shows, from its templates, code and module labels, leaving out the help pages,
    so a help page can never prove its own words."""
    parts = []
    for path in sorted((ROOT / "src" / "dashboard").rglob("*")):
        if path.suffix not in (".html", ".py") or HELP_TEMPLATES in path.parents or path.name == "help_page.py":
            continue
        parts.append(path.read_text(encoding="utf-8"))
    for path in sorted((ROOT / "modules").rglob("*.toml")):
        parts.append(path.read_text(encoding="utf-8"))
    return squash("\n".join(parts))


class HelpPagesTest(TempDirTestCase):
    """The made-up Smith household, set up, with a signed-in browser."""

    def setUp(self):
        super().setUp()
        self.data = self.tmp / "smith"
        load_example.load("smith", self.data, today=date(2026, 6, 1))
        report = startup.prepare(self.data, ROOT / "modules")
        conn = db.connect(self.data / "dashboard.db")
        settings.put(conn, "setup.done", True)
        conn.close()
        app = create_app("t", lambda: None, report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        self.client = app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def page(self, path: str, status: int = 200) -> str:
        response = self.client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, status, path)
        return response.get_data(as_text=True)

    def test_the_index_lists_every_topic_and_each_one_opens(self):
        index = self.page("/help")
        self.assertIn("<h1>Help</h1>", index)
        for topic in TOPICS:
            self.assertIn(f'href="/help/{topic.slug}"', index)
            self.assertTrue(str(escape(topic.summary)) in index, topic.slug)
            body = self.page(f"/help/{topic.slug}")
            self.assertTrue(f"<h1>{escape(topic.title)}</h1>" in body, topic.slug)
            self.assertIn('href="/help"', body)  # the trail back to the index
        self.assertEqual(len(BY_SLUG), len(TOPICS))
        self.page("/help/no-such-topic", status=404)

    def test_every_topic_has_its_own_template_and_nothing_is_left_over(self):
        pages = {p.stem for p in HELP_TEMPLATES.glob("*.html") if not p.name.startswith("_") and p.stem != "index"}
        self.assertEqual(pages, set(BY_SLUG))

    def test_help_opens_from_the_header_and_settings(self):
        self.assertRegex(self.page("/"), r'<a href="/help"><svg [^>]*>.*?</svg><span>Help</span></a>')
        self.assertIn('href="/help"', self.page("/settings"))

    def test_bold_words_are_exactly_the_listed_control_names(self):
        """Bold is kept for control names, and the curated list must name every one, so none escapes the check."""
        for topic in TOPICS:
            article = ARTICLE.search(self.page(f"/help/{topic.slug}"))
            self.assertIsNotNone(article, topic.slug)
            bold = {squash(html.unescape(b)) for b in BOLD.findall(article.group(1))}
            self.assertEqual(bold, set(topic.controls), topic.slug)

    def test_every_quoted_control_name_still_exists_in_the_app(self):
        words = app_words()
        missing = [f"{topic.slug}: {name}" for topic in TOPICS for name in topic.controls
                   if squash(name) not in words and html.escape(squash(name), quote=False) not in words]
        self.assertEqual(missing, [], "A help page names a button, heading or field the app no longer has. Change "
                                      "the help page to match the app.")

    def test_pages_work_offline_and_print_without_the_header(self):
        for path in ["/help"] + [f"/help/{t.slug}" for t in TOPICS]:
            body = self.page(path)
            self.assertNotRegex(body, r'(src|href)="(https?:)?//', path)  # nothing fetched from the internet
            self.assertIn("@media print", body, path)
            self.assertIn("header, footer, .help-trail, .help-more { display: none; }", body, path)

    def test_links_between_help_pages_lead_to_a_topic(self):
        """A help page that points to another (decision 0194) must name a topic that still exists."""
        for topic in TOPICS:
            for slug in re.findall(r'href="/help/([^"#]+)"', ARTICLE.search(self.page(f"/help/{topic.slug}")).group(1)):
                self.assertIn(slug, BY_SLUG, topic.slug)

    def test_help_pages_use_only_invented_names(self):
        """Examples come from the made-up households; nothing names the project's hosting or a real place."""
        text = "\n".join(p.read_text(encoding="utf-8") for p in HELP_TEMPLATES.glob("*.html"))
        for word in ("github", "http://", "https://"):
            self.assertNotIn(word, text.lower())
        smith = (ROOT / "examples" / "households" / "smith.toml").read_text(encoding="utf-8")
        for name in ("Rex", "Bob Jones"):
            self.assertIn(name, text)
            self.assertIn(f'name = "{name}"', smith)
