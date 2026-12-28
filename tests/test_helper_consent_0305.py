"""Tests that a helper uses health lists and access hints only with the household's own yes for it: off for every helper, taken back at once (decision 0305)."""
import json
import re
from datetime import date

import test_helpers_no_health_0301 as no_health
from support import ROOT, TempDirTestCase
from dashboard.core import backups, db, helpers, migrations, records, restore, settings, startup
from dashboard.web import helper_guide
from dashboard.web.app import create_app

PORT = 5305
BASE = f"http://127.0.0.1:{PORT}"
HEALTH = no_health.HEALTH
# Health lists that are also private (decision 0120): never given, ticked or not.
PRIVATE = {"medicine_doses__doses", "medicine_plan__plans", "medicine_plan__marks",
           "person_visits__visits", "pet_treatment_plan__doses", "pet_treatment_plan__plans",
           "pet_treatment_plan__marks"}
GIVEN = HEALTH - PRIVATE
EXITS = "home_layout__exits"
HINT = "Ask QZH1 next door"
# The words on Settings, Connections (decision 0305), exactly as the decision record gives them.
HEALTH_LABEL = "Let it use health lists"
HEALTH_HELP = ("Off until you tick it. Ticked, this connection may read the health lists in the parts you tick, and suggest "
               "records there if it may suggest: pet treatments and when they were given, vet visits, food and weight "
               "notes, and which kinds of important details a person has. Private fields stay hidden, and medicine "
               "doses, medicine plans and doctor visits are not given by this tick: each has its own, on the connection's card. If it uses an online AI service, "
               "what it reads is sent there.")
HINTS_LABEL = "Let it read access hints"
HINTS_HELP = ("Off until you tick it. Ticked, a connection given Home layout may read “Who to ask, or where the code is "
              "kept” for ways out, shut-offs, alarms and meters, and suggest it if it may suggest. Dashboard Plus never "
              "keeps the codes themselves.")
TAKE_BACK = "Untick and save to take a yes back. It holds from its next request."


class HelperConsentTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "household.country", "Australia")
        settings.put(self.conn, "setup.done", True)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.every = sorted(m.name for m in self.report.loaded)
        self.helper, self.key = helpers.issue(self.conn, self.data, "Everything helper", "suggest", self.every)
        self.reader, self.reader_key = helpers.issue(self.conn, self.data, "Everything reader", "read", self.every)
        self.ids = no_health.NoHealthForHelpersTests.fill(self)  # one record in every health list (decision 0301)
        self.exit = self.store.create(EXITS, {"name": "Back door QZH2", "access_hint": HINT})

    # ----- small helpers ------------------------------------------------------------------------------------

    def get(self, path, key=None):
        return self.client.get(path, base_url=BASE, headers={"Authorization": f"Bearer {key or self.key}"})

    def post(self, path, body, key=None):
        return self.client.post(path, base_url=BASE, data=json.dumps(body),
                                headers={"Authorization": f"Bearer {key or self.key}",
                                         "Content-Type": "application/json"})

    def page(self, path="/settings/connections"):
        self.client.get("/?key=k", base_url=BASE)
        return self.client.get(path, base_url=BASE).get_data(as_text=True)

    def form(self, path, data):
        """Send a form from Settings, Connections as the household's own browser does, with its page token."""
        text = self.page()
        token = re.search(r'name="_csrf" value="([^"]+)"', text).group(1)
        return self.client.post(path, base_url=BASE, data=dict(data, _csrf=token))

    def given(self, key=None) -> set:
        return {t["table"] for t in self.get("/api/v1/tables", key).get_json()["tables"]}

    def yes(self, what="health", helper=None):
        return helpers.set_yes(self.conn, (helper or self.helper).id, what, True)

    def audit(self, helper_id) -> list:
        return [r[0] for r in self.conn.execute("SELECT action FROM core__audit WHERE table_name = 'core__helpers' "
                                                "AND record_id = ? ORDER BY id", (helper_id,))]

    # ----- off by default -----------------------------------------------------------------------------------

    def test_the_lists_this_test_counts_on_are_the_health_lists_there_are(self):
        self.assertEqual({n for n, i in self.registry.items() if i.table.health}, HEALTH)
        self.assertEqual({n for n in HEALTH if self.registry[n].table.private}, PRIVATE)

    def test_a_new_helper_has_neither_yes(self):
        for helper in (self.helper, self.reader):
            self.assertFalse(helper.reads_health)
            self.assertFalse(helper.reads_access_hints)
        row = self.conn.execute("SELECT health_yes_at, access_hints_yes_at FROM core__helpers WHERE id = ?",
                                (self.helper.id,)).fetchone()
        self.assertEqual(tuple(row), (None, None))
        self.assertFalse(self.given() & HEALTH)

    def test_a_helper_made_before_this_change_has_neither_yes(self):
        conn = db.connect(self.tmp / "older.db")
        self.addCleanup(conn.close)
        core = migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER)
        before = [m for m in core if m.number < 22]
        migrations.migrate(conn, {migrations.CORE_TRACK: before})
        conn.execute("INSERT INTO core__helpers (key_id, slug, name, access, modules, created_at) "
                     "VALUES ('k1', 'old-helper', 'Old helper', 'suggest', '[\"pets\"]', '2026-11-01T00:00:00+00:00')")
        conn.commit()
        migrations.migrate(conn, {migrations.CORE_TRACK: core})
        old = helpers.all_helpers(conn)[0]
        self.assertFalse(old.reads_health)
        self.assertFalse(old.reads_access_hints)

    # ----- health lists -------------------------------------------------------------------------------------

    def test_without_the_yes_no_route_gives_a_health_list(self):
        nowhere = self.get("/api/v1/tables/nothing__here/records").get_data(as_text=True)
        for name, record_id in self.ids.items():
            self.assertEqual(self.get(f"/api/v1/tables/{name}/records").get_data(as_text=True), nowhere, name)
        guide = self.get("/api/v1/guide").get_json()["text"]
        self.assertIn(helper_guide.HEALTH_NOT_GIVEN, guide)  # the 0301 words
        self.assertNotIn(helper_guide.HEALTH_GIVEN, guide)

    def test_with_the_yes_every_route_uses_the_health_lists_in_its_parts(self):
        self.yes(helper=self.helper)
        self.yes(helper=self.reader)
        for key in (self.key, self.reader_key):
            self.assertEqual(self.given(key) & HEALTH, GIVEN)
            for name in GIVEN:
                listed, one = (self.get(f"/api/v1/tables/{name}/records", key),
                               self.get(f"/api/v1/tables/{name}/records/{self.ids[name]}", key))
                self.assertEqual((listed.status_code, one.status_code), (200, 200), name)
                self.assertEqual([r["id"] for r in listed.get_json()["records"]], [self.ids[name]], name)
            self.assertIn("Invented heart drops QZX1", self.get("/api/v1/tables/pets__treatments/records", key)
                          .get_data(as_text=True))
            self.assertIn("Invented seizure check QZX5", self.get("/api/v1/tables/pets__vet_visits/records", key)
                          .get_data(as_text=True))
            for path in ("/api/v1/me", "/api/v1/batches", "/api/v1/openapi.json"):
                self.assertEqual(self.get(path, key).status_code, 200, path)
        attention = self.get("/api/v1/attention").get_json()
        self.assertIn("QZX1", json.dumps(attention))  # the treatment due soon is on Needs attention for it now
        guide = self.get("/api/v1/guide").get_json()["text"]
        self.assertIn(helper_guide.HEALTH_GIVEN, guide)
        self.assertNotIn(helper_guide.HEALTH_NOT_GIVEN, guide)
        self.assertIn("(pets__treatments): you may suggest new records here.", guide)
        given = self.post("/api/v1/proposals", {"request_key": "given-1", "why": "Read off the box", "entries": [
            {"table": "pets__given", "values": {"treatment": self.ids["pets__treatments"], "given_on": "2026-11-21"}}]})
        self.assertEqual(given.status_code, 201, given.get_data(as_text=True))
        change = self.post("/api/v1/proposals", {"request_key": "change-1", "why": "Read off the box", "entries": [
            {"kind": "change", "table": "pets__treatments", "id": self.ids["pets__treatments"], "revision": 1,
             "set": {"notes": "Invented note"}}]})
        self.assertEqual(change.status_code, 201, change.get_data(as_text=True))

    def test_private_lists_stay_refused_with_the_yes(self):
        self.yes()
        nowhere = self.get("/api/v1/tables/nothing__here/records").get_data(as_text=True)
        nowhere_one = self.get("/api/v1/tables/nothing__here/records/1").get_data(as_text=True)
        refused = self.post("/api/v1/proposals", {"request_key": "nowhere", "why": "x",
                                                  "entries": [{"table": "nothing__here", "values": {"name": "x"}}]})
        self.assertFalse(self.given() & PRIVATE)
        for number, name in enumerate(sorted(PRIVATE)):
            self.assertEqual(self.get(f"/api/v1/tables/{name}/records").get_data(as_text=True), nowhere, name)
            self.assertEqual(self.get(f"/api/v1/tables/{name}/records/{self.ids[name]}").get_data(as_text=True),
                             nowhere_one, name)
            sent = self.post("/api/v1/proposals", {"request_key": f"p{number}", "why": "x",
                                                   "entries": [{"table": name, "values": {"notes": "x"}}]})
            self.assertEqual((sent.status_code, sent.get_json()), (404, refused.get_json()), name)
        text = json.dumps([self.get(p).get_json() for p in ("/api/v1/tables", "/api/v1/attention", "/api/v1/guide")])
        for mark in ("Invented tablet QZX11", "QZX9 doctor reason", "QZX12 doctor note"):
            self.assertNotIn(mark, text, mark)
        # a sensitive field of a given health list stays out too: People's Important details keeps its detail private
        important = self.get("/api/v1/tables/people__important_info/records").get_data(as_text=True)
        self.assertNotIn("Invented tablet QZX11", important)

    def test_a_doctors_visits_helper_with_the_yes_still_reads_no_visits_word(self):
        helper, key = helpers.issue(self.conn, self.data, "Care helper", "suggest", ["people", "person_visits"])
        self.yes(helper=helper)
        guide = self.get("/api/v1/guide", key).get_data(as_text=True)
        for words in ("person_visits__visits", "Visits", "visits"):  # decision 0181
            self.assertNotIn(words, guide)

    def test_taking_the_yes_back_works_at_once(self):
        self.yes()
        name = "pets__treatments"
        self.assertEqual(self.get(f"/api/v1/tables/{name}/records").status_code, 200)
        checked = helpers.get(self.conn, self.helper.id)  # as a request checked just before the yes went
        sent = self.form(f"/settings/connections/{self.helper.id}/consent", {})  # nothing ticked: the yes goes
        self.assertEqual(sent.status_code, 302)
        self.assertEqual(self.get(f"/api/v1/tables/{name}/records").status_code, 404)
        self.assertFalse(self.given() & HEALTH)
        self.assertIn(helper_guide.HEALTH_NOT_GIVEN, self.get("/api/v1/guide").get_json()["text"])
        with db.transaction(self.conn):
            self.assertFalse(helpers.still_current(self.conn, checked))  # it cannot write either
        self.assertEqual(self.audit(self.helper.id)[-2:], ["helper_health_yes", "helper_health_no"])
        self.assertIsNone(helpers.get(self.conn, self.helper.id).health_yes_at)

    def test_a_yes_is_kept_once_with_when_it_was_given_and_never_given_to_a_helper_turned_off(self):
        first = self.yes()
        self.assertIsNotNone(first.health_yes_at)
        self.assertEqual(self.yes().health_yes_at, first.health_yes_at)
        self.assertEqual(self.audit(self.helper.id).count("helper_health_yes"), 1)
        helpers.turn_off(self.conn, self.data, self.reader.id)
        with self.assertRaises(helpers.HelperOff):
            self.yes(helper=self.reader)
        self.assertFalse(helpers.get(self.conn, self.reader.id).reads_health)

    def test_a_restore_takes_every_yes_back(self):
        self.yes()
        self.yes("access_hints")
        backups.daily(self.data, today=date(2026, 6, 1))
        self.conn.close()
        restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", "daily-2026-06-01.db"),
                        self.report.loaded)
        conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(conn.close)
        back = helpers.get(conn, self.helper.id)
        self.assertFalse(back.reads_health)
        self.assertFalse(back.reads_access_hints)
        self.assertIn("helper_health_no", [r[0] for r in conn.execute(
            "SELECT action FROM core__audit WHERE actor = 'system' AND record_id = ?", (self.helper.id,))])

    # ----- access hints -------------------------------------------------------------------------------------

    def exits_spec(self, key=None) -> dict:
        return next(t for t in self.get("/api/v1/tables", key).get_json()["tables"] if t["table"] == EXITS)

    def test_access_hints_are_kept_from_a_helper_without_the_yes(self):
        self.yes()  # a yes for health lists gives no access hints
        spec = self.exits_spec()
        self.assertNotIn("access_hint", {c["name"] for c in spec["columns"]})
        self.assertEqual(spec["private_columns_left_out"], 1)  # left out and only counted, like a private field
        for path in (f"/api/v1/tables/{EXITS}/records", f"/api/v1/tables/{EXITS}/records/{self.exit}",
                     "/api/v1/attention", "/api/v1/guide"):
            self.assertNotIn("QZH1", self.get(path).get_data(as_text=True), path)
        self.assertIn("Back door QZH2", self.get(f"/api/v1/tables/{EXITS}/records").get_data(as_text=True))
        new = self.post("/api/v1/proposals", {"request_key": "h1", "why": "x", "entries": [
            {"table": EXITS, "values": {"name": "Side gate", "access_hint": "Ask the neighbour"}}]})
        change = self.post("/api/v1/proposals", {"request_key": "h2", "why": "x", "entries": [
            {"kind": "change", "table": EXITS, "id": self.exit, "revision": 1, "set": {"access_hint": "Ask Sam"}}]})
        for response in (new, change):
            self.assertEqual((response.status_code, response.get_json()["error"]), (403, "private_detail"))
        guide = self.get("/api/v1/guide").get_json()["text"]
        self.assertIn("Private, never given to a connection: Who to ask, or where the code is kept", guide)

    def test_access_hints_are_given_with_the_yes(self):
        self.yes("access_hints")
        spec = self.exits_spec()
        self.assertIn("access_hint", {c["name"] for c in spec["columns"]})
        self.assertEqual(spec["private_columns_left_out"], 0)
        self.assertIn(HINT, self.get(f"/api/v1/tables/{EXITS}/records/{self.exit}").get_data(as_text=True))
        self.assertIn("- access_hint: Who to ask, or where the code is kept", self.get("/api/v1/guide").get_json()["text"])
        new = self.post("/api/v1/proposals", {"request_key": "h1", "why": "x", "entries": [
            {"table": EXITS, "values": {"name": "Side gate", "access_hint": "Ask the neighbour"}}]})
        self.assertEqual(new.status_code, 201, new.get_data(as_text=True))
        self.assertFalse(self.given() & HEALTH)  # and no health lists come with it
        helpers.set_yes(self.conn, self.helper.id, "access_hints", False)
        self.assertNotIn(HINT, self.get(f"/api/v1/tables/{EXITS}/records/{self.exit}").get_data(as_text=True))

    # ----- the page -----------------------------------------------------------------------------------------

    def test_the_add_form_offers_each_yes_unticked_in_plain_words(self):
        page = self.page()
        for words in (HEALTH_LABEL, HEALTH_HELP, HINTS_LABEL, HINTS_HELP, "Health lists and access hints"):
            self.assertIn(words, page)
        self.assertNotIn(no_health.ONE_LINE, page)
        self.assertNotRegex(page, r'name="(health|access_hints)" value="yes"[^>]*checked')

    def test_each_helper_says_whether_it_has_the_yes_and_can_be_given_or_have_it_taken_back(self):
        page = self.page()
        self.assertIn("Health lists: not given · Access hints: not given", page)
        self.assertIn(TAKE_BACK, page)
        self.assertIn("Save what it may read", page)
        sent = self.form(f"/settings/connections/{self.helper.id}/consent", {"health": "yes"})
        self.assertEqual(sent.status_code, 302)
        page = self.client.get(sent.headers["Location"], base_url=BASE).get_data(as_text=True)
        self.assertRegex(page, r"Saved for Everything helper\. Health lists: given \d+ \w+ \d{4} · Access hints: "
                               r"not given\. This holds from its next request\.")
        self.assertTrue(helpers.get(self.conn, self.helper.id).reads_health)
        self.assertFalse(helpers.get(self.conn, self.reader.id).reads_health)

    def test_a_helper_without_home_layout_is_not_offered_access_hints(self):
        helper, _key = helpers.issue(self.conn, self.data, "Pet helper", "suggest", ["pets"])
        page = self.page()
        card = page.split("<h3")[1:][[h.name for h in helpers.all_helpers(self.conn)].index(helper.name)]
        self.assertIn("Health lists: not given</p>", card)
        self.assertNotIn('name="access_hints"', card)

    def test_making_a_helper_with_the_ticks_gives_each_yes(self):
        text = self.page()
        token = re.search(r'name="form_token" value="([^"]+)"', text).group(1)
        csrf = re.search(r'name="_csrf" value="([^"]+)"', text).group(1)
        made = self.client.post("/settings/connections", base_url=BASE, data={
            "_csrf": csrf, "form_token": token, "name": "Pet nurse", "access": "suggest",
            "modules": ["pets", "home_layout"], "health": "yes", "access_hints": "yes"})
        self.assertEqual(made.status_code, 201)
        helper = next(h for h in helpers.all_helpers(self.conn) if h.name == "Pet nurse")
        self.assertTrue(helper.reads_health)
        self.assertTrue(helper.reads_access_hints)
        self.assertIn("the household has said yes to this connection reading the health lists", made.get_data(as_text=True))
