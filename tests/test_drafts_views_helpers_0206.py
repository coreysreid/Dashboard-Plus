"""Tests for decision 0206: Lane B's My views and helper drafts as regression checks, for the criteria no earlier test proved: views kept apart from arranged pages and out of exports and sync, records corrected under a view, a private panel changed without naming its record, Show only by a pressed button, and a turned-off helper's suggestions, a rejected row and a retry."""
import io
import json
import re
import shutil
import zipfile

from support import ROOT, TempDirTestCase
from test_my_views_0155 import BASE, DOSES, INFO, SECRET, TREATMENTS, WEIGHS, ViewsTestCase
from dashboard.core import db, export, helpers, my_views, page_layouts, proposals, records, settings, startup
from dashboard.core.schema import target_table
from dashboard.web import my_view_panels as panels
from dashboard.web.app import create_app


def main(page: str) -> str:
    """Only the page's own content: the menu and footer are the same on every page."""
    return page.split("<main>", 1)[1].split("</main>", 1)[0] if "<main>" in page else page


class ViewStorageTests(ViewsTestCase):
    """My views ACCEPTANCE 1, 5, 6 and 15."""

    def test_a_view_and_an_arranged_record_page_are_stored_apart(self):
        layout_page = page_layouts.record_kind("pets__pets")
        defaults = [("summary", 2), ("details", 1), ("history", 1)]
        page_layouts.change(self.conn, layout_page, defaults, "details", move="earlier")
        layout_before = page_layouts.saved(self.conn, layout_page)
        view = self.make()
        self.chart(view)
        self.post(f"/views/{view}/edit", {"name": "Rex at a glance"})
        self.assertEqual(page_layouts.saved(self.conn, layout_page), layout_before)
        view_before = my_views.get(self.conn, view)
        page_layouts.change(self.conn, layout_page, defaults, "history", hidden=True)
        page_layouts.reset(self.conn, layout_page, defaults)
        self.assertEqual(my_views.get(self.conn, view), view_before)

    def test_a_corrected_deleted_and_restored_weigh_in_changes_the_view_at_once(self):
        weigh = self.store.create(WEIGHS, {"pet": self.rex, "day": "2026-11-19", "weight": 31.7})
        view = self.make()
        self.chart(view)
        self.assertIn("31.7", self.page(f"/views/{view}", self.web))
        self.store.update(WEIGHS, weigh, {"weight": 31.6})
        page = self.page(f"/views/{view}", self.web)
        self.assertIn("31.6", page)
        self.assertNotIn("31.7", page, "a view keeps choices, never a value")
        self.store.delete(WEIGHS, weigh)
        self.assertNotIn("31.6", self.page(f"/views/{view}", self.web))
        self.store.restore(WEIGHS, weigh)
        self.assertIn("31.6", self.page(f"/views/{view}", self.web))
        self.assertNotIn("31.", json.dumps(my_views.get(self.conn, view)["panels"]))

    def test_a_part_switched_off_and_on_shows_the_same_record_again(self):
        view = self.make()
        self.chart(view)
        self.conn.execute("UPDATE core__modules SET enabled = 0 WHERE name = 'pets'")
        self.assertIn(my_views.OFF, self.page(f"/views/{view}", self.web))
        self.conn.execute("UPDATE core__modules SET enabled = 1 WHERE name = 'pets'")
        page = self.page(f"/views/{view}", self.web)
        self.assertNotIn(my_views.OFF, page)
        self.assertIn("Recorded weights · Rex", page)
        self.assertEqual(my_views.get(self.conn, view)["panels"][0]["subject"]["id"], self.rex)

    def test_a_view_never_travels_in_the_export_or_the_change_log(self):
        hidden = "Example Child doses"
        view = self.make(hidden, on_home=True)
        self.table(view, columns=("recipient",), table=DOSES, sort="id|1")
        zipped = export.build(self.conn, self.registry, "0.0.0")
        with zipfile.ZipFile(io.BytesIO(zipped)) as archive:
            for name in archive.namelist():
                self.assertNotIn(hidden, archive.read(name).decode("utf-8", "replace"), name)
                self.assertNotIn("core__views", name)
        logged = {r[0] for r in self.conn.execute("SELECT DISTINCT table_name FROM core__sync_changes")}
        self.assertNotIn("core__views", logged)


class ViewPrivacyTests(ViewsTestCase):
    """My views ACCEPTANCE 10 to 13 and SCREENS.md "Make a simple table"."""

    def dose(self):
        return self.store.create(DOSES, {"recipient": self.rosa, "medication": self.med,
                                         "given_at": "2026-11-20T08:00:00"})

    def test_a_private_or_unsafe_filter_or_sort_is_refused_and_nothing_is_saved(self):
        view = self.make()
        for form in ({"filter": f"detail|is|{SECRET}"}, {"sort": "detail|1"}, {"filter": "kind|before|7"},
                     {"filter": "kind|is|medication|kind|is|other"}, {"column": ["kind", "detail; DROP TABLE x"]},
                     {"page_size": "100000", "column": ["kind", "nope"]}):
            data = {"source": f"table:{INFO}:", "column": ["kind"], "sort": "id|1", **form}
            page = self.add(view, status=400, **data).get_data(as_text=True)
            self.assertNotIn("DROP TABLE", page)
            self.assertNotIn(SECRET, page)
        self.assertEqual(my_views.get(self.conn, view)["panels"], [])
        # A link into a private list is never offered as a filter of any list.
        for info in self.registry.values():
            for token, _words in panels.filter_choices(self.store, info):
                column = token.split("|")[0]
                if column and info.table.columns[column].type == "link":
                    target = target_table(info.module.name, info.table.columns[column])
                    self.assertFalse(self.registry[target].table.private, token)

    def test_changing_a_private_table_never_names_the_record_its_filter_picks(self):
        self.dose()
        view = self.make("Doses", on_home=True)
        self.table(view, columns=("given_at",), table=DOSES, sort="given_at|1", filter=f"recipient|is|{self.rosa}")
        change = self.page(f"/views/{view}/add?panel=0", self.web)
        selected = re.search(r'<select id="filter".*?</select>', change, re.S).group(0)
        chosen = re.search(r'<option value="([^"]*)" selected>([^<]*)</option>', selected)
        self.assertEqual(chosen.group(1), "kept")
        self.assertNotIn("Rosa", chosen.group(2))
        # Saving the change keeps the hidden filter exactly as it was.
        self.add(view, panel="0", source=f"table:{DOSES}:", column=["given_at", "recipient"], filter="kept",
                 sort="given_at|1")
        saved = my_views.get(self.conn, view)["panels"][0]
        self.assertEqual((saved["columns"], saved["filter"]["column"], saved["filter"]["value"]),
                         (["given_at", "recipient"], "recipient", str(self.rosa)))
        # "kept" means nothing on a new panel, and nothing on a public list.
        self.add(view, source=f"table:{DOSES}:", column=["given_at"], filter="kept", sort="id|1", status=400)
        self.assertEqual(len(my_views.get(self.conn, view)["panels"]), 1)

    def test_changing_a_private_display_never_names_who_it_is_about(self):
        self.dose()
        source = next(s for s in panels.display_sources(self.registry) if s["table"] == DOSES
                      and s["kind"] == "calendar")
        view = self.make("Doses calendar")
        self.add(view, source=source["id"], subject=self.rosa, period="this")
        change = self.page(f"/views/{view}/add?panel=0", self.web)
        chosen = re.search(r'<select id="subject".*?<option value="([^"]*)" selected>([^<]*)</option>', change, re.S)
        self.assertEqual(chosen.group(1), "kept")
        self.assertNotIn("Rosa", chosen.group(2))
        self.add(view, panel="0", source=source["id"], subject="kept", period="last")
        saved = my_views.get(self.conn, view)["panels"][0]
        self.assertEqual((saved["subject"]["id"], saved["period"]), (self.rosa, "last"))
        self.assertTrue(saved["subject"]["gid"])
        # A public display is still changed by name, as before.
        weights = self.make()
        self.chart(weights)
        change = self.page(f"/views/{weights}/add?panel=0", self.web)
        self.assertRegex(change, r'<option value="%d" selected>Rex</option>' % self.rex)
        self.assertNotIn('value="kept"', change)

    def test_show_only_by_a_pressed_button_with_the_session_check(self):
        self.dose()
        view = self.make("Doses")
        self.table(view, columns=("recipient", "given_at"), table=DOSES, sort="id|1")
        self.assertEqual(self.web.get(f"/views/{view}/show", base_url=BASE).status_code, 405)
        wrong = self.web.post(f"/views/{view}/show", data={"_csrf": "not-the-token"}, base_url=BASE)
        self.assertEqual(wrong.status_code, 400)
        self.assertNotIn("Rosa Garcia", wrong.get_data(as_text=True))
        shown = self.post(f"/views/{view}/show", status=200)
        self.assertEqual(shown.headers["Cache-Control"], "no-store")
        self.assertIn("Rosa Garcia", main(shown.get_data(as_text=True)))
        for path in (f"/views/{view}", f"/views/{view}?show=1", f"/views/{view}?shown=1"):
            self.assertNotIn("Rosa Garcia", main(self.page(path, self.web)), path)
        self.assertNotIn("show", json.dumps(my_views.get(self.conn, view)), "no Show is ever saved")


HELPER_WHY = "Copied from a made-up receipt"


class HelperDraftTests(TempDirTestCase):
    """Helpers ACCEPTANCE 1, 4 and 6 and REVIEW_WORDS: a turned-off key, a rejected row and a retry."""

    def setUp(self):
        super().setUp()
        shutil.copytree(ROOT / "modules" / "stock", self.tmp / "modules" / "stock")
        self.data = self.tmp / "data"
        report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        self.app = create_app("shutdown-token", lambda: None, report, data_dir=self.data, session_key="session-key")
        self.app.config["PORT"] = 5149
        self.client = self.app.test_client()
        self.client.get("/?key=session-key", base_url=BASE)
        self.registry = records.build_registry(report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.helper, self.key = helpers.issue(self.conn, self.data, "Receipt helper", "suggest", ["stock"])

    def body(self, key="receipt-1"):
        return {"request_key": key, "why": HELPER_WHY,
                "entries": [{"table": "stock__places", "values": {"name": "Garage"}},
                            {"table": "stock__places", "values": {"name": "Shed"}}]}

    def api(self, path):
        return self.client.get(path, base_url=BASE, headers={"Authorization": f"Bearer {self.key}"})

    def decide(self, proposal_id, what):
        response = self.client.post(f"/review/{proposal_id}/{what}", data={"_csrf": self.app.config["CSRF_TOKEN"]},
                                    base_url=BASE)
        self.assertEqual(response.status_code, 302)

    def places(self):
        return sorted(r[0] for r in self.conn.execute("SELECT name FROM stock__places WHERE deleted_at IS NULL"))

    def test_a_rejected_row_stays_rejected_on_a_retry_and_nothing_is_added_twice(self):
        first, _ = proposals.submit(self.conn, self.registry, self.helper, self.body())
        garage, shed = (p["id"] for p in first["proposals"])
        self.decide(garage, "reject")
        again, fresh = proposals.submit(self.conn, self.registry, self.helper, self.body())
        self.assertFalse(fresh, "the same request key returns the first answer")
        self.assertEqual(again["batch_id"], first["batch_id"])
        self.assertEqual([p["status"] for p in again["proposals"]], ["rejected", "pending"])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 2)
        detail = self.api(f"/api/v1/batches/{first['batch_id']}").get_json()
        self.assertEqual(detail["proposals"][0]["outcome"], "Rejected by the household. Nothing was added.")
        self.decide(shed, "accept")
        self.assertEqual(self.places(), ["Shed"])

    def test_a_turned_off_helpers_suggestions_still_wait_for_a_person_and_its_key_reads_nothing(self):
        first, _ = proposals.submit(self.conn, self.registry, self.helper, self.body())
        garage, shed = (p["id"] for p in first["proposals"])
        helpers.turn_off(self.conn, self.data, self.helper.id)
        review = self.client.get("/review", base_url=BASE).get_data(as_text=True)
        self.assertIn("This connection's access is off. Its earlier suggestions still need your decision.", review)
        for path in ("/api/v1/me", f"/api/v1/batches/{first['batch_id']}", "/api/v1/batches"):
            self.assertEqual(self.api(path).status_code, 401, path)
        self.decide(garage, "accept")
        self.decide(shed, "reject")
        self.assertEqual(self.places(), ["Garage"])
        added = self.conn.execute("SELECT actor FROM core__audit WHERE table_name = 'stock__places' "
                                  "AND action = 'create'").fetchall()
        self.assertEqual([r[0] for r in added], ["agent:receipt-helper"], "history names who suggested it")
        self.assertEqual(proposals.pending_count(self.conn), 0)
