"""Tests for help text and first run in 2.0 (decision 0388): every Help page opens and is linked, each new feature has a short plain page linked from its screen, no jargon, the first-run steps can be skipped and ask for no password, and What's new shows once after an update."""
import re
from datetime import date
from pathlib import Path

import load_example
from support import TempDirTestCase
from dashboard.core import db, detail_levels, settings, startup
from dashboard.web.app import create_app
from dashboard.web.help_page import BY_SLUG, GROUPS, LIST_HELP, PAGE_HELP, TOPICS, help_href

ROOT = Path(__file__).resolve().parents[1]
HELP = ROOT / "src" / "dashboard" / "web" / "templates" / "help"
PORT = 5388
BASE = f"http://127.0.0.1:{PORT}"
ARTICLE = re.compile(r'<article class="help-page">(.*?)</article>', re.S)
# Each feature new in 2.0, the page that explains it, and the screen endpoint that links to it.
FEATURES = {
    "owners and groups": ("owners-and-groups", "owner_pages.lists_page"),
    "sharing some details": ("limited-sharing", "share_pages.shares_page"),
    "Shared with me": ("limited-sharing", "share_pages.shared_with_me"),
    "detail levels": ("detail-levels", "detail_pages.page"),
    "encrypted records": ("encrypted-records", "encryption_pages.page"),
    "other devices at home": ("other-devices-at-home", "tls_pages.page"),
    "sync between computers": ("sync-between-computers", "sync_pages.page"),
    "Read and Edit": ("read-and-edit", None),
    "Is my data healthy?": ("data-health", "integrity_pages.page"),
    "sorting and saved views": ("sorting-and-saved-views", None),
    "My own conversions": ("my-own-conversions", "conversion_pages.page"),
    "printing and the detailed health download": ("printing-and-health-download", "export_pages.export_page"),
    "a pet's plan and doses": ("pets-plan-and-doses", None),
    "Go back by": ("go-back-by", None),
    "updates and backups": ("after-an-update", None),
    "What's new": ("whats-new", "whats_new_pages.page"),
}
# Words a household should never meet in a help page or in What's new, unexplained or at all.
JARGON = (r"\bdecision\s+\d{4}", r"\bmigrations?\b", r"\bTLS\b", r"\bSSL\b", r"\bschema\b", r"\bSQLite\b", r"\bAPI\b",
          r"\bJSON\b", r"\bhash(ed)?\b", r"\bcheck ?sum\b", r"\bdatabase\b", r"\bport \d+")


def words(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", html)


class HelpFirstRunTest(TempDirTestCase):
    """The made-up Smith household, with a signed-in browser."""

    def setUp(self):
        super().setUp()
        self.data = self.tmp / "smith"
        load_example.load("smith", self.data, today=date(2026, 6, 1))
        self.report = startup.prepare(self.data, ROOT / "modules")
        conn = db.connect(self.data / "dashboard.db")
        settings.put(conn, "setup.done", True)
        conn.close()
        self.client = self.make_client()

    def make_client(self, report=None):
        app = create_app("t", lambda: None, report or self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        return client

    def get(self, path, client=None, status=200):
        response = (client or self.client).get(path, base_url=BASE)
        self.assertEqual(response.status_code, status, path)
        return response.get_data(as_text=True)

    def test_every_help_page_is_reachable_from_the_index_and_every_help_link_in_one_leads_somewhere(self):
        index = self.get("/help")
        for topic in TOPICS:
            self.assertIn(f'href="/help/{topic.slug}"', index, topic.slug)
            page = self.get(f"/help/{topic.slug}")
            for slug, section in re.findall(r'href="/help/([a-z0-9-]+)(?:#([a-z0-9-]+))?"', ARTICLE.search(page).group(1)):
                self.assertIn(slug, BY_SLUG, f"{topic.slug} links to {slug}")
                if section:
                    self.assertIn(f'id="{section}"', self.get(f"/help/{slug}"), f"{topic.slug} -> {slug}#{section}")
        self.assertEqual({slug for _heading, slugs in GROUPS for slug in slugs}, set(BY_SLUG))

    def test_each_new_feature_has_a_page_linked_from_its_screen_and_from_the_index(self):
        index = self.get("/help")
        for feature, (slug, endpoint) in FEATURES.items():
            self.assertIn(slug, BY_SLUG, feature)
            self.assertIn(f'href="/help/{slug}"', index, feature)
            if endpoint:
                self.assertEqual(help_href(endpoint).split("#")[0], f"/help/{slug}", feature)
        self.assertEqual(LIST_HELP["pet_treatment_plan"], "pets-plan-and-doses")
        # A screen's own link is really on the page
        self.assertIn('href="/help/data-health"', self.get("/settings/health"))
        self.assertIn('href="/help/my-own-conversions"', self.get("/settings/conversions"))
        self.assertIn('href="/help/whats-new"', self.get("/whats-new"))
        self.assertIn('href="/help/sorting-and-saved-views"', self.get("/help/my-views"))
        self.assertIn('href="/help/read-and-edit"', self.get("/help/getting-started"))
        for endpoint in PAGE_HELP.values():
            if endpoint:
                self.assertIn(endpoint.split("#")[0], BY_SLUG)

    def test_each_new_page_says_what_it_is_how_to_turn_it_on_what_it_does_not_do_and_what_if_it_goes_wrong(self):
        for slug in {slug for slug, _ in FEATURES.values()} - {"whats-new", "detail-levels"}:
            page = (HELP / f"{slug}.html").read_text(encoding="utf-8")
            self.assertIn('id="what-it-does-and-does-not-do"', page, slug)
            self.assertIn('id="if-something-goes-wrong"', page, slug)
            self.assertLessEqual(len(words(page).split()), 420, f"{slug} should stay short")

    def test_no_help_page_or_whats_new_uses_jargon(self):
        pages = {p.stem: p.read_text(encoding="utf-8") for p in HELP.glob("*.html") if not p.name.startswith("_")}
        pages = {name: re.sub(r"\{#.*?#\}", "", text, flags=re.S) for name, text in pages.items()}
        pages["whats_new"] = re.sub(r"\{#.*?#\}", "", (ROOT / "src" / "dashboard" / "web" / "templates" / "whats_new.html")
                                    .read_text(encoding="utf-8"), flags=re.S)
        for name, text in pages.items():
            plain = words(text)
            for pattern in JARGON:
                if name in ("sharing", "backups") and pattern == r"\bdatabase\b":
                    continue
                self.assertIsNone(re.search(pattern, plain, re.I), f"{name}: {pattern}")
        # The one hard idea in encryption is said outright
        encrypted = words(pages["encrypted-records"])
        self.assertIn("If you lose both the password and the Secret Key, your records are gone for good", encrypted)

    def test_the_stale_wording_is_gone(self):
        for p in HELP.glob("*.html"):
            text = words(p.read_text(encoding="utf-8")).lower()
            self.assertNotIn("pair later", text, p.name)
            self.assertNotIn("helpers use", text, p.name)
        connections = words(BY_SLUG["connections-and-review"].title + (HELP / "connections-and-review.html").read_text(encoding="utf-8"))
        self.assertNotRegex(connections, r"\bHelper\b")

    def test_the_first_run_steps_are_optional_short_and_ask_for_nothing_secret(self):
        page = self.get("/setup", self.make_client())
        self.assertIn('name="detail_level" value="standard" checked', page)
        self.assertIn('name="who_uses" value="one" checked', page)
        self.assertIn("(optional)", page)
        self.assertIn("Later, in Settings:", page)
        self.assertIn("Encryption", page.split("Later, in Settings:")[1][:200])
        new = page.split('id="first-run-detail"')[1].split("4. Backups")[0]
        self.assertNotIn("password", new.replace("Nobody is asked for a password now", ""))
        self.assertNotIn('type="password"', page)
        self.assertNotIn('type="text"', new)
        for word in ("passport", "licence", "tax file", "card number", "PIN"):
            self.assertNotIn(word, new)
        self.assertLessEqual(len(re.findall(r'type="radio"', page)), 5, "two small optional questions, no more")

    def first_run(self, **extra):
        """A fresh household that has not set up yet, answered with the fewest answers."""
        data = self.tmp / "fresh"
        data.mkdir(exist_ok=True)
        report = startup.prepare(data, ROOT / "modules")
        app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        token = re.search(r'name="_csrf" value="([^"]+)"', client.get("/setup", base_url=BASE).get_data(as_text=True)).group(1)
        form = {"_csrf": token, "name_1": "Sam Smith", "country": "Australia", "modules": ["stock"], **extra}
        response = client.post("/setup", data=form, base_url=BASE)
        return client, data, response

    def test_skipping_every_optional_step_keeps_standard_and_goes_home_with_no_sign_in_pointer(self):
        client, data, response = self.first_run()
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("several", response.headers["Location"])
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        self.assertEqual(settings.get(conn, detail_levels._key(None)), None, "nothing saved: Standard")
        self.assertNotIn("add the others", self.get(response.headers["Location"], client))

    def test_choosing_a_level_and_several_people_is_kept_and_points_to_sign_in_without_turning_it_on(self):
        client, data, response = self.first_run(detail_level="simple", who_uses="several")
        self.assertIn("several=1", response.headers["Location"])
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        self.assertEqual(settings.get(conn, detail_levels._key(None))["level"], "simple")
        home = self.get(response.headers["Location"], client)
        self.assertIn("add the others", home)
        self.assertIn('href="/settings/sign-in"', home)
        self.assertFalse((data / "sign-in.json").exists())

    def test_a_made_up_level_changes_nothing(self):
        _client, data, response = self.first_run(detail_level="everything")
        self.assertEqual(response.status_code, 302)
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        self.assertEqual(settings.get(conn, detail_levels._key(None)), None, "nothing saved: Standard")

    def test_whats_new_is_plain_linked_once_after_an_update_and_can_be_put_away(self):
        page = self.get("/whats-new")
        self.assertIn("What's new in 2.0", page)
        self.assertIn("if you lose both the password and the Secret Key", page)
        self.assertNotIn("whats-new-note", self.get("/"), "nothing to say when no update happened")
        self.report.backup = self.data / "backups" / "before-update.db"
        client = self.make_client(self.report)
        home = self.get("/", client)
        self.assertIn('id="whats-new-note"', home)
        self.assertIn('href="/whats-new"', home)
        self.assertIn("Do not show this on Home again", self.get("/whats-new", client))
        token = re.search(r'name="_csrf" value="([^"]+)"', home).group(1)
        done = client.post("/whats-new/dismiss", data={"_csrf": token}, base_url=BASE)
        self.assertEqual(done.status_code, 302)
        self.assertNotIn('id="whats-new-note"', self.get("/", client))
        self.assertIn("Dashboard Plus was updated.", self.get("/", client), "the copy note stays")
        self.assertIn("What's new in 2.0", self.get("/whats-new", client), "the page still opens, and Help links it")
