"""Tests for decision 0146: one calm line on adding new information, no field asking for an ID number, and the same rule told to every helper. All data is invented."""
import json
import re
import shutil
import tomllib

from support import ROOT, TempDirTestCase
from dashboard.connector import config, mcp_server, tools
from dashboard.core import db, helpers, proposals, records, settings, startup
from dashboard.web import helper_guide
from dashboard.web.app import create_app

PORT = 5148
JOB = {"name": "Clean the gutters", "kind": "gutters"}
BASE = f"http://127.0.0.1:{PORT}"
LINE = ("Do not keep passwords, ID numbers or copies of ID, or full card or bank numbers here. "
        "Write where they are kept instead.")
TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
OPENAPI = (ROOT / "src" / "dashboard" / "web" / "openapi-v1.json").read_text(encoding="utf-8")
# Words that would invite an identity or account number; a column may name them only to say "leave it out".
INVITES = re.compile(r"\b(passport|licen[cs]e|medicare|tax file|social security|national id|identity|policy|"
                     r"member(ship)?|customer|account|card)\s*(number|no\.?|#)", re.IGNORECASE)
LEAVE_OUT = re.compile(r"\b(leave|keep|do not|don't|never|out\b|not\b|avoid|only the last|last 4|stays)", re.IGNORECASE)


class Household(TempDirTestCase):
    def setUp(self):
        super().setUp()
        shutil.copytree(ROOT / "modules", self.tmp / "modules")
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        # Money starts switched off (decision 0147); switch it on so its add forms are checked too.
        with db.transaction(self.conn):
            self.conn.execute("UPDATE core__modules SET enabled = 1 WHERE name = 'money'")
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def page(self, path: str) -> str:
        reply = self.client.get(path, base_url=BASE)
        self.assertEqual(reply.status_code, 200, path)
        return reply.get_data(as_text=True)


class TheLineIsOneStringTests(Household):
    def test_the_words_live_in_one_partial_only(self):
        holders = [p.name for p in TEMPLATES.glob("*.html") if "ID numbers or copies of ID" in p.read_text(encoding="utf-8")]
        self.assertEqual(holders, ["_no_secrets.html"])
        self.assertIn(LINE, (TEMPLATES / "_no_secrets.html").read_text(encoding="utf-8"))


class AddFormTests(Household):
    def test_every_add_form_shows_the_line_once_at_the_top(self):
        from dashboard.web.pages import guided
        for name in self.registry:
            if self.registry[name].table.private or guided(self.store, self.registry[name]):
                continue  # a guided list's answers are given on their own pages, never this form (decision 0162)
            text = self.page(f"/t/{name}/new")
            self.assertEqual(text.count(LINE), 1, name)
            self.assertLess(text.index(LINE), text.index('<div class="actions">', text.index('id="record-form"')), name)

    def test_an_edit_form_shows_it_once_beside_its_notes_and_reads_it_with_that_box(self):
        job = self.store.create("home_care__jobs", dict(JOB))
        text = self.page(f"/t/home_care__jobs/{job}?mode=edit")  # the form opens with Edit (0148)
        self.assertEqual(text.count(LINE), 1)
        notes = text.index('id="f-notes"')
        self.assertGreater(text.index(LINE), notes)
        self.assertIn('id="f-notes-nosecrets"', text)
        self.assertRegex(text, r'id="f-notes"[^>]*aria-describedby="[^"]*f-notes-nosecrets')

    def test_a_record_with_no_notes_box_has_no_line(self):
        copy_place = self.store.create("documents__copy_places", {"name": "Blue USB drive"})
        self.assertNotIn(LINE, self.page(f"/t/documents__copy_places/{copy_place}"))

    def test_lists_and_home_do_not_show_it(self):
        self.store.create("home_care__jobs", dict(JOB, notes="Use the tall ladder"))
        for path in ("/", "/t/home_care__jobs", "/t/documents__documents", "/review"):
            self.assertNotIn(LINE, self.page(path), path)

    def test_mark_done_shows_it_beside_its_notes(self):
        job = self.store.create("home_care__jobs", dict(JOB))
        text = self.page(f"/t/home_care__jobs/{job}/do/done")
        self.assertEqual(text.count(LINE), 1)
        self.assertGreater(text.index(LINE), text.index('id="f-notes"'))

    def test_a_readiness_note_shows_it(self):
        text = self.page("/questions/readiness/fire-upper-floor")
        self.assertEqual(text.count(LINE), 1)
        self.assertIn('aria-describedby="note-nosecrets"', text)

    def test_a_drill_steps_own_words_box_shows_it(self):
        source = (TEMPLATES / "drill_step.html").read_text(encoding="utf-8")
        self.assertIn('{% from "_no_secrets.html" import no_secrets %}', source)
        self.assertIn('{{ no_secrets("own_words-nosecrets") }}', source)


class ReviewTests(Household):
    def setUp(self):
        super().setUp()
        self.helper, _ = helpers.issue(self.conn, self.data, "Invented helper", "suggest", ["home_care"])

    def send(self, values):
        proposals.submit(self.conn, self.registry, self.helper,
                         {"request_key": f"job-{len(values)}", "why": "Invented jobs", "entries": [
                             {"table": "home_care__jobs", "values": values}]})

    def test_a_suggestion_with_notes_shows_the_line_beside_it(self):
        self.send(dict(JOB, notes="Use the tall ladder"))
        text = self.page("/review")
        self.assertEqual(text.count(LINE), 1)
        self.assertGreater(text.index(LINE), text.index("Use the tall ladder"))

    def test_a_suggestion_without_notes_does_not(self):
        self.send(dict(JOB))
        self.assertNotIn(LINE, self.page("/review"))

    def send_with_source(self, values, line):
        proposals.submit(self.conn, self.registry, self.helper,
                         {"request_key": "job-source", "why": "Invented jobs", "entries": [
                             {"table": "home_care__jobs", "values": values, "source": {"line": line}}]})

    def test_a_suggestion_with_only_a_source_line_shows_the_line_once(self):  # batch 25 item 141 (decision 0152)
        self.send_with_source(dict(JOB), "EXAMPLE GUTTER CLEAN 1 @ 1.50")
        self.assertEqual(self.page("/review").count(LINE), 1)

    def test_notes_and_a_source_line_still_show_it_once(self):
        self.send_with_source(dict(JOB, notes="Use the tall ladder"), "EXAMPLE GUTTER CLEAN 1 @ 1.50")
        self.assertEqual(self.page("/review").count(LINE), 1)


class HelperRuleTests(Household):
    RULE = tools.NEVER_STORE

    def test_the_rule_says_what_user_1_asked(self):
        for words in ("passwords", "ID numbers", "copies of ID", "full card or bank", "alarm, door or safe codes",
                      "including in notes", "where a document or code is kept", "last 4 digits"):
            self.assertIn(words, self.RULE)

    def test_the_mcp_server_instructions_carry_it(self):
        server = mcp_server.Server(config.Settings(problem="not set"))
        init = {"jsonrpc": "2.0", "id": 0, "method": "initialize",
                "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
        self.assertIn(self.RULE, json.loads(server.handle_line(json.dumps(init)))["result"]["instructions"])

    def test_the_guide_and_suggest_tools_carry_it(self):
        for name in ("dashboard_how_to_help", "dashboard_suggest_new_records"):
            self.assertIn(self.RULE, tools.BY_NAME[name].description, name)

    def test_the_published_api_description_carries_it(self):
        spec = json.loads(OPENAPI)
        self.assertIn(self.RULE, spec["info"]["description"])
        self.assertIn(self.RULE, spec["paths"]["/api/v1/proposals"]["post"]["description"])

    def test_the_guide_and_starting_message_carry_it_for_look_only_helpers_too(self):
        for mode in ("suggest", "read"):
            helper, _ = helpers.issue(self.conn, self.data, f"Invented {mode} helper", mode, ["home_care"])
            with self.app.app_context():
                self.assertIn(self.RULE, helper_guide.guide_text(self.conn, self.registry, helper), mode)



class NoFieldInvitesAnIdNumberTests(TempDirTestCase):
    def test_no_label_or_help_asks_for_an_identity_or_account_number(self):
        for path in sorted((ROOT / "modules").glob("*/labels.toml")):
            labels = tomllib.loads(path.read_text(encoding="utf-8"))
            for table, spec in labels.get("tables", {}).items():
                for column, words in spec.get("columns", {}).items():
                    label, help_text = words.get("label", ""), words.get("help", "")
                    self.assertIsNone(INVITES.search(label), f"{path.parent.name}.{table}.{column}: {label}")
                    for sentence in re.split(r"(?<=[.!?])\s+", help_text):
                        if INVITES.search(sentence):
                            self.assertRegex(sentence, LEAVE_OUT, f"{path.parent.name}.{table}.{column}: {sentence}")
