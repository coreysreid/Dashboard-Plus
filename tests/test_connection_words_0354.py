"""Tests for Helpers are called connections (decision 0354): old addresses lead on and old buttons still answer, every Connections page says nothing is shared until ticked, no page a household opens says helper, and the published API keeps its own words."""
import json
import re

from support import ROOT, TempDirTestCase
from dashboard.core import db, helpers, settings, startup
from dashboard.web import api
from dashboard.web.app import create_app
from dashboard.web.help_page import OLD_SLUGS, TOPICS

PORT = 5354
BASE = f"http://127.0.0.1:{PORT}"
HELPER = re.compile(r"(?i).{0,40}\bhelpers?\b(?!-address\.json).{0,40}")  # the address file keeps its name
CALLED_BEFORE = {"/settings", "/help/connections-and-review"}  # the only two places the old name is explained


def words(page: str) -> str:
    """What a person reads or hears on a page: no styles, scripts, comments or tags, but titles and labels kept."""
    page = re.sub(r"(?s)<style.*?</style>|<script.*?</script>|<!--.*?-->", " ", page)
    said = re.findall(r'(?:aria-label|title|placeholder|alt)="([^"]*)"', page)
    return " ".join(re.sub(r"<[^>]*>", " ", page).split()) + " " + " ".join(said)


class ConnectionWordsTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        report = startup.prepare(self.tmp / "data", ROOT / "modules")
        self.conn = db.connect(self.tmp / "data" / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        self.conn.execute("UPDATE core__modules SET enabled = 1")
        self.conn.commit()
        self.app = create_app("t", lambda: None, report, data_dir=self.tmp / "data", session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        self.link, self.key = helpers.issue(self.conn, self.tmp / "data", "Pet diary app", "suggest", ["pets"])

    def get(self, path):
        return self.client.get(path, base_url=BASE)

    def post(self, path, **data):
        return self.client.post(path, base_url=BASE, data=dict(data, _csrf=self.app.config["CSRF_TOKEN"]))

    def test_old_addresses_lead_to_the_new_ones(self):
        for old, new in (("/settings/helpers", "/settings/connections"),
                         (f"/settings/helpers?off={self.link.id}", f"/settings/connections?off={self.link.id}"),
                         (f"/settings/helpers/{self.link.id}/crossed?page=2",
                          f"/settings/connections/{self.link.id}/crossed?page=2"),
                         ("/help/helpers-and-review", "/help/connections-and-review")):
            response = self.get(old)
            self.assertEqual((response.status_code, response.headers["Location"]), (302, new), old)
            self.assertEqual(self.get(new).status_code, 200, new)
        # Nothing in the address can send a browser to another site.
        self.assertTrue(self.get("/settings/helpers?_external=1&_scheme=ftp&next=//evil.example")
                        .headers["Location"].startswith("/settings/connections?"))

    def test_old_help_headings_are_still_found(self):
        page = self.get("/help/connections-and-review").get_data(as_text=True)
        for anchor in ("add-a-helper-and-its-key", "checking-what-a-helper-sent", "suggested-changes", "what-crossed",
                       "what-helpers-never-see"):
            self.assertEqual(page.count(f'id="{anchor}"'), 1, anchor)
        self.assertFalse(set(OLD_SLUGS) & {t.slug for t in TOPICS})

    def test_a_button_on_a_page_opened_before_the_update_still_works(self):
        self.assertEqual(self.client.post(f"/settings/helpers/{self.link.id}/turn-off", base_url=BASE).status_code, 400)
        self.assertTrue(helpers.get(self.conn, self.link.id).active)  # the page token is still needed
        response = self.post(f"/settings/helpers/{self.link.id}/turn-off")
        self.assertEqual(response.headers["Location"], f"/settings/connections?off={self.link.id}")
        self.assertFalse(helpers.get(self.conn, self.link.id).active)

    def test_every_connections_page_says_nothing_is_shared_until_ticked(self):
        page = self.get("/settings/connections").get_data(as_text=True)
        form = re.search(r'name="form_token" value="([^"]+)"', page).group(1)
        again = re.search(r'name="new_key_token" value="([^"]+)"', page).group(1)
        made = self.post("/settings/connections", name="Diary two", access="read", modules="pets", form_token=form)
        changed = self.post(f"/settings/connections/{self.link.id}/new-key", new_key_token=again)
        self.assertEqual((made.status_code, changed.status_code), (201, 201))
        for name, text in (("list", page), ("key", made.get_data(as_text=True)),
                           ("new key", changed.get_data(as_text=True)),
                           ("crossed", self.get(f"/settings/connections/{self.link.id}/crossed").get_data(as_text=True)),
                           ("help", self.get("/help/connections-and-review").get_data(as_text=True))):
            self.assertRegex(words(text), r"Nothing is shared( with a connection)? until you tick it", name)
            self.assertEqual(HELPER.findall(words(text).replace("Helpers in Settings", "")), [], name)

    def test_no_page_a_household_opens_says_helper(self):
        paths = ["/", "/review", "/help", "/settings", "/settings/connections", "/settings/sharing",
                 "/settings/sensitive", "/settings/who-uses", "/settings/backups", "/settings/export",
                 "/t/stock__items/new", "/t/home_inventory__belongings/new",
                 "/t/routines__routines/new"] + [f"/help/{t.slug}" for t in TOPICS]
        for path in paths:
            response = self.get(path)
            self.assertIn(response.status_code, (200,), path)
            text = words(response.get_data(as_text=True))
            if path in CALLED_BEFORE:
                text = re.sub(r"\(called Helpers before\)|Helpers in Settings", "", text)
            self.assertEqual(HELPER.findall(text), [], path)

    def test_the_published_api_keeps_its_own_words(self):
        """Programs already read these sentences, so only descriptions may say connection."""
        refused = self.client.get("/api/v1/me", base_url=BASE, headers={"Authorization": "Bearer dph_nope12345"})
        example = json.loads(api.OPENAPI_FILE.read_text(encoding="utf-8"))["paths"]["/api/v1/me"]["get"]["responses"]
        self.assertEqual(refused.get_json()["message"],
                         example["401"]["content"]["application/json"]["example"]["message"])
