"""Tests for a page for each clinic or doctor (decision 0330): their visits newest first, who was seen only after Show, the empty words, no reason or notes, a link from the clinic's record and from a visit, and sharing and the stored lists unchanged."""
import re

from test_module_person_visits import BASE, NOTES, PEOPLE, REASON, TABLE, VisitsCase
from dashboard.core import sync
from dashboard.core import sync_sharing as sharing

SAW = "Rosa Garcia"


def words(page):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", " ", page, flags=re.S)))


class ClinicPageTests(VisitsCase):
    def shown(self, client, person=None):
        reply = client.post(f"/clinic/{person or self.clinic}", base_url=BASE, data={"_csrf": client.csrf})
        self.assertEqual(reply.status_code, 200)
        return reply.get_data(as_text=True)

    def test_the_page_lists_only_the_visits_where_they_were_seen_newest_first_after_show(self):
        self.visit(day="2026-10-02", seen_by=self.clinic)
        self.visit(day="2026-12-05", seen_by=self.clinic, person=self.sofia)
        self.visit(day="2026-11-11", seen_by=self.clinic)
        self.visit(day="2026-09-09")  # seen by nobody written down
        other = self.store.create(PEOPLE, {"name": "Another clinic", "relationship": "professional"})
        self.visit(day="2026-08-08", seen_by=other)
        gone = self.visit(day="2026-07-07", seen_by=self.clinic)
        self.store.delete(TABLE, gone)
        client = self.client()
        text = words(self.shown(client))
        order = [text.index(d) for d in ("05/12/26", "11/11/26", "02/10/26")]  # the household's day style
        self.assertEqual(order, sorted(order))
        self.assertIn("3 visits recorded.", text)
        for left_out in ("09/09/26", "08/08/26", "07/07/26"):
            self.assertNotIn(left_out, text)
        self.assertIn(SAW, text)
        self.assertIn("Sofia Garcia", text)

    def test_before_show_it_says_only_how_many_and_names_no_one(self):
        self.visit(seen_by=self.clinic)
        page = self.page(f"/clinic/{self.clinic}")
        text = words(page)
        self.assertIn("1 visit recorded.", text)
        self.assertIn("press Show", text)
        for private in (SAW, "20/11/26", "2026-11-20", REASON, NOTES):
            self.assertNotIn(private, page)
        self.assertNotIn("?show", page)

    def test_the_reason_notes_and_kind_are_never_on_the_page_even_after_show(self):
        self.visit(seen_by=self.clinic)
        client = self.client()
        shown = self.shown(client)
        for never in (REASON, NOTES, "Counsellor or psychologist"):
            self.assertNotIn(never, shown)
        self.assertNotIn(SAW, self.page(f"/clinic/{self.clinic}", client), "a new request is closed again")

    def test_a_clinic_with_no_visits_says_nothing_in_visits_yet_and_has_no_show(self):
        text = words(self.page(f"/clinic/{self.clinic}"))
        self.assertIn("Nothing in visits yet.", text)
        self.assertNotIn("Show", text)
        self.assertEqual(self.shown(self.client()).count("Nothing in visits yet."), 1)

    def test_the_page_is_not_found_for_a_missing_person_and_when_visits_are_switched_off(self):
        client = self.client()
        self.page("/clinic/9999", client, status=404)
        reply = client.post("/clinic/9999", base_url=BASE, data={"_csrf": client.csrf})
        self.assertEqual(reply.status_code, 404)

    def test_a_clinics_record_links_to_its_page_but_an_ordinary_person_does_not(self):
        client = self.client()
        self.assertIn(f'href="/clinic/{self.clinic}"', self.page(f"/t/{PEOPLE}/{self.clinic}", client))
        self.assertNotIn("/clinic/", self.page(f"/t/{PEOPLE}/{self.rosa}", client))
        self.store.create("people__roles", {"person": self.sofia, "role": "doctor"})
        self.assertIn(f'href="/clinic/{self.sofia}"', self.page(f"/t/{PEOPLE}/{self.sofia}", client))

    def test_the_link_holds_no_private_word_and_a_visit_links_to_it_only_after_show(self):
        entry = self.visit(seen_by=self.clinic)
        client = self.client()
        card = self.page(f"/t/{PEOPLE}/{self.clinic}", client)
        for private in (SAW, REASON, NOTES, "2026-11-20"):
            self.assertNotIn(private, card)
        self.assertNotIn("/clinic/", self.page(f"/t/{TABLE}/{entry}", client), "closed until Show")
        shown = client.post(f"/t/{TABLE}/{entry}/show", base_url=BASE, data={"_csrf": client.csrf})
        self.assertEqual(shown.status_code, 200)
        self.assertIn(f'href="/clinic/{self.clinic}"', shown.get_data(as_text=True))

    def test_nothing_is_stored_or_shared_differently(self):
        self.visit(seen_by=self.clinic)
        columns = {n: list(t.table.columns) for n, t in self.registry.items()}
        copy = sync.snapshot(self.conn, self.registry)
        self.page(f"/clinic/{self.clinic}")
        self.shown(self.client())
        self.assertEqual({n: list(t.table.columns) for n, t in self.registry.items()}, columns)
        self.assertEqual(sync.snapshot(self.conn, self.registry), copy)
        self.assertEqual(sync.check(self.conn, self.registry), [])
        self.assertEqual(sync.unreviewed(self.registry), [])
        sharing.apply(self.conn, self.registry, {TABLE: "local"})
        self.assertNotIn("/clinic", self.export_text())


class VisitsSwitchedOffTests(VisitsCase):
    MODULES = ("people",)

    def test_without_the_visits_module_there_is_no_page_and_no_link(self):
        self.page(f"/clinic/{self.clinic}", status=404)
        self.assertNotIn("/clinic/", self.page(f"/t/{PEOPLE}/{self.clinic}"))
