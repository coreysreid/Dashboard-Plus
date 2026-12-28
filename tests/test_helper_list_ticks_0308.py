"""Tests that a household can give a helper some lists of a part and not others, on every helper route, kept through a restore (decision 0308)."""
import json
import re
from datetime import date

import test_helpers_no_health_0301 as no_health
from support import ROOT, TempDirTestCase
from dashboard.core import backups, db, helpers, migrations, proposals, records, restore, settings, startup
from dashboard.web.app import create_app

PORT = 5308
BASE = f"http://127.0.0.1:{PORT}"
PETS = ["pets__chart_notes", "pets__given", "pets__pets", "pets__treatments", "pets__vet_visits", "pets__weigh_ins"]
EXITS = "home_layout__exits"
# The words on Settings, Connections (decision 0308), exactly as the decision record gives them.
SHOW_LISTS = ("Nothing is ticked until you choose. When you tick a part, its lists show under it, all ticked. "
              "Untick any list it does not need.")
HEALTH_LIST_LINE = "A health list is given only if you also tick Let it use health lists below."
LEAVES = ("What you tick here can leave this computer: an AI assistant sends what it reads to the company that runs "
          "it, unless it runs entirely on this computer. Tick only what you are happy for that company to see.")
CARD_HELP = "Untick a list and save to take it back. It holds from its next request."


class HelperListTickTests(TempDirTestCase):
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
        self.ids = no_health.NoHealthForHelpersTests.fill(self)  # one record in every health list (decision 0301)
        self.pet = self.conn.execute("SELECT id FROM pets__pets").fetchone()[0]
        self.weigh = self.store.create("pets__weigh_ins", {"pet": self.pet, "day": "2026-11-20", "weight": "4.2"})
        self.exit = self.store.create(EXITS, {"name": "Back door QZH2", "access_hint": "Ask QZH1 next door"})
        self.helper, self.key = helpers.issue(self.conn, self.data, "Pet helper", "suggest", ["pets", "home_layout"])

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
        text = self.page()
        token = re.search(r'name="_csrf" value="([^"]+)"', text).group(1)
        return self.client.post(path, base_url=BASE, data=dict(data, _csrf=token))

    def keep(self, *lists, extra=None):
        """Press Save on the helper's card with only these lists ticked (and these other boxes)."""
        sent = self.form(f"/settings/connections/{self.helper.id}/consent",
                         dict(extra or {}, lists_shown="yes", lists=list(lists)))
        self.assertEqual(sent.status_code, 302, sent.get_data(as_text=True))
        return helpers.get(self.conn, self.helper.id)

    def given(self, key=None) -> set:
        return {t["table"] for t in self.get("/api/v1/tables", key).get_json()["tables"]}

    def audit(self, helper_id) -> list:
        return [tuple(r) for r in self.conn.execute(
            "SELECT action, actor, before, after FROM core__audit WHERE table_name = 'core__helpers' "
            "AND record_id = ? ORDER BY id", (helper_id,))]

    def all_pets_but(self, *names):
        return [n for n in PETS if n not in names] + [n for n in self.registry if n.startswith("home_layout__")]

    # ----- existing helpers are unchanged --------------------------------------------------------------------

    def test_a_helper_from_before_keeps_every_list_of_its_parts_and_is_written_in_at_the_next_start(self):
        (self.tmp / "older").mkdir()
        conn = db.connect(self.tmp / "older" / "dashboard.db")
        core = migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER)
        migrations.migrate(conn, {migrations.CORE_TRACK: [m for m in core if m.number < 23]})
        conn.execute("INSERT INTO core__helpers (key_id, slug, name, access, modules, created_at) "
                     "VALUES ('k1', 'old-helper', 'Old helper', 'suggest', '[\"pets\"]', '2026-11-01T00:00:00+00:00')")
        conn.commit()
        conn.close()
        report = startup.prepare(self.tmp / "older", ROOT / "modules")
        conn = db.connect(self.tmp / "older" / "dashboard.db")
        self.addCleanup(conn.close)
        old = helpers.all_helpers(conn)[0]
        registry = records.build_registry(report.loaded)
        before = {n for n, i in registry.items() if i.module.name == "pets" and not i.table.private
                  and not i.table.health}  # what the 0301/0305 rule gave it, with no health yes
        self.assertEqual(set(helpers.allowed_registry(registry, old)), before)
        # Written in by name, health lists too; then the health lists' earlier ticks are cleared (decision 0372).
        self.assertEqual(set(old.lists), {n for n in PETS if not registry[n].table.health})
        line = conn.execute("SELECT actor, after FROM core__audit WHERE action = 'helper_lists_named'").fetchone()
        self.assertEqual((line[0], json.loads(line[1])), ("system", {"lists": PETS}))
        unset = helpers.Helper(**{**old.__dict__, "lists": None})
        self.assertEqual(set(helpers.allowed_registry(registry, unset)), before)  # empty lists: every list, as before

    def test_a_later_list_in_a_part_is_not_given_to_a_helper_written_in(self):
        named = helpers.Helper(**{**self.helper.__dict__, "lists": [n for n in PETS if n != "pets__chart_notes"]})
        self.assertNotIn("pets__chart_notes", helpers.allowed_registry(self.registry, named))

    def test_saving_the_card_unchanged_changes_nothing(self):
        before = self.given()
        page = self.page()
        ticked = re.findall(r'name="lists" value="([^"]+)" checked', page.split("Which lists may Pet helper use?")[1]
                            .split("</fieldset>")[0])
        self.keep(*ticked)
        self.assertEqual(self.given(), before)
        self.assertIsNone(helpers.get(self.conn, self.helper.id).lists)  # still every list
        self.assertNotIn("helper_lists", [a[0] for a in self.audit(self.helper.id)])

    # ----- unticking a list takes it away on every route -----------------------------------------------------

    def test_every_helper_route_is_walked(self):
        found = {str(rule) for rule in self.app.url_map.iter_rules() if rule.endpoint.startswith("helper_api.")}
        self.assertEqual(found, no_health.WALKED)

    def test_unticking_one_list_removes_it_on_every_helper_route(self):
        helpers.set_yes(self.conn, self.helper.id, "health", True)
        self.assertIn("pets__treatments", self.given())
        self.assertIn("QZX1", json.dumps(self.get("/api/v1/attention").get_json()))
        checked = helpers.get(self.conn, self.helper.id)  # as a request checked just before the list went
        after = self.keep(*self.all_pets_but("pets__treatments", "pets__weigh_ins"), extra={"health": "yes"})
        self.assertNotIn("pets__treatments", after.lists)
        nowhere = self.get("/api/v1/tables/nothing__here/records").get_data(as_text=True)
        nowhere_one = self.get("/api/v1/tables/nothing__here/records/1").get_data(as_text=True)
        refused = self.post("/api/v1/proposals", {"request_key": "n", "why": "x",
                                                  "entries": [{"table": "nothing__here", "values": {"name": "x"}}]})
        for number, (name, record_id) in enumerate([("pets__treatments", self.ids["pets__treatments"]),
                                                    ("pets__weigh_ins", self.weigh)]):
            self.assertNotIn(name, self.given())
            self.assertEqual(self.get(f"/api/v1/tables/{name}/records").get_data(as_text=True), nowhere, name)
            self.assertEqual(self.get(f"/api/v1/tables/{name}/records/{record_id}").get_data(as_text=True),
                             nowhere_one, name)
            new = self.post("/api/v1/proposals", {"request_key": f"new-{number}", "why": "x",
                                                  "entries": [{"table": name, "values": {"notes": "x"}}]})
            change = self.post("/api/v1/proposals", {"request_key": f"ch-{number}", "why": "x", "entries": [
                {"kind": "change", "table": name, "id": record_id, "revision": 1, "set": {"notes": "x"}}]})
            for response in (new, change):
                self.assertEqual((response.status_code, response.get_json()), (404, refused.get_json()), name)
            for path in ("/api/v1/me", "/api/v1/guide", "/api/v1/tables", "/api/v1/attention", "/api/v1/batches",
                         "/api/v1/openapi.json"):
                response = self.get(path)
                self.assertEqual(response.status_code, 200, path)
                self.assertNotIn(f"({name})", response.get_data(as_text=True), path)
        self.assertNotIn("QZX1", json.dumps(self.get("/api/v1/attention").get_json()))  # its due treatment is gone
        self.assertIn("pets__given", self.given())  # the lists left ticked are still given
        with db.transaction(self.conn):
            self.assertFalse(helpers.still_current(self.conn, checked))  # a write checked before cannot land

    def test_a_link_into_a_list_taken_back_is_hidden_like_a_part_not_given(self):
        self.keep(*self.all_pets_but("pets__pets"))
        weigh = next(t for t in self.get("/api/v1/tables").get_json()["tables"] if t["table"] == "pets__weigh_ins")
        self.assertNotIn("pet", {c["name"] for c in weigh["columns"]})
        self.assertNotIn("Biscuit", self.get("/api/v1/tables/pets__weigh_ins/records").get_data(as_text=True))

    def test_the_health_and_access_hint_yeses_are_still_needed_on_top_of_a_list_tick(self):
        self.assertIn("pets__treatments", helpers.get(self.conn, self.helper.id).lists or PETS)
        self.assertFalse(self.given() & no_health.HEALTH)  # ticked lists, no health yes: still not given
        self.assertNotIn("QZH1", self.get(f"/api/v1/tables/{EXITS}/records").get_data(as_text=True))
        helpers.set_yes(self.conn, self.helper.id, "access_hints", True)
        self.assertIn("QZH1", self.get(f"/api/v1/tables/{EXITS}/records").get_data(as_text=True))
        self.keep(*[n for n in self.all_pets_but() if n != EXITS], extra={"access_hints": "yes"})
        self.assertEqual(self.get(f"/api/v1/tables/{EXITS}/records").status_code, 404)  # the yes gives no list

    def test_a_private_list_is_never_given_whatever_is_ticked(self):
        helper, key = helpers.issue(self.conn, self.data, "Care helper", "suggest", ["people", "medicine_doses"],
                                    ["people__people", "medicine_doses__doses"])
        self.assertEqual(helper.lists, ["medicine_doses__doses", "people__people"])
        helpers.set_yes(self.conn, helper.id, "health", True)
        self.assertNotIn("medicine_doses__doses", self.given(key))
        self.assertEqual(self.get("/api/v1/tables/medicine_doses__doses/records", key).status_code, 404)
        helpers.set_lists(self.conn, helper.id, self.registry, {"medicine_doses__doses"}, {"medicine_doses__doses"})
        self.assertNotIn("medicine_doses__doses", self.given(key))
        page = self.page()  # its only box is the one an owner says yes to by name, with a password (decision 0408)
        self.assertIn('name="sensitive" value="medicine_doses__doses" >', page)
        self.assertNotIn('name="lists" value="medicine_doses__doses"', page)
        self.assertNotIn('value="money__layouts"', self.page())

    def test_a_list_outside_its_parts_is_never_given(self):
        changed = helpers.set_lists(self.conn, self.helper.id, self.registry, {"people__people"}, {"people__people"})
        self.assertNotIn("people__people", changed.lists or [])
        self.assertNotIn("people__people", self.given())

    def test_a_turned_off_helper_can_have_a_list_taken_back_but_never_given(self):
        helpers.set_lists(self.conn, self.helper.id, self.registry, {"pets__weigh_ins"}, set())
        helpers.turn_off(self.conn, self.data, self.helper.id)
        with self.assertRaises(helpers.HelperOff):
            helpers.set_lists(self.conn, self.helper.id, self.registry, {"pets__weigh_ins"}, {"pets__weigh_ins"})
        gone = helpers.set_lists(self.conn, self.helper.id, self.registry, {"pets__pets"}, set())
        self.assertNotIn("pets__pets", gone.lists)

    def test_a_receipt_line_needs_the_stock_in_list_ticked(self):
        helper, key = helpers.issue(self.conn, self.data, "Shop helper", "suggest", ["stock"])
        line = {"request_key": "r1", "why": "Read off a receipt",
                "entries": [{"kind": proposals.UNMATCHED_LINE, "source": {"line": "INVENTED OATS 1KG 1 @ 3.10"}}]}
        every = helpers.part_lists(self.registry)["stock"]
        stock_in = next(n for n in every if self.registry[n].table.adjusts.get("adds"))
        helpers.set_lists(self.conn, helper.id, self.registry, {stock_in}, set())
        sent = self.post("/api/v1/proposals", line, key)
        self.assertEqual(sent.status_code, 404, sent.get_data(as_text=True))

    # ----- the history ---------------------------------------------------------------------------------------

    def test_each_change_is_one_line_in_the_history(self):
        self.keep(*self.all_pets_but("pets__weigh_ins"))
        self.keep(*self.all_pets_but())
        lines = [a for a in self.audit(self.helper.id) if a[0] == "helper_lists"]
        self.assertEqual([a[1] for a in lines], ["person", "person"])
        self.assertEqual(json.loads(lines[0][3])["taken_back"], ["pets__weigh_ins"])
        self.assertEqual(json.loads(lines[1][3])["given"], ["pets__weigh_ins"])
        self.assertNotIn("dph_", json.dumps(lines))

    # ----- a restore -----------------------------------------------------------------------------------------

    def test_a_restore_never_brings_back_a_list_taken_back_since(self):
        backups.daily(self.data, today=date(2026, 6, 1))  # the copy has every list
        self.keep(*self.all_pets_but("pets__weigh_ins"))
        self.conn.close()
        restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", "daily-2026-06-01.db"),
                        self.report.loaded)
        conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(conn.close)
        back = helpers.get(conn, self.helper.id)
        self.assertTrue(back.active)
        self.assertNotIn("pets__weigh_ins", back.lists)
        self.assertIn("pets__pets", back.lists)
        self.assertIn("helper_narrowed", [r[0] for r in conn.execute(
            "SELECT action FROM core__audit WHERE actor = ? AND record_id = ?", (restore.KEPT_ACTOR, self.helper.id))])

    def test_a_restore_keeps_a_list_taken_back_in_the_copy(self):
        self.keep(*self.all_pets_but("pets__weigh_ins"))
        backups.daily(self.data, today=date(2026, 6, 1))
        self.keep(*self.all_pets_but())
        self.conn.close()
        restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", "daily-2026-06-01.db"),
                        self.report.loaded)
        conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(conn.close)
        self.assertNotIn("pets__weigh_ins", helpers.get(conn, self.helper.id).lists)

    # ----- the page ------------------------------------------------------------------------------------------

    def test_the_add_form_shows_each_parts_lists_ticked_under_it_in_plain_words(self):
        page = self.page()
        for words in (SHOW_LISTS, HEALTH_LIST_LINE, LEAVES):
            self.assertIn(words, page)
        pets = page.split('value="pets"')[1].split('class="part"')[0]
        for title in ("Weigh-ins", 'Vet visits <strong class="sensitive-tag">Sensitive: medical</strong>'):
            self.assertIn(title, pets)
        self.assertRegex(pets, r'name="lists" value="pets__weigh_ins" checked')
        self.assertIn('input[name="modules"]:not(:checked)', page)  # shown only under a ticked part

    def test_whatever_is_sensitive_says_so_beside_its_box_with_the_reason(self):
        """Decision 0407: a person sees what they are ticking, before they tick it."""
        page = self.page()
        add = page.split("Which parts of your records?")[1]
        pets = add.split('value="pets"')[1].split('class="part"')[0]
        self.assertNotIn("Sensitive", pets.split('value="pets__weigh_ins"')[1].split("</label>")[0])
        self.assertRegex(pets, r"Vet visits <strong[^>]*>Sensitive: medical</strong></label><p[^>]*>Does not include: Cost</p>")
        self.assertIn('Let it use health lists <strong class="sensitive-tag">Sensitive: medical</strong>', page)
        self.assertIn("Cost (money)", page.split("Include sensitive details?")[1].split("</fieldset>")[0])

    def test_making_a_helper_with_some_lists_unticked_gives_only_the_ticked_ones(self):
        text = self.page()
        token = re.search(r'name="form_token" value="([^"]+)"', text).group(1)
        csrf = re.search(r'name="_csrf" value="([^"]+)"', text).group(1)
        made = self.client.post("/settings/connections", base_url=BASE, data={
            "_csrf": csrf, "form_token": token, "name": "Weigh-in helper", "access": "suggest",
            "modules": ["pets", "garden"], "lists_shown": "yes", "lists": ["pets__pets", "pets__weigh_ins"]})
        self.assertEqual(made.status_code, 201, made.get_data(as_text=True))
        helper = next(h for h in helpers.all_helpers(self.conn) if h.name == "Weigh-in helper")
        garden = helpers.part_lists(self.registry)["garden"]
        expected = sorted(["pets__pets", "pets__weigh_ins"] + (garden if len(garden) < 2 else []))
        self.assertEqual(helper.lists, expected)
        add = [r for r in self.audit(helper.id) if r[0] == "helper_add"][0]
        self.assertEqual(json.loads(add[3])["lists"], expected)

    def test_making_a_helper_with_no_list_ticked_is_refused_in_plain_words(self):
        text = self.page()
        token = re.search(r'name="form_token" value="([^"]+)"', text).group(1)
        csrf = re.search(r'name="_csrf" value="([^"]+)"', text).group(1)
        made = self.client.post("/settings/connections", base_url=BASE, data={
            "_csrf": csrf, "form_token": token, "name": "Empty helper", "access": "suggest", "modules": ["pets"],
            "lists_shown": "yes"})
        self.assertEqual(made.status_code, 422)
        self.assertIn(helpers.NO_LISTS, made.get_data(as_text=True))
        self.assertNotIn("Empty helper", [h.name for h in helpers.all_helpers(self.conn)])

    def test_the_card_offers_each_list_and_says_how_many_of_a_part_were_given(self):
        page = self.page()
        self.assertIn("Which lists may Pet helper use?", page)
        self.assertIn(CARD_HELP, page)
        self.keep(*self.all_pets_but("pets__weigh_ins", "pets__chart_notes"))
        self.assertIn("Parts: Home layout, Pets (4 of 6 lists)", self.page())
