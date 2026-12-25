"""Tests for health lists that ask first: kept on this computer until the household answers "Share them or keep them here?" (decision 0145)."""
import shutil

from support import ROOT, TempDirTestCase, share_as_before_0306, CHOSEN_0306
from dashboard.core import db, modules, records, settings, startup, sync
from dashboard.core import sync_sharing as sharing
from dashboard.web.app import create_app

PORT = 5162
BASE = f"http://127.0.0.1:{PORT}"
PEOPLE, INFO, DOSES = "people__people", "people__important_info", "medicine_doses__doses"
PETS, TREATMENTS, GIVEN, VISITS, WEIGHTS = "pets__pets", "pets__treatments", "pets__given", "pets__vet_visits", \
    "pets__weigh_ins"
HEALTH = {INFO, DOSES, TREATMENTS, GIVEN, VISITS}
QUESTION = "Share them or keep them here?"


class HealthTestCase(TempDirTestCase):
    MODULES = ("people", "stock", "medical", "medicine_doses", "pets")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.start()
        settings.put(self.conn, "household.country", "Australia")

    def start(self):
        """Start the program (again), as a household opening it."""
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        share_as_before_0306(self.conn, self.report.loaded)  # decision 0306: the other lists answered Shared

    def fill(self):
        """Invented health records of every list that asks first."""
        person = self.store.create(PEOPLE, {"name": "Rosa Garcia", "lives_here": True})
        med = self.store.create(INFO, {"person": person, "kind": "medication", "detail": "Invented tablet 5"})
        self.store.create(INFO, {"person": person, "kind": "allergy", "detail": "Invented allergy"})
        self.store.create(DOSES, {"recipient": person, "medication": med, "given_at": "2026-11-20T08:00:00",
                                  "amount": "2.5", "unit": "tablet"})
        pet = self.store.create(PETS, {"name": "Biscuit", "species": "dog"})
        treatment = self.store.create(TREATMENTS, {"pet": pet, "name": "Invented drops", "kind": "medicine"})
        self.store.create(GIVEN, {"treatment": treatment, "given_on": "2026-11-20"})
        self.store.create(VISITS, {"pet": pet, "day": "2026-11-20", "reason": "Invented sore paw"})
        self.store.create(WEIGHTS, {"pet": pet, "day": "2026-11-20", "weight": "12.5"})
        return person, med

    def lines(self, table=None):
        return [e for e in sync.changes(self.conn, limit=10_000) if table is None or e["table_name"] == table]

    def copied(self, table):
        return [r for r in sync.snapshot(self.conn, self.registry)["records"] if r["table"] == table]

    def client(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def post(self, client, path, **data):
        return client.post(path, base_url=BASE, data=dict(data, _csrf=client.csrf))

    def page(self, client, path="/settings/sharing"):
        return client.get(path, base_url=BASE).get_data(as_text=True)


class DeclarationTests(HealthTestCase):
    def test_the_health_lists_are_declared_in_their_own_tables_toml(self):
        found = {name for name, info in self.registry.items() if info.table.health}
        self.assertEqual(found, HEALTH)
        for name in ("medical__kits", "medical__kit_checks", "medical__training", WEIGHTS, PETS, PEOPLE):
            self.assertFalse(self.registry[name].table.health, name)

    def test_the_loader_checks_the_key(self):
        tables = (ROOT / "modules" / "pets" / "tables.toml").read_text(encoding="utf-8")
        for bad, words in (('health = true  #', 'health = "yes"  #'), ('health = true  #', 'health = true\ntravels = "always"  #')):
            shutil.rmtree(self.tmp / "bad", ignore_errors=True)
            shutil.copytree(ROOT / "modules" / "people", self.tmp / "bad" / "people")
            shutil.copytree(ROOT / "modules" / "pets", self.tmp / "bad" / "pets")
            (self.tmp / "bad" / "pets" / "tables.toml").write_text(tables.replace(bad, words, 1), encoding="utf-8")
            _, failures = modules.discover(self.tmp / "bad")
            text = " ".join(failures.get("pets", []))
            self.assertIn("health", text, words)

    def test_core_code_names_no_module(self):
        source = (ROOT / "src" / "dashboard" / "core" / "sync_sharing.py").read_text(encoding="utf-8")
        for name in ("medicine", "people", "pets", "doses"):
            self.assertNotIn(f'"{name}', source)


class NotAnsweredTests(HealthTestCase):
    def test_every_health_list_starts_not_answered_yet(self):
        now = sharing.current(self.conn, self.registry)
        for name in HEALTH:
            self.assertEqual(sharing.list_default(self.registry[name]), sharing.ASK, name)
            self.assertEqual(now[name], sharing.ASK, name)
        self.assertEqual(now[WEIGHTS], "shared")
        self.assertEqual(set(sharing.unanswered(self.conn, self.registry)), HEALTH)
        self.assertEqual(self.conn.execute(CHOSEN_0306).fetchone()[0], 0)
        self.assertNotIn(sharing.ASK, sharing.list_options(self.registry[DOSES]))  # an answer, never a choice

    def test_nothing_is_kept_ready_to_go_while_unanswered(self):
        person, med = self.fill()
        self.store.update(INFO, med, {"detail": "Invented tablet 10"})
        for name in HEALTH:
            self.assertEqual(self.lines(name), [], name)
            self.assertEqual(self.copied(name), [], name)
        text = str(self.lines()) + str(sync.snapshot(self.conn, self.registry))
        for secret in ("Invented tablet", "Invented allergy", "Invented drops", "Invented sore paw"):
            self.assertNotIn(secret, text)
        self.assertTrue(self.lines(PEOPLE) and self.lines(WEIGHTS))  # ordinary lists are as before
        self.assertFalse([e for e in self.lines() if e["table_name"].startswith("pets__treatments")])

    def test_keep_them_here_is_saved_once_and_still_sends_nothing(self):
        person, med = self.fill()
        client = self.client()
        kept = self.post(client, "/settings/sharing/answer", answer=f"{DOSES}:local")
        self.assertEqual(kept.status_code, 303)
        self.assertEqual(sharing.current(self.conn, self.registry)[DOSES], "local")
        self.assertNotIn(DOSES, sharing.unanswered(self.conn, self.registry))
        (entry,) = sharing.history(self.conn)
        self.assertEqual((entry["before"], entry["after"]), ({DOSES: sharing.ASK}, {DOSES: "local"}))
        page = self.page(client, kept.headers["Location"])
        self.assertIn("Medicine doses: Not answered yet, so only on this computer → Only on this computer", page)
        self.assertNotIn(f'data-sharing-question="{DOSES}"', page)
        self.assertIn(f'name="c:{DOSES}" value="local" checked', page)  # the ordinary choices now
        self.store.create(DOSES, {"recipient": person, "medication": med, "given_at": "2026-11-21T08:00:00"})
        self.assertEqual(self.lines(DOSES), [])


class ShareTests(HealthTestCase):
    def test_share_them_on_a_private_list_asks_first_then_undo_puts_the_question_back(self):
        person, med = self.fill()
        client = self.client()
        asked = self.post(client, "/settings/sharing/answer", answer=f"{DOSES}:shared")
        text = asked.get_data(as_text=True)
        self.assertEqual(asked.status_code, 200)
        self.assertIn("Start sharing these private things?", text)
        self.assertIn("Medicine doses", text)
        self.assertEqual(sharing.current(self.conn, self.registry)[DOSES], sharing.ASK)  # not until yes
        done = self.post(client, "/settings/sharing/confirm", confirm="yes",
                         **{f"want:{DOSES}": "shared", f"was:{DOSES}": sharing.ASK})
        self.assertEqual(done.status_code, 303)
        self.assertEqual(sharing.current(self.conn, self.registry)[DOSES], "shared")
        self.assertEqual(self.lines(DOSES), [])  # from now on: the earlier dose goes only with a first full copy
        self.store.create(DOSES, {"recipient": person, "medication": med, "given_at": "2026-11-21T08:00:00",
                                  "amount": "1", "unit": "tablet"})
        (line,) = self.lines(DOSES)
        self.assertEqual(line["patch"]["amount"], 1.0)
        (entry,) = sharing.history(self.conn)
        self.assertTrue(entry["loosened"])
        self.assertIn("Undo", self.page(client, done.headers["Location"]))
        undone = self.post(client, "/settings/sharing/undo", entry=str(entry["id"]))
        self.assertEqual(undone.status_code, 303)
        self.assertEqual(sharing.current(self.conn, self.registry)[DOSES], sharing.ASK)
        self.assertEqual(self.lines(DOSES), [])  # the waiting line is held back again
        self.assertEqual(self.conn.execute(CHOSEN_0306).fetchone()[0], 0)
        self.assertIn(f'data-sharing-question="{DOSES}"', self.page(client))

    def test_share_them_on_an_ordinary_health_list_needs_no_confirmation(self):
        self.fill()
        client = self.client()
        shared = self.post(client, "/settings/sharing/answer", answer=f"{GIVEN}:shared")
        self.assertEqual(shared.status_code, 303)
        self.assertEqual(sharing.current(self.conn, self.registry)[GIVEN], "shared")
        treatment = self.conn.execute(f"SELECT id FROM {TREATMENTS}").fetchone()[0]
        self.store.create(GIVEN, {"treatment": treatment, "given_on": "2026-11-21"})
        self.assertEqual(len(self.lines(GIVEN)), 1)
        self.assertEqual(len(self.copied(GIVEN)), 2)  # the first full copy follows the choice now
        (entry,) = sharing.history(self.conn)
        sharing.undo(self.conn, self.registry, entry["id"])
        self.assertEqual(sharing.current(self.conn, self.registry)[GIVEN], sharing.ASK)
        self.assertEqual((self.lines(GIVEN), self.copied(GIVEN)), ([], []))

    def test_vet_visits_hold_a_private_cost_so_sharing_them_asks_first(self):
        self.fill()  # decision 0351: like any list with a private detail
        asked = self.post(self.client(), "/settings/sharing/answer", answer=f"{VISITS}:shared")
        self.assertEqual(asked.status_code, 200)
        self.assertEqual(sharing.current(self.conn, self.registry)[VISITS], sharing.ASK)

    def test_medical_details_shared_keep_their_kinds_rule(self):
        self.fill()
        sharing.apply(self.conn, self.registry, {INFO: "shared"})
        person = self.store.create(PEOPLE, {"name": "Maria Garcia"})
        self.store.create(INFO, {"person": person, "kind": "allergy", "detail": "Invented bee sting"})
        self.store.create(INFO, {"person": person, "kind": "access", "detail": "Ask the neighbour"})
        text = str(self.lines(INFO))
        self.assertIn("Invented bee sting", text)
        self.assertNotIn("Ask the neighbour", text)

    def test_a_stale_or_unknown_answer_changes_nothing(self):
        client = self.client()
        self.post(client, "/settings/sharing/answer", answer=f"{VISITS}:local")
        again = self.post(client, "/settings/sharing/answer", answer=f"{VISITS}:shared")
        self.assertEqual(again.status_code, 409)
        self.assertEqual(sharing.current(self.conn, self.registry)[VISITS], "local")
        for bad in (f"{VISITS}:ask", f"{WEIGHTS}.weight:local", "nothing__here:shared", f"{TREATMENTS}:shared_not_private"):
            self.assertEqual(self.post(client, "/settings/sharing/answer", answer=bad).status_code, 400, bad)
        refused = client.post("/settings/sharing/answer", base_url=BASE, data={"answer": f"{DOSES}:local"})
        self.assertEqual(refused.status_code, 400)  # the page token is needed
        self.assertEqual(sharing.current(self.conn, self.registry)[DOSES], sharing.ASK)


class PageTests(HealthTestCase):
    def test_the_page_asks_the_question_with_two_buttons(self):
        client = self.client()
        page = self.page(client)
        self.assertIn(QUESTION, page)
        self.assertIn("health details", page)
        self.assertIn("Until someone answers, it stays only on this computer.", page)
        for name in HEALTH:
            self.assertIn(f'data-sharing-question="{name}"', page)
            self.assertIn(f'value="{name}:shared">Share them<span class="vh">', page)
            self.assertIn(f'value="{name}:local" class="quiet">Keep them here<span class="vh">', page)
            self.assertNotIn(f'name="c:{name}"', page)  # no radio buttons until it is answered
        self.assertIn('formaction="/settings/sharing/answer"', page)
        self.assertNotIn(f'data-sharing-question="{WEIGHTS}"', page)
        self.assertIn("Sharing it asks you to confirm first.", page)  # on Medicine doses and Important details
        # A fresh page does not say "Everything is as usual" while answers are missing (batch 25 item 142, decision 0152)
        self.assertNotIn("Everything is as usual.", page)
        self.assertIn("Not answered yet", page)  # decision 0306: the card that lists every list still waiting

    def test_settings_points_to_the_question_until_every_list_is_answered(self):
        client = self.client()
        page = self.page(client, "/settings/home")
        self.assertIn(QUESTION, page)
        self.assertIn("Medicine doses", page)
        sharing.apply(self.conn, self.registry, {name: "local" for name in HEALTH})
        page = self.page(client, "/settings/home")
        self.assertNotIn(QUESTION, page)
        self.assertNotIn("data-sharing-questions", self.page(client))


class ExistingHouseholdTests(HealthTestCase):
    def test_a_saved_choice_stays_and_the_usual_moves_to_not_answered_yet(self):
        # A household from before decision 0145: medical lists started Shared and wrote waiting lines.
        legacy = sharing.list_default
        sharing.list_default = lambda info: "local" if info.table.travels == "never" else "shared"
        try:
            sharing.apply(self.conn, self.registry, {DOSES: "local"})  # its own saved choice
            self.conn.execute("INSERT INTO core__sharing_choices (table_name, column_name, choice, updated_at) "
                              "VALUES (?, '', 'shared', '2026-11-27T00:00:00+00:00')", (VISITS,))
            self.conn.commit()
            self.fill()
        finally:
            sharing.list_default = legacy
        self.assertTrue(self.lines(INFO) and self.lines(TREATMENTS) and self.lines(VISITS))
        self.conn.close()
        self.start()  # the program is opened after the update
        now = sharing.current(self.conn, self.registry)
        self.assertEqual(now[DOSES], "local")  # an explicit saved choice is kept
        self.assertEqual(now[VISITS], "shared")
        self.assertEqual((now[INFO], now[TREATMENTS], now[GIVEN]), (sharing.ASK,) * 3)
        self.assertEqual((self.lines(INFO), self.lines(TREATMENTS), self.lines(GIVEN)), ([], [], []))
        self.assertTrue(self.lines(VISITS))  # a list the household chose to share keeps its waiting lines
        self.assertEqual(set(sharing.unanswered(self.conn, self.registry)), {INFO, TREATMENTS, GIVEN})


class FilesTests(TempDirTestCase):
    def test_the_decision_is_recorded_and_indexed(self):
        (found,) = (ROOT / "docs" / "decisions").glob("0145-*.md")
        text = found.read_text(encoding="utf-8")
        for said in (QUESTION, "pairing", "unanswered", "Existing households"):
            self.assertIn(said, text)
        self.assertIn("0145", (ROOT / "docs" / "decisions" / "INDEX.md").read_text(encoding="utf-8"))
