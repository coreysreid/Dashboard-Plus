"""Tests for decision 0303: a held detail is named on the sharing page and its record's page, never shown, and only new text typed with Replace this detail ends the hold."""
import json
import re

import support  # noqa: F401 - puts src on the path first

from dashboard.core import sync
from dashboard.core import sync_sharing as sharing
from test_sharing_permissions_0140 import INFO, PEOPLE, TEMPLATES, SharingTestCase

HELD_TEXT = "SENTINEL-ASK-THE-NEIGHBOUR-AT-NUMBER-SEVEN"
NEW = "Invented evening tablet, 5 mg"


class HeldDetailTests(SharingTestCase):
    def setUp(self):
        super().setUp()
        self.person = self.store.create(PEOPLE, {"name": "Invented Person"})
        self.info_id = self.store.create(INFO, {"person": self.person, "kind": "access", "detail": HELD_TEXT})

    def make_held(self):
        self.store.update(INFO, self.info_id, {"kind": "medication"})  # relabelled without retyping: held

    def log_text(self) -> str:
        rows = self.conn.execute("SELECT * FROM core__sync_changes").fetchall()
        return json.dumps([dict(r) for r in rows]) + json.dumps(sync.snapshot(self.conn, self.registry))

    def held_rows(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM core__sync_held").fetchone()[0]

    def page(self, client, path) -> str:
        response = client.get(path, base_url="http://127.0.0.1:5161")
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)

    def replace_path(self):
        return f"/t/{INFO}/{self.info_id}/replace/detail"

    # ----- the core reader -------------------------------------------------------------------------------

    def test_held_details_names_the_record_and_never_reads_the_value(self):
        self.assertEqual(sync.held_details(self.conn, self.registry), [])
        self.make_held()
        found = sync.held_details(self.conn, self.registry)
        self.assertEqual([(f["table"], f["id"], f["column"], f["kind"]) for f in found],
                         [(INFO, self.info_id, "detail", "medication")])
        self.assertNotIn(HELD_TEXT, json.dumps(found))
        self.store.update(INFO, self.info_id, {"kind": "access"})  # back to a kind that stays: nothing to replace
        self.assertEqual(sync.held_details(self.conn, self.registry), [])
        self.store.update(INFO, self.info_id, {"kind": "allergy"})
        self.assertEqual(len(sync.held_details(self.conn, self.registry)), 1)
        self.store.delete(INFO, self.info_id)  # a deleted record has nothing to replace
        self.assertEqual(sync.held_details(self.conn, self.registry), [])

    # ----- the sharing page ------------------------------------------------------------------------------

    def test_the_sharing_page_section_shows_only_when_something_is_held(self):
        client = self.client()
        self.assertNotIn("data-sharing-held", self.page(client, "/settings/sharing"))
        self.make_held()
        text = self.page(client, "/settings/sharing")
        self.assertIn("data-sharing-held", text)
        self.assertIn("<h2>Held on this computer</h2>", text)
        self.assertIn(f"Important details #{self.info_id}", text)
        self.assertIn("(Invented Person)", text)
        self.assertIn("kind now “Medication”", text)
        self.assertIn(f'href="/t/{INFO}/{self.info_id}"', text)
        self.assertIn(f'href="{self.replace_path()}"', text)
        self.assertIn("To keep it held, do nothing", text)
        self.assertNotIn(HELD_TEXT, text)

    # ----- the record's page -----------------------------------------------------------------------------

    def test_the_records_page_says_it_is_held_and_offers_replace(self):
        client = self.client()
        self.assertNotIn("data-held=", self.page(client, f"/t/{INFO}/{self.info_id}"))
        self.make_held()
        text = self.page(client, f"/t/{INFO}/{self.info_id}")
        self.assertIn('data-held="detail"', text)
        self.assertIn(f'href="{self.replace_path()}"', text)
        self.assertNotIn(HELD_TEXT, text)  # still behind Show, as before

    # ----- Replace this detail ---------------------------------------------------------------------------

    def test_the_replace_page_warns_and_never_shows_the_held_text(self):
        client = self.client()
        self.make_held()
        text = self.page(client, self.replace_path())
        self.assertNotIn(HELD_TEXT, text)
        self.assertIn("<h1>Replace this detail</h1>", text)
        self.assertIn("Once computers are paired, a copy already on another computer cannot be erased from here.", text)
        self.assertIn('<label for="replace-text">', text)
        self.assertIn('name="_csrf"', text)
        self.assertNotIn("<script", text.split("<main", 1)[-1].split("</main>", 1)[0])
        self.assertIn("For now it stays on this computer too", text)  # the health list is not answered yet (0145)
        sharing.apply(self.conn, self.registry, {INFO: "shared"})
        self.assertIn("kept ready for your other computers", self.page(client, self.replace_path()))
        self.assertIn('href="/t/people__important_info/%d">Keep it held</a>' % self.info_id,
                      self.page(client, self.replace_path()))

    def test_replacing_needs_the_page_token(self):
        client = self.client()
        self.make_held()
        response = client.post(self.replace_path(), base_url="http://127.0.0.1:5161", data={"text": NEW})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.held_rows(), 1)

    def test_replacing_saves_through_records_and_only_the_new_text_reaches_the_log(self):
        sharing.apply(self.conn, self.registry, {INFO: "shared"})  # so a change would be logged at all
        client = self.client()
        self.make_held()
        self.assertNotIn(HELD_TEXT, self.log_text())
        # Empty, then the very same text: nothing changes, it stays held, and the text is not echoed back.
        response = self.post(client, self.replace_path(), text="   ")
        self.assertEqual(response.status_code, 422)
        response = self.post(client, self.replace_path(), text=HELD_TEXT)
        self.assertEqual(response.status_code, 422)
        self.assertIn("same text as before", response.get_data(as_text=True))
        self.assertNotIn(HELD_TEXT, response.get_data(as_text=True))
        self.assertEqual(self.held_rows(), 1)
        self.assertNotIn(HELD_TEXT, self.log_text())
        before = self.conn.execute("SELECT MAX(seq) FROM core__sync_changes").fetchone()[0] or 0
        response = self.post(client, self.replace_path(), text=NEW)
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.held_rows(), 0)
        self.assertEqual(self.store.get(INFO, self.info_id)["detail"], NEW)
        lines = self.conn.execute("SELECT * FROM core__sync_changes WHERE seq > ?", (before,)).fetchall()
        self.assertEqual([json.loads(r["patch"]) for r in lines], [{"detail": NEW}])
        self.assertNotIn(HELD_TEXT, self.log_text())
        history = [dict(r) for r in self.conn.execute(
            "SELECT actor, action FROM core__audit WHERE table_name = ? AND record_id = ?", (INFO, self.info_id))]
        self.assertEqual(history[-1], {"actor": "person", "action": "update"})  # the one checked write path
        done = self.page(client, response.headers["Location"])
        self.assertIn("Detail replaced", done)
        self.assertNotIn("data-sharing-held", self.page(client, "/settings/sharing"))
        # A second press of an old page changes nothing.
        response = self.post(client, self.replace_path(), text="Something else")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.store.get(INFO, self.info_id)["detail"], NEW)

    def test_a_list_kept_here_logs_nothing_even_when_replaced(self):
        client = self.client()  # the health list is not answered yet, so it stays on this computer (0145)
        self.make_held()
        self.assertEqual(self.post(client, self.replace_path(), text=NEW).status_code, 303)
        self.assertEqual(self.held_rows(), 0)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM core__sync_changes WHERE table_name = ?", (INFO,)).fetchone()[0], 0)

    def test_a_refused_code_is_not_echoed_and_nothing_is_saved(self):
        client = self.client()
        self.make_held()
        response = self.post(client, self.replace_path(), text="My PIN is 4821")
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 422)
        self.assertNotIn("4821", body)
        self.assertEqual(self.held_rows(), 1)

    def test_a_detail_that_is_not_held_or_cannot_be_held(self):
        client = self.client()
        text = self.page(client, self.replace_path())
        self.assertIn("data-held-none", text)
        self.assertNotIn(HELD_TEXT, text)
        response = self.post(client, self.replace_path(), text=NEW)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.store.get(INFO, self.info_id)["detail"], HELD_TEXT)
        self.assertEqual(client.get(f"/t/{INFO}/{self.info_id}/replace/kind",
                                    base_url="http://127.0.0.1:5161").status_code, 404)
        self.assertEqual(client.get(f"/t/{INFO}/999999/replace/detail",
                                    base_url="http://127.0.0.1:5161").status_code, 404)

    def test_the_page_fits_a_phone_and_has_no_script_of_its_own(self):
        template = (TEMPLATES / "held_detail.html").read_text(encoding="utf-8")
        self.assertNotIn("<script", template)
        self.assertNotIn("style=", template)
        self.assertIsNone(re.search(r"width:\s*\d{3,}px", template))
