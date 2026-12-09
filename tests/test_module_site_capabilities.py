"""Tests for the Site plans module (stage a): name-only saves, optional links, the folded form, sharing, helper and export.

These follow the draft's ACCEPTANCE.md checks 1 to 8 and 17 (now in git history); calculation, dependency views and
custom fields are later stages (decision 0176)."""
import csv
import io
import re
import shutil
import zipfile
from datetime import datetime, timezone

from support import ROOT, TempDirTestCase
from dashboard import __version__
from dashboard.core import db, export, helpers, modules, records, settings, startup, sync
from dashboard.core import sync_sharing as sharing
from dashboard.web.app import create_app

PORT = 5176
BASE = f"http://127.0.0.1:{PORT}"
MODULE = ROOT / "modules" / "site_capabilities"
TABLES = ("capabilities", "scenarios", "needs", "supports", "dependencies", "demands", "resupplies", "followups")
SECRET = "Invented private planning words"


class SiteCase(TempDirTestCase):
    MODULES = ("people", "stock", "site_capabilities")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.records = records.Records(self.conn, self.registry)

    def client(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def page(self, path, client=None):
        return (client or self.client()).get(path, base_url=BASE).get_data(as_text=True)

    def save(self, client, table, **values):
        return client.post(f"/t/site_capabilities__{table}/new", base_url=BASE, data={"_csrf": client.csrf, **values})

    def export(self):
        raw = export.build(self.conn, self.registry, __version__, now=datetime(2026, 12, 9, tzinfo=timezone.utc))
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            return {n: archive.read(n).decode("utf-8-sig") for n in archive.namelist()}


class SavingTests(SiteCase):
    def test_the_module_loads_with_no_problems_and_every_screen_opens(self):
        self.assertEqual(self.report.module_problems, {})
        module = modules.load_module(MODULE)
        self.assertEqual((module.requires, module.optional_requires, module.outbound_hosts), ([], ["people", "stock"], []))
        client = self.client()
        for table in TABLES:
            self.assertEqual(client.get(f"/t/site_capabilities__{table}", base_url=BASE).status_code, 200, table)
            self.assertEqual(client.get(f"/t/site_capabilities__{table}/new", base_url=BASE).status_code, 200, table)
        self.assertEqual(client.get("/sheet/site_capabilities/site_plan", base_url=BASE).status_code, 200)

    def test_a_capability_saves_with_only_a_name_and_nothing_else_is_filled_in_for_it(self):
        client = self.client()
        reply = self.save(client, "capabilities", name="Drinking water")
        self.assertEqual(reply.status_code, 302)
        row = self.conn.execute("SELECT * FROM site_capabilities__capabilities").fetchone()
        for column in ("purpose", "importance", "place", "state", "assessed_on", "assessed_by", "notes"):
            self.assertIsNone(row[column], column)
        page = self.page("/t/site_capabilities__capabilities", client)
        self.assertIn("Drinking water", page)
        for claim in ("available", "ready", "covered", "safe"):
            self.assertNotIn(claim, re.sub(r"<[^>]+>", " ", page).lower().replace("what you found", ""), claim)

    def test_a_name_is_still_needed(self):
        client = self.client()
        reply = self.save(client, "capabilities", name="")
        self.assertEqual(reply.status_code, 422)
        self.assertIn("is required", reply.get_data(as_text=True))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM site_capabilities__capabilities").fetchone()[0], 0)

    def test_it_saves_and_shows_with_stock_and_people_not_even_installed(self):
        shutil.rmtree(self.tmp / "modules" / "people")
        shutil.rmtree(self.tmp / "modules" / "stock")
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.registry = records.build_registry(self.report.loaded)
        client = self.client()
        self.assertIn("A name is enough to start", self.page("/", client))
        self.assertEqual(self.save(client, "capabilities", name="Keeping in touch").status_code, 302)

    def test_a_situation_and_a_follow_up_also_save_with_one_field(self):
        client = self.client()
        self.assertEqual(self.save(client, "scenarios", name="Power out").status_code, 302)
        self.assertEqual(self.save(client, "followups", what="Look at the torches").status_code, 302)
        scenario = self.conn.execute("SELECT * FROM site_capabilities__scenarios").fetchone()
        self.assertIsNone(scenario["duration_days"])
        follow = self.conn.execute("SELECT * FROM site_capabilities__followups").fetchone()
        self.assertEqual(follow["status"], "open")
        self.assertIsNone(follow["done_on"])


class LinkTests(SiteCase):
    def test_stock_and_people_links_are_optional_and_never_change_the_stock_count(self):
        water = self.records.create("stock__items", {"name": "Demo water", "category": "water", "drinking": True, "quantity": 12, "unit": "litres"})
        person = self.records.create("people__people", {"name": "Person A"})
        thing = self.records.create("site_capabilities__capabilities", {"name": "Drinking water"})
        bare = self.records.create("site_capabilities__supports", {"name": "A jug", "capability": thing, "role": "main"})
        linked = self.records.create("site_capabilities__supports", {
            "name": "Water jugs", "capability": thing, "role": "fallback", "item": water})
        self.records.update("site_capabilities__capabilities", thing, {"assessed_by": person})
        self.assertIsNone(self.records.get("site_capabilities__supports", bare)["item"])
        self.assertEqual(self.records.get("site_capabilities__supports", linked)["item"], water)
        self.assertEqual(self.records.get("stock__items", water)["quantity"], 12)
        self.records.delete("stock__items", water)  # the link is cleared; the supply row and its name stay
        after = self.records.get("site_capabilities__supports", linked)
        self.assertEqual((after["name"], after["item"]), ("Water jugs", None))

    def test_a_link_to_a_record_that_does_not_exist_is_refused_whole(self):
        thing = self.records.create("site_capabilities__capabilities", {"name": "Drinking water"})
        before = self.conn.execute("SELECT COUNT(*) FROM site_capabilities__supports").fetchone()[0]
        with self.assertRaises(records.ValidationError):
            self.records.create("site_capabilities__supports", {"name": "Jug", "capability": thing, "role": "main", "item": 999})
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM site_capabilities__supports").fetchone()[0], before)

    def test_a_saved_link_is_kept_when_stock_is_switched_off_and_the_name_only_form_still_works(self):
        water = self.records.create("stock__items", {"name": "Demo water", "category": "water", "drinking": True, "quantity": 1, "unit": "litres"})
        thing = self.records.create("site_capabilities__capabilities", {"name": "Drinking water"})
        support = self.records.create("site_capabilities__supports", {
            "name": "Water jugs", "capability": thing, "role": "main", "item": water})
        settings.set_module_enabled(self.conn, "stock", False)
        client = self.client()
        self.assertEqual(self.save(client, "capabilities", name="Keeping in touch").status_code, 302)
        self.assertEqual(self.records.get("site_capabilities__supports", support)["item"], water)

    def test_a_thing_with_a_supply_or_a_dependency_cannot_be_deleted_by_accident(self):
        thing = self.records.create("site_capabilities__capabilities", {"name": "Drinking water"})
        other = self.records.create("site_capabilities__capabilities", {"name": "Pumping"})
        self.records.create("site_capabilities__dependencies", {"capability": thing, "depends_on": other})
        with self.assertRaises(records.ValidationError):
            self.records.delete("site_capabilities__capabilities", other)


class FoldedFormTests(SiteCase):
    def test_the_first_form_shows_the_name_and_why_it_matters_and_folds_the_rest_closed(self):
        page = self.page("/t/site_capabilities__capabilities/new")
        self.assertIn('<details class="more-details" id="more-details">', page)
        self.assertIn("<summary>More details</summary>", page)
        before, folded = page.split('<details class="more-details"', 1)
        for shown in ('name="name"', 'name="purpose"'):
            self.assertIn(shown, before)
        for tucked in ("importance", "place", "state", "assessed_on", "assessed_by", "notes"):
            self.assertNotIn(f'name="{tucked}"', before, tucked)
            self.assertIn(f'name="{tucked}"', folded, tucked)
        self.assertNotIn(" open", folded.split(">", 1)[0])  # closed to start
        self.assertNotRegex(page, r"<script[^>]*>[^<]*more-details")  # a plain details element: no script needed

    def test_the_fold_opens_by_itself_when_a_hidden_field_has_a_problem_or_a_saved_value(self):
        client = self.client()
        bad = self.save(client, "capabilities", name="Drinking water", state="available")  # needs Checked on
        self.assertEqual(bad.status_code, 422)
        self.assertRegex(bad.get_data(as_text=True), r'<details class="more-details" id="more-details" open>')
        thing = self.records.create("site_capabilities__capabilities", {"name": "Drinking water", "importance": "essential"})
        self.assertRegex(self.page(f"/t/site_capabilities__capabilities/{thing}?mode=edit", client),
                         r'<details class="more-details" id="more-details" open>')
        plain = self.records.create("site_capabilities__capabilities", {"name": "Keeping in touch"})
        self.assertIn('<details class="more-details" id="more-details">',
                      self.page(f"/t/site_capabilities__capabilities/{plain}?mode=edit", client))

    def test_every_hidden_field_still_saves_through_the_folded_form(self):
        client = self.client()
        place = self.records.create("stock__places", {"name": "Store room"})
        reply = self.save(client, "capabilities", name="Drinking water", purpose="Water to drink", importance="essential",
                          place=str(place), state="check_needed", notes=SECRET)
        self.assertEqual(reply.status_code, 302)
        row = self.conn.execute("SELECT * FROM site_capabilities__capabilities").fetchone()
        self.assertEqual((row["importance"], row["place"], row["state"], row["notes"]), ("essential", place, "check_needed", SECRET))

    def test_a_field_that_is_always_required_cannot_be_folded_away(self):
        label = MODULE / "labels.toml"
        table = ROOT / "modules" / "site_capabilities" / "tables.toml"
        folder = self.tmp / "bad"
        shutil.copytree(MODULE, folder)
        (folder / "labels.toml").write_text(label.read_text(encoding="utf-8").replace(
            "columns.name = { label", "columns.name = { more = true, label", 1), encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        self.assertIn("can't sit behind More details", str(caught.exception))
        self.assertTrue(table.exists())

    def test_the_words_never_claim_a_site_is_safe_ready_or_covered(self):
        text = " ".join((MODULE / name).read_text(encoding="utf-8") for name in ("labels.toml", "sheets.toml", "module.toml"))
        text += " ".join(self.page(f"/t/site_capabilities__{t}/new") for t in TABLES)
        for claim in re.finditer(r"\b(safe|ready|covered|certified|compliant)\b", text.lower()):
            before = text.lower()[max(0, claim.start() - 60):claim.start()]
            self.assertRegex(before, r"\b(not|never|no|nor|without|nothing|neither|or)\b", text[claim.start() - 60:claim.end()])


class SharingAndPrivacyTests(SiteCase):
    def test_every_list_starts_only_on_this_computer_and_writes_nothing_to_the_change_log(self):
        thing = self.records.create("site_capabilities__capabilities", {"name": "Drinking water", "notes": SECRET})
        scenario = self.records.create("site_capabilities__scenarios", {"name": "Power out"})
        self.records.create("site_capabilities__needs", {"scenario": scenario, "capability": thing})
        current = sharing.current(self.conn, self.registry)
        for table in TABLES:
            self.assertEqual(current[f"site_capabilities__{table}"], "local", table)
        self.assertEqual([e for e in sync.changes(self.conn, limit=10_000)
                          if e["table_name"].startswith("site_capabilities__")], [])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__sharing_choices").fetchone()[0], 0)

    def test_no_field_asks_for_a_code_or_an_id_and_notes_are_private_and_never_travel(self):
        module = modules.load_module(MODULE)
        for table in module.tables.values():
            self.assertEqual(table.travels, "never")
            self.assertFalse(table.suggestions)
        for table in module.tables.values():
            for column in table.columns.values():
                if column.name == "notes" and column.type == "longtext":
                    self.assertTrue(column.sensitive)


class HelperAndExportTests(SiteCase):
    def fill(self):
        thing = self.records.create("site_capabilities__capabilities", {
            "name": "Drinking water", "purpose": "Water to drink", "notes": SECRET})
        self.records.create("site_capabilities__followups", {"what": "Look at the jugs", "capability": thing, "notes": SECRET})
        return thing

    def test_the_export_has_names_but_leaves_private_notes_out_and_lists_them_by_label_only(self):
        self.fill()
        files = self.export()
        rows = list(csv.reader(io.StringIO(files["site_capabilities__capabilities.csv"])))
        self.assertIn("Thing to keep working", rows[0])
        self.assertEqual(rows[1][rows[0].index("Thing to keep working")], "Drinking water")
        self.assertNotIn("Private notes", rows[0])
        self.assertFalse(any(SECRET in text for text in files.values()))

    def test_a_granted_helper_may_look_but_never_sees_private_notes_and_may_not_suggest(self):
        self.fill()
        _, key = helpers.issue(self.conn, self.data, "Plan reader", "read", ["site_capabilities"])
        auth = {"Authorization": f"Bearer {key}"}
        client = self.client()
        reply = client.get("/api/v1/tables/site_capabilities__capabilities/records", base_url=BASE, headers=auth)
        self.assertEqual(reply.status_code, 200)
        self.assertIn("Drinking water", reply.get_data(as_text=True))
        self.assertNotIn(SECRET, reply.get_data(as_text=True))
        sent = client.post("/api/v1/suggestions", base_url=BASE, headers=auth, json={"suggestions": [
            {"table": "site_capabilities__capabilities", "values": {"name": "Invented"}}]})
        self.assertGreaterEqual(sent.status_code, 400)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM site_capabilities__capabilities").fetchone()[0], 1)

    def test_a_helper_without_a_grant_sees_no_site_plans(self):
        self.fill()
        _, other = helpers.issue(self.conn, self.data, "Stock reader", "read", ["stock"])
        auth = {"Authorization": f"Bearer {other}"}
        client = self.client()
        self.assertNotIn("site_capabilities__", client.get("/api/v1/tables", base_url=BASE, headers=auth).get_data(as_text=True))
        reply = client.get("/api/v1/tables/site_capabilities__capabilities/records", base_url=BASE, headers=auth)
        self.assertEqual(reply.status_code, 404)

    def test_the_sheet_prints_names_and_open_follow_ups_but_no_private_notes(self):
        self.fill()
        sheet = self.page("/sheet/site_capabilities/site_plan")
        self.assertIn("Drinking water", sheet)
        self.assertIn("Look at the jugs", sheet)
        self.assertNotIn(SECRET, sheet)
        self.assertIn("not proof that the site is safe or supplied", sheet)


class SwitchingAndExampleTests(SiteCase):
    def test_switching_it_off_hides_the_pages_and_keeps_every_record_and_other_module(self):
        water = self.records.create("stock__items", {"name": "Demo water", "category": "water", "drinking": True, "quantity": 3, "unit": "litres"})
        thing = self.records.create("site_capabilities__capabilities", {"name": "Drinking water"})
        settings.set_module_enabled(self.conn, "site_capabilities", False)
        client = self.client()
        self.assertEqual(client.get("/t/site_capabilities__capabilities", base_url=BASE).status_code, 404)
        self.assertEqual(self.records.get("stock__items", water)["quantity"], 3)
        settings.set_module_enabled(self.conn, "site_capabilities", True)
        self.assertEqual(self.records.get("site_capabilities__capabilities", thing)["name"], "Drinking water")

    def test_the_migration_matches_the_tables_and_touches_only_its_own_tables(self):
        module = modules.load_module(MODULE)
        from dashboard.core.schema import next_migration_sql
        self.assertIsNone(next_migration_sql(module))
        sql = (MODULE / "migrations" / "0001_first_tables.sql").read_text(encoding="utf-8")
        made = set(re.findall(r"CREATE TABLE (\w+)", sql))
        self.assertEqual(made, {f"site_capabilities__{t}" for t in TABLES})

    def test_the_garcia_example_loads_with_no_repeated_lines_and_a_name_only_capability(self):
        text = (ROOT / "examples" / "households" / "garcia.toml").read_text(encoding="utf-8")
        self.assertIn('"routines", "site_capabilities", "stock"', text)
        block = text.split("# ---- Site plans", 1)[1].split("# ---- Readiness", 1)[0]
        names = re.findall(r'^(?:name|what) = "([^"]+)"', block, re.M)
        self.assertEqual(len(names), len(set(names)), names)
        self.assertIn("Keeping in touch", names)
        self.assertEqual(len(re.findall(r"^\[\[site_capabilities\.capabilities\]\]", text, re.M)), 2)
