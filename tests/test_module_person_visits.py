"""Tests for Person visits (decision 0181): Add a visit from a person's page, a private health list closed until Show, no helpers, a follow-up date that reminds no one, a record that still travels when its reason stays here, and bars that count visits per person (0281)."""
import io
import json
import re
import shutil
import zipfile
from datetime import date, timedelta

from support import ROOT, TempDirTestCase
from dashboard import __version__
from dashboard.core import db, export, helpers, modules, proposals, records, settings, startup, sync, watch
from dashboard.core import sync_sharing as sharing
from dashboard.web.app import create_app

PORT = 5181
BASE = f"http://127.0.0.1:{PORT}"
TABLE = "person_visits__visits"
PEOPLE = "people__people"
REASON = "Invented reason zebra 4410"
NOTES = "Invented note giraffe 7712"
KIND_WORDS = "Counsellor or psychologist"  # the label of the kind chosen below


class VisitsCase(TempDirTestCase):
    MODULES = ("people", "person_visits")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.rosa = self.store.create(PEOPLE, {"name": "Rosa Garcia", "lives_here": True})
        self.sofia = self.store.create(PEOPLE, {"name": "Sofia Garcia", "lives_here": True})
        self.clinic = self.store.create(PEOPLE, {"name": "Example clinician", "relationship": "professional"})

    def visit(self, **values):
        return self.store.create(TABLE, {"person": self.rosa, "day": "2026-11-20", "kind": "mental_health",
                                         "reason": REASON, "notes": NOTES, **values})

    def client(self):
        client = self.app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = self.app.config["CSRF_TOKEN"]
        return client

    def page(self, path, client=None, status=200):
        reply = (client or self.client()).get(path, base_url=BASE)
        self.assertEqual(reply.status_code, status, path)
        return reply.get_data(as_text=True)

    def export_text(self):
        raw = export.build(self.conn, self.registry, __version__)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            return "\n".join(archive.read(n).decode("utf-8", "replace") for n in archive.namelist())


class AddAVisitTests(VisitsCase):
    def test_the_module_loads_as_a_private_health_list_that_needs_people(self):
        module = modules.load_module(ROOT / "modules" / "person_visits")
        self.assertEqual((module.requires, module.outbound_hosts), (["people"], []))
        table = module.tables["visits"]
        self.assertEqual((table.private, table.health, table.suggestions), (True, True, False))
        self.assertEqual(table.columns["follow_up"].type, "date")  # a date only: no reminder, no done state

    def test_a_persons_page_offers_add_a_visit_and_the_form_has_that_person_chosen(self):
        client = self.client()
        page = self.page(f"/t/{PEOPLE}/{self.rosa}", client)
        href = f"/t/{TABLE}/new?person={self.rosa}"
        self.assertIn(f'href="{href}"', page)
        self.assertIn("Add a visit", page)
        form = self.page(href, client)
        selected = re.search(r'<option value="(\d+)"[^>]*selected', form)
        self.assertIsNotNone(selected)
        self.assertEqual(selected.group(1), str(self.rosa))
        self.assertIn(f'name="back" value="/t/{PEOPLE}/{self.rosa}"', form)  # Save goes back to that person
        self.assertNotIn("new?seen_by=", page, "one button, for the person who went")

    def test_saving_from_that_form_adds_the_visit_for_that_person_and_goes_back_to_them(self):
        client = self.client()
        reply = client.post(f"/t/{TABLE}/new?person={self.sofia}", base_url=BASE, data={
            "_csrf": client.csrf, "person": str(self.sofia), "day": "2026-11-20", "kind": "gp",
            "reason": "Routine appointment", "back": f"/t/{PEOPLE}/{self.sofia}"})
        self.assertIn(reply.status_code, (200, 302))
        saved = self.store.get(TABLE, 1)
        self.assertEqual((saved["person"], saved["kind"], saved["seen_by"], saved["follow_up"]),
                         (self.sofia, "gp", None, None))

    def test_a_clinician_page_does_not_start_a_visit_for_who_they_saw(self):
        page = self.page(f"/t/{PEOPLE}/{self.clinic}")
        self.assertNotIn("seen_by=", page)
        self.assertNotIn("(who they saw)", page)

    def test_the_button_leaves_no_private_word_in_an_address_and_is_gone_when_the_module_is_off(self):
        self.visit()
        page = self.page(f"/t/{PEOPLE}/{self.rosa}")
        for private in (REASON, NOTES, KIND_WORDS):
            self.assertNotIn(private, page)
        settings.set_module_enabled(self.conn, "person_visits", False)
        self.assertNotIn("Add a visit", self.page(f"/t/{PEOPLE}/{self.rosa}"))

    def test_deleting_a_person_who_has_visits_is_refused_and_a_clinician_just_clears(self):
        visit = self.visit(seen_by=self.clinic)
        with self.assertRaises(records.ValidationError):
            self.store.delete(PEOPLE, self.rosa)
        self.store.delete(PEOPLE, self.clinic)
        self.assertIsNone(self.store.get(TABLE, visit)["seen_by"])


class ClosedUntilShowTests(VisitsCase):
    def setUp(self):
        super().setUp()
        self.entry = self.visit(seen_by=self.clinic, follow_up="2027-03-14")

    def secrets(self):
        return (REASON, NOTES, KIND_WORDS, "Example clinician")

    def test_every_page_before_show_holds_none_of_the_private_words(self):
        client = self.client()
        paths = ["/", "/attention", f"/t/{TABLE}", f"/t/{TABLE}/{self.entry}", f"/t/{PEOPLE}/{self.rosa}",
                 f"/timeline/{PEOPLE}/{self.rosa}", f"/timeline/{PEOPLE}/{self.rosa}?show=1", "/settings/export"]
        for module in self.report.loaded:
            paths += [f"/sheet/{module.name}/{sheet['name']}" for sheet in module.sheets]
        for path in paths:
            text = self.page(path, client)
            for private in (REASON, NOTES, KIND_WORDS):
                self.assertNotIn(private, text, (path, private))
            title = re.search(r"<title>(.*?)</title>", text, re.S).group(1)
            for private in (REASON, NOTES, KIND_WORDS, "Example clinician"):
                self.assertNotIn(private, title, path)
        # the clinician's name appears on the visit's own page only after Show
        self.assertNotIn("Example clinician", self.page(f"/t/{TABLE}", client))
        self.assertNotIn("Example clinician", self.page(f"/timeline/{PEOPLE}/{self.rosa}", client))

    def test_the_person_timeline_says_only_how_many_until_show_then_the_kind_but_never_the_reason(self):
        self.visit(day="2026-11-20")
        client = self.client()
        path = f"/timeline/{PEOPLE}/{self.rosa}"
        before = self.page(path, client)
        self.assertRegex(before, r"2 visits recorded on")
        reply = client.post(path, base_url=BASE, data={"_csrf": client.csrf})
        self.assertEqual(reply.status_code, 200)
        shown = reply.get_data(as_text=True)
        self.assertIn(KIND_WORDS, shown)
        for never in (REASON, NOTES):
            self.assertNotIn(never, shown)
        self.assertNotIn(KIND_WORDS, self.page(path, client), "a new request is closed again")

    def test_the_visits_own_words_wait_behind_show_and_reload_closes_them(self):
        client = self.client()
        page = self.page(f"/t/{TABLE}/{self.entry}", client)
        self.assertNotIn(REASON, page)
        reveal = client.post(f"/t/{TABLE}/{self.entry}/reveal", base_url=BASE, headers={"Accept": "application/json"},
                             data={"column": "reason", "_csrf": client.csrf}).get_json()
        self.assertEqual(reveal["value"], REASON)
        self.assertNotIn(REASON, self.page(f"/t/{TABLE}/{self.entry}", client))

    def test_a_helper_cannot_see_or_suggest_visits_even_when_given_the_module(self):
        helper, key = helpers.issue(self.conn, self.data, "Care helper", "suggest", ["people", "person_visits"])
        self.assertNotIn(TABLE, helpers.allowed_registry(self.registry, helper))
        with self.assertRaises(proposals.ProposalError) as caught:
            proposals.submit(self.conn, self.registry, helper, {
                "request_key": "v1", "why": "Invented.",
                "entries": [{"table": TABLE, "values": {"person": self.rosa, "day": "2026-11-20", "kind": "gp",
                                                         "reason": "x"}}]})
        self.assertEqual(caught.exception.code, "not_found")
        client, auth = self.client(), {"Authorization": f"Bearer {key}"}
        self.assertNotIn(TABLE, client.get("/api/v1/tables", base_url=BASE, headers=auth).get_data(as_text=True))
        self.assertEqual(client.get(f"/api/v1/tables/{TABLE}/records", base_url=BASE, headers=auth).status_code, 404)
        guide = client.get("/api/v1/guide", base_url=BASE, headers=auth).get_data(as_text=True)
        for words in (TABLE, "Visits", "visits"):
            self.assertNotIn(words, guide)
        self.assertNotIn('value="person_visits"', self.page("/settings/connections", client))

    def test_the_ordinary_export_leaves_visits_out_and_says_so(self):
        text = self.export_text()
        for private in (REASON, NOTES, "2027-03-14"):
            self.assertNotIn(private, text)
        self.assertIn("Whole lists left out because every record in them is private history: Visits", text)


class FollowUpTests(VisitsCase):
    def test_a_follow_up_date_is_saved_as_a_date_and_creates_no_reminder_or_gap(self):
        past = (date.today() - timedelta(days=40)).isoformat()
        visit = self.visit(follow_up=past)
        self.assertEqual(self.store.get(TABLE, visit)["follow_up"], past)
        self.assertEqual([g for g in watch.gaps(self.conn, self.registry) if g.table == TABLE], [])
        self.assertEqual([i for i in watch.expiring(self.conn, self.registry) if TABLE in str(i)], [])
        client = self.client()
        for path in ("/", "/attention", "/things-to-do"):
            reply = client.get(path, base_url=BASE)
            if reply.status_code == 200:
                text = reply.get_data(as_text=True)
                self.assertNotIn(past, text, path)
                self.assertNotIn("Go back by", text, path)
        self.assertIn("can show a count on Needs attention if you choose", (ROOT / "modules" / "person_visits" / "labels.toml").read_text(encoding="utf-8"))

    def test_a_later_visit_changes_nothing_about_an_earlier_follow_up(self):
        first = self.visit(day="2026-10-01", follow_up="2026-11-01")
        before = dict(self.store.get(TABLE, first))
        self.visit(day="2026-11-20")
        self.assertEqual(dict(self.store.get(TABLE, first)), before)
        self.assertEqual(self.store.get(TABLE, first)["follow_up"], "2026-11-01")


class SharingTests(VisitsCase):
    def lines(self):
        return [e for e in sync.changes(self.conn, limit=10_000) if e["table_name"] == TABLE]

    def test_the_list_stays_on_this_computer_until_the_household_answers(self):
        self.visit()
        self.assertEqual(self.lines(), [])
        self.assertEqual([r for r in sync.snapshot(self.conn, self.registry)["records"] if r["table"] == TABLE], [])
        self.assertIn(TABLE, [name for name, info in self.registry.items() if info.table.health])
        self.assertIn("Share them or keep them here?", self.page("/settings/sharing"))

    def assert_valid_line(self, line, kept):
        """A travelling record is whole: every required field is either in it or named as kept on this computer,
        so a receiving computer is told what is missing and why, and nothing is dropped silently."""
        info = self.registry[TABLE]
        required = {c.name for c in info.table.columns.values() if c.required}
        self.assertEqual(required - set(line["patch"]) - set(line["withheld"]), set())
        self.assertEqual(set(line["withheld"]) & set(line["patch"]), set())
        self.assertTrue(set(kept) <= set(line["withheld"]))
        for name in kept:
            self.assertNotIn(name, line["patch"])

    def test_a_record_whose_required_reason_stays_here_travels_with_the_reason_named_as_withheld(self):
        sharing.apply(self.conn, self.registry, {TABLE: "shared", f"{TABLE}.reason": "local"})
        entry = self.visit(follow_up="2027-03-14")
        self.store.update(TABLE, entry, {"day": "2026-11-21"})
        lines = self.lines()
        self.assertEqual([l["action"] for l in lines], ["create", "update"])
        self.assertTrue(self.registry[TABLE].table.columns["reason"].required)
        self.assert_valid_line(lines[0], ["reason"])  # a create carries every field; a change only the changed ones
        self.assertNotIn("reason", lines[1]["patch"])
        patch = lines[0]["patch"]
        self.assertEqual((patch["kind"], patch["day"], patch["follow_up"]), ("mental_health", "2026-11-20", "2027-03-14"))
        copy = [r for r in sync.snapshot(self.conn, self.registry)["records"] if r["table"] == TABLE]
        self.assertEqual(len(copy), 1)
        self.assertIn("reason", copy[0]["withheld"])
        self.assertNotIn("reason", copy[0]["values"])
        self.assertEqual(self.store.get(TABLE, entry)["reason"], REASON)  # still kept here, unchanged
        self.assertNotIn(REASON, json.dumps(lines) + json.dumps(copy))

    def test_sharing_but_not_the_private_details_keeps_reason_and_notes_here_and_the_record_stays_whole(self):
        sharing.apply(self.conn, self.registry, {TABLE: "shared_not_private"})
        self.visit()
        (line,) = self.lines()
        self.assert_valid_line(line, ["reason", "notes"])
        text = json.dumps(line)
        self.assertNotIn(REASON, text)
        self.assertNotIn(NOTES, text)
        self.assertEqual(sync.check(self.conn, self.registry), [])
        self.assertEqual(sync.unreviewed(self.registry), [])

    def test_sharing_in_full_sends_the_visit_and_keeping_them_here_cleans_what_waits(self):
        sharing.apply(self.conn, self.registry, {TABLE: "shared"})
        self.visit()
        self.assertEqual(len(self.lines()), 1)
        sharing.apply(self.conn, self.registry, {TABLE: "local"})
        self.assertEqual(self.lines(), [])


class VisitBarsTests(VisitsCase):
    def test_bars_count_each_persons_visits_and_never_say_why_or_name_anyone(self):
        self.visit()
        self.visit(day="2026-12-02")
        self.visit(day="2026-12-05", person=self.sofia)
        client = self.client()
        person = self.page(f"/t/{PEOPLE}/{self.rosa}", client)
        self.assertIn(f"/bars/{TABLE}/visits?subject={self.rosa}", person)
        page = self.page(f"/bars/{TABLE}/visits?subject={self.rosa}&end=2026-12-31", client)
        words = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", " ", page, flags=re.S)))
        self.assertIn("2 visits recorded", words)
        self.assertIn("November 2026: 1", words)
        for secret in ("Rosa", "Sofia", REASON, NOTES, KIND_WORDS):
            self.assertNotIn(secret, page)

