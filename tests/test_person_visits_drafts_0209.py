"""Tests for decision 0209 (part 2): Lane B's Doctor and other visits draft as regression checks: every surface before and after Show, helpers and imports refused, sharing asked first, full numbers refused, Go back by never closed or reminded, and loading twice."""
import io
import re

from support import ROOT
from dashboard.core import helpers, records, startup, sync
from dashboard.core import sync_sharing as sharing
from test_module_person_visits import BASE, KIND_WORDS, NOTES, PEOPLE, REASON, TABLE, VisitsCase

FOLLOW_UP = "2026-10-15"  # an invented Go back by date, already past on the tests' day
CLINIC = "Example clinician"


def no_style(text: str) -> str:
    return re.sub(r"<style.*?</style>", "", text, flags=re.S)


class EverySurfaceTests(VisitsCase):
    """Checks 2 to 4: a unique invented marker in each text field, looked for in the whole HTML of every surface."""

    def setUp(self):
        super().setUp()
        self.entry = self.visit(seen_by=self.clinic, follow_up=FOLLOW_UP)
        self.helper, self.key = helpers.issue(self.conn, self.data, "Care helper", "suggest", ["people", "person_visits"])

    def surfaces(self):
        paths = ["/", "/attention", "/to-do", "/to-do/week", "/to-do/month", "/to-do/no-date", "/review",
                 "/settings/export", f"/t/{PEOPLE}", f"/t/{PEOPLE}/{self.rosa}", f"/t/{PEOPLE}/{self.rosa}?print=1",
                 f"/timeline/{PEOPLE}/{self.rosa}", f"/timeline/{PEOPLE}/{self.rosa}?print=1", f"/t/{TABLE}",
                 f"/t/{TABLE}/{self.entry}"]
        for module in self.report.loaded:
            paths += [f"/sheet/{module.name}/{sheet['name']}" for sheet in module.sheets]
        return paths

    def test_before_show_no_surface_holds_the_kind_reason_notes_clinician_or_go_back_by(self):
        client = self.client()
        for path in self.surfaces():
            reply = client.get(path, base_url=BASE)
            if reply.status_code == 404:
                continue
            self.assertEqual(reply.status_code, 200, path)
            text = no_style(reply.get_data(as_text=True))
            for private in (REASON, NOTES, KIND_WORDS, FOLLOW_UP, "15/10/26"):
                self.assertNotIn(private, text, (path, private))
            if path not in (f"/t/{PEOPLE}",):  # the clinician is a person in People, listed there by name
                self.assertNotIn(CLINIC, text, path)

    def test_after_show_on_the_timeline_only_the_kind_appears_and_other_surfaces_stay_closed(self):
        client = self.client()
        shown = client.post(f"/timeline/{PEOPLE}/{self.rosa}", base_url=BASE, data={"_csrf": client.csrf})
        text = shown.get_data(as_text=True)
        self.assertIn(KIND_WORDS, text)
        for private in (REASON, NOTES, FOLLOW_UP, CLINIC):
            self.assertNotIn(private, no_style(text))
        for path in ("/", "/attention", "/to-do", f"/t/{PEOPLE}/{self.rosa}"):  # Show is for that one page only
            later = no_style(client.get(path, base_url=BASE).get_data(as_text=True))
            for private in (REASON, NOTES, KIND_WORDS, FOLLOW_UP):
                self.assertNotIn(private, later, path)

    def test_a_helper_key_finds_nothing_of_a_visit_anywhere_it_can_read(self):
        client, auth = self.client(), {"Authorization": f"Bearer {self.key}"}
        for path in ("/api/v1/tables", "/api/v1/guide", "/api/v1/attention", "/api/v1/me",
                     f"/api/v1/tables/{PEOPLE}/records", f"/api/v1/tables/{PEOPLE}/records/{self.rosa}",
                     f"/api/v1/tables/{PEOPLE}/records?q=zebra"):
            reply = client.get(path, base_url=BASE, headers=auth)
            text = reply.get_data(as_text=True)
            for private in (REASON, NOTES, KIND_WORDS, FOLLOW_UP, TABLE):
                self.assertNotIn(private, text, path)
        for path in (f"/api/v1/tables/{TABLE}/records", f"/api/v1/tables/{TABLE}/records/{self.entry}"):
            self.assertEqual(client.get(path, base_url=BASE, headers=auth).status_code, 404, path)
        sent = client.post("/api/v1/proposals", base_url=BASE, headers=auth, json={
            "request_key": "v9", "why": "Invented.", "entries": [{"table": TABLE, "values": {
                "person": self.rosa, "day": "2026-11-21", "kind": "gp", "reason": "Invented check-up"}}]})
        self.assertEqual(sent.status_code, 404)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 0)

    def test_a_spreadsheet_import_and_bring_in_refuse_visits(self):
        client = self.client()
        choose = client.get("/settings/import", base_url=BASE).get_data(as_text=True)
        self.assertNotIn(f'value="{TABLE}"', choose)
        self.assertIn("Visits is filled in on its own screens only", choose)
        upload = client.post("/settings/import", base_url=BASE, content_type="multipart/form-data", data={
            "_csrf": client.csrf, "table": TABLE,
            "file": (io.BytesIO(b"person,day,kind,reason\n1,2026-11-21,gp,Invented\n"), "visits.csv")})
        self.assertEqual(upload.status_code, 400)
        self.assertEqual(client.get(f"/bring-in/{TABLE}", base_url=BASE).status_code, 404)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0], 1)


class SharingAskedFirstTests(VisitsCase):
    """Check 8: Keep them here, then Share them declined, then confirmed, then Undo, for Visits itself."""

    def lines(self):
        return [e for e in sync.changes(self.conn, limit=10_000) if e["table_name"] == TABLE]

    def post(self, client, path, **data):
        return client.post(path, base_url=BASE, data=dict(data, _csrf=client.csrf))

    def test_keep_them_here_sends_nothing_now_or_for_a_visit_added_later(self):
        self.visit()
        client = self.client()
        self.assertEqual(self.post(client, "/settings/sharing/answer", answer=f"{TABLE}:local").status_code, 303)
        self.visit(day="2026-11-21")
        self.assertEqual(self.lines(), [])
        self.assertEqual([r for r in sync.snapshot(self.conn, self.registry)["records"] if r["table"] == TABLE], [])

    def test_share_them_asks_first_a_decline_changes_nothing_a_yes_sends_and_undo_asks_again(self):
        client = self.client()
        asked = self.post(client, "/settings/sharing/answer", answer=f"{TABLE}:shared").get_data(as_text=True)
        self.assertIn("Start sharing these private things?", asked)
        self.assertIn("Visits", asked)
        self.assertEqual(sharing.current(self.conn, self.registry)[TABLE], sharing.ASK)
        want = {f"want:{TABLE}": "shared", f"was:{TABLE}": sharing.ASK}
        self.assertEqual(self.post(client, "/settings/sharing/confirm", **want).status_code, 303)  # no "yes"
        self.assertEqual(sharing.current(self.conn, self.registry)[TABLE], sharing.ASK)
        self.visit(day="2026-11-21")
        self.assertEqual(self.lines(), [])
        self.assertEqual(self.post(client, "/settings/sharing/confirm", confirm="yes", **want).status_code, 303)
        self.assertEqual(sharing.current(self.conn, self.registry)[TABLE], "shared")
        self.visit(day="2026-11-22")
        (line,) = self.lines()
        self.assertEqual(line["patch"]["day"], "2026-11-22")
        (entry,) = sharing.history(self.conn)
        self.assertEqual(self.post(client, "/settings/sharing/undo", entry=str(entry["id"])).status_code, 303)
        self.assertEqual(sharing.current(self.conn, self.registry)[TABLE], sharing.ASK)
        self.assertEqual(self.lines(), [])


class FullNumbersTests(VisitsCase):
    """Check 10: a full card or Medicare number in Why or Notes is refused with the 0141 words; a short reason saves."""

    def test_a_full_card_number_or_health_card_number_is_refused_and_an_ordinary_reason_saves(self):
        for column, text in (("reason", "Paid with 4111 1111 1111 1111"), ("notes", "Card 4111-1111-1111-1111 used"),
                             ("notes", "Medicare number 2123 45670 1")):
            with self.assertRaises(records.ValidationError) as caught:
                self.visit(**{column: text})
            said = caught.exception.problems[column]
            self.assertRegex(said, r"never keeps (card|ID) numbers")
            self.assertNotIn("4111", said)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0], 0)
        saved = self.visit(reason="Check-up", notes="")
        self.assertEqual(self.store.get(TABLE, saved)["reason"], "Check-up")
        help_words = (ROOT / "modules" / "person_visits" / "labels.toml").read_text(encoding="utf-8")
        self.assertNotIn("detect", help_words)  # the help never promises to find every pasted result


class GoBackByTests(VisitsCase):
    """Check 11: a Go back by date in the past is only a saved date; a later visit closes nothing and nothing blames."""

    def test_a_past_go_back_by_stays_on_its_visit_and_a_later_visit_closes_nothing_and_nothing_blames(self):
        first = self.visit(day="2026-09-01", follow_up=FOLLOW_UP)
        kept = dict(self.store.get(TABLE, first))
        later = self.visit(day="2026-10-20", kind="gp", reason="Invented follow up visit")
        self.store.update(TABLE, later, {"reason": "Invented follow up visit, changed"})
        self.store.delete(TABLE, later)
        self.store.restore(TABLE, later)
        self.assertEqual(dict(self.store.get(TABLE, first)), kept)
        client = self.client()
        for path in ("/", "/attention", "/to-do", "/to-do/week", f"/t/{PEOPLE}/{self.rosa}",
                     f"/timeline/{PEOPLE}/{self.rosa}", f"/t/{TABLE}", f"/t/{TABLE}/{first}"):
            text = no_style(client.get(path, base_url=BASE).get_data(as_text=True)).lower()
            for phrase in ("it does not mean anything was missed", "a late task shows once"):
                text = text.replace(phrase, "")
            for word in ("overdue", "missed", "go back soon", "due back"):
                self.assertNotIn(word, text, (path, word))
            self.assertIsNone(re.search(r"\blate\b", text), path)
        attention = client.get("/attention", base_url=BASE).get_data(as_text=True)
        self.assertNotIn("Go back by", attention)
        shown = client.post(f"/t/{TABLE}/{first}/reveal", base_url=BASE, headers={"Accept": "application/json"},
                            data={"column": "reason", "_csrf": client.csrf})
        self.assertEqual(shown.status_code, 200)


class LoadedTwiceTests(VisitsCase):
    """Checks 1 and 12: the module's migration makes only its own table, and starting again keeps every visit."""

    def test_the_migration_creates_only_the_visits_table_and_a_second_start_keeps_every_row(self):
        sql = "\n".join(p.read_text(encoding="utf-8") for p in
                        sorted((ROOT / "modules" / "person_visits" / "migrations").glob("*.sql")))
        self.assertEqual(set(re.findall(r"CREATE TABLE (\w+)", sql)), {TABLE})
        self.assertIsNone(re.search(r"^\s*(ALTER|DROP|INSERT|UPDATE|DELETE)\b", sql, re.M))
        entry = self.visit(seen_by=self.clinic, follow_up=FOLLOW_UP)
        before = dict(self.store.get(TABLE, entry))
        again = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(again.module_problems, {})
        self.assertEqual(dict(self.store.get(TABLE, entry)), before)
        people = self.conn.execute(f"SELECT COUNT(*) FROM {PEOPLE} WHERE deleted_at IS NULL").fetchone()[0]
        self.assertEqual(people, 3)

    def test_the_garcia_example_has_two_visits_and_one_has_a_go_back_by_date(self):
        text = (ROOT / "examples" / "households" / "garcia.toml").read_text(encoding="utf-8")
        block = text[text.index("[[person_visits.visits]]"):]
        self.assertEqual(text.count("[[person_visits.visits]]"), 2)
        self.assertEqual(len(re.findall(r"^follow_up\s*=", block, re.M)), 1)
