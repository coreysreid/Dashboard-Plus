"""Tests for the Help index in groups and four more Help pages (decision 0195): every topic sits under exactly one heading in the same order as TOPICS, the emergencies page is calm and national-level only, and Needs attention has a plain tab title."""
import re
import unittest
from datetime import date

import load_example
from support import ROOT, TempDirTestCase
from test_help_pages_0189 import ARTICLE, HELP_TEMPLATES
from test_sheets_country_packs_0193 import SUBNATIONAL
from dashboard.core import db, settings, startup
from dashboard.web.app import create_app
from dashboard.web.help_page import BY_SLUG, GROUPS, TOPICS

PORT = 5195
BASE = f"http://127.0.0.1:{PORT}"
# Words that would make getting ready sound frightening or like a verdict (the seasonal checklists' rule, 0188).
FEAR = ("danger", "deadly", "death", "die ", "fatal", "threat", "panic", "disaster", "catastroph", "urgent", "terrif",
        "devastat", "risk", "warning", "you must", "prepared")


class HelpGroupsTest(unittest.TestCase):
    def test_every_topic_is_under_exactly_one_heading_in_order(self):
        slugs = [slug for _heading, group in GROUPS for slug in group]
        self.assertEqual(slugs, [t.slug for t in TOPICS])
        self.assertEqual(len(slugs), len(set(slugs)))
        self.assertTrue(3 <= len(GROUPS) <= 6)
        for heading, group in GROUPS:
            self.assertTrue(group, heading)

    def test_the_four_new_pages_are_there(self):
        for slug in ("stock-and-batches", "needs-attention", "records", "emergencies"):
            self.assertIn(slug, BY_SLUG)
            self.assertTrue((HELP_TEMPLATES / f"{slug}.html").exists(), slug)

    def test_the_emergencies_page_is_calm_and_names_no_state_or_region(self):
        text = (HELP_TEMPLATES / "emergencies.html").read_text(encoding="utf-8")
        for word in FEAR:
            self.assertNotIn(word, text.lower(), word)
        for place in SUBNATIONAL:
            if place == "council":
                continue  # the plain word names the optional council pick (decision 0363)
            self.assertIsNone(re.search(rf"\b{re.escape(place)}\b", text), place)


class HelpIndexPageTest(TempDirTestCase):
    def setUp(self):
        super().setUp()
        data = self.tmp / "smith"
        load_example.load("smith", data, today=date(2026, 6, 1))
        report = startup.prepare(data, ROOT / "modules")
        conn = db.connect(data / "dashboard.db")
        settings.put(conn, "setup.done", True)
        conn.close()
        app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
        app.config["PORT"] = PORT
        self.client = app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def test_the_index_shows_each_heading_above_its_own_pages(self):
        index = self.client.get("/help", base_url=BASE).get_data(as_text=True)
        place = -1
        for heading, group in GROUPS:
            at = index.index(f"<h2>{heading}</h2>")
            self.assertGreater(at, place, heading)
            for slug in group:
                self.assertGreater(index.index(f'href="/help/{slug}"'), at, slug)
            place = at

    def test_needs_attention_has_a_plain_tab_title(self):
        """Found while checking the Needs attention help: the page's title held its Worth filling in list as text."""
        body = self.client.get("/attention", base_url=BASE).get_data(as_text=True)
        self.assertIn("<title>Needs attention · Dashboard Plus</title>", body)
        self.assertEqual(body.count('<h2 id="worth-filling-in">Worth filling in</h2>'), 1)

    def test_the_new_pages_link_only_to_topics_that_exist(self):
        for slug in ("stock-and-batches", "needs-attention", "records", "emergencies"):
            body = self.client.get(f"/help/{slug}", base_url=BASE).get_data(as_text=True)
            links = re.findall(r'href="/help/([^"#]+)"', ARTICLE.search(body).group(1))
            self.assertTrue(links, slug)
            for link in links:
                self.assertIn(link, BY_SLUG, slug)
