"""Tests for the Grab list module: checked links that never break a row, private places and notes kept off every output, and a complete printed sheet (decision 0178)."""
import io
import re
import shutil
import zipfile
from datetime import datetime, timezone

from support import ROOT, TempDirTestCase
from dashboard import __version__
from dashboard.core import db, export, helpers, modules, proposals, records, settings, startup, watch
from dashboard.core.proposals import ProposalError
from dashboard.web.app import create_app

PORT = 5178
BASE = f"http://127.0.0.1:{PORT}"
TABLE = "grab_list__things"
PRIVATE_NOTE = "Invented private grab note 4410"
DOC_NOTE = "Invented document note 7712"
HIDDEN_SPOT = "Invented hidden drawer"


class GrabListCase(TempDirTestCase):
    MODULES = ("people", "stock", "documents", "grab_list")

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
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT

    def store(self):
        """Records with the tables a page would see now: modules switched on whose requirements are on."""
        on = settings.enabled_modules(self.conn)
        loaded = [m for m in self.report.loaded if m.name in on]
        return records.Records(self.conn, records.build_registry(loaded))

    def switch(self, **on):
        for name, value in on.items():
            settings.set_module_enabled(self.conn, name, value)

    def client(self):
        client = self.app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = self.app.config["CSRF_TOKEN"]
        return client

    def page(self, path, client=None, status=200):
        reply = (client or self.client()).get(path, base_url=BASE)
        self.assertEqual(reply.status_code, status, path)
        return reply.get_data(as_text=True)

    def place(self, name, inside=None):
        return self.store().create("stock__places", {"name": name, "inside": inside})

    def person(self, name):
        return self.store().create("people__people", {"name": name})

    def paper(self, name="Family papers", place=None, **values):
        return self.store().create("documents__documents", {"name": name, "kind": "other", "place": place, **values})

    def row(self, name, **values):
        return self.store().create(TABLE, {"name": name, **values})

    def sheet(self, version="redacted"):
        """The sheet as a person gets it: a pressed button, redacted unless the detailed one is chosen (0360)."""
        client = self.client()
        data = {"_csrf": client.csrf, "version": version, "confirm": "yes"}
        return client.post("/sheet/grab_list/grab_list", data=data, base_url=BASE).get_data(as_text=True)

    def export(self):
        raw = export.build(self.conn, self.store().registry, __version__, now=datetime(2026, 12, 10, tzinfo=timezone.utc))
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            return {n: archive.read(n).decode("utf-8-sig") for n in archive.namelist()}


class GrabListLinkTests(GrabListCase):
    def test_module_loads_needs_people_and_stock_with_documents_optional_and_every_screen_opens(self):
        module = modules.load_module(ROOT / "modules" / "grab_list")
        self.assertEqual((module.requires, module.optional_requires, module.outbound_hosts),
                         (["people", "stock"], ["documents"], []))
        for path in (f"/t/{TABLE}", f"/t/{TABLE}/new", "/sheet/grab_list/grab_list"):
            self.page(path)

    def test_a_row_links_to_a_stock_item_a_place_a_document_and_a_person(self):
        store = self.store()
        hall = self.place("Hall closet")
        item = store.create("stock__items", {"name": "Go-bag torch", "category": "power"})
        paper = self.paper("Family papers", hall)
        carer = self.person("Maria Garcia")
        row = self.row("Torch", place=hall, item=item, document=paper, carrier=carer)
        saved = self.store().get(TABLE, row)
        self.assertEqual((saved["place"], saved["item"], saved["document"], saved["carrier"]), (hall, item, paper, carer))
        page = self.page(f"/t/{TABLE}/{row}")
        for text in ("Hall closet", "Go-bag torch", "Family papers", "Maria Garcia"):
            self.assertIn(text, page)

    def test_a_form_save_links_a_document_and_the_label_says_it_is_only_a_link(self):
        paper = self.paper("Lease agreement")
        client = self.client()
        reply = client.post(f"/t/{TABLE}/new", data={"_csrf": client.csrf, "name": "Lease", "priority": "next",
                                                     "document": str(paper)}, base_url=BASE)
        self.assertIn(reply.status_code, (200, 302))
        self.assertEqual(self.store().get(TABLE, 1)["document"], paper)
        self.assertIn("never what is on it", self.page(f"/t/{TABLE}/new"))

    def test_deleting_a_stock_item_a_place_or_a_person_keeps_the_row_in_its_own_words(self):
        store = self.store()
        hall = self.place("Hall closet")
        item = store.create("stock__items", {"name": "Go-bag torch", "category": "power"})
        carer = self.person("Maria Garcia")
        row = self.row("Torch and spare batteries", place=hall, item=item, carrier=carer)
        store.delete("stock__items", item)
        store.delete("people__people", carer)
        store.delete("stock__places", hall)
        saved = self.store().get(TABLE, row)
        self.assertEqual((saved["name"], saved["item"], saved["carrier"], saved["place"]),
                         ("Torch and spare batteries", None, None, None))
        sheet = self.sheet()
        self.assertIn("Torch and spare batteries", sheet)
        self.assertNotIn("Go-bag torch", sheet)
        self.assertNotIn("Maria Garcia", sheet)

    def test_deleting_a_document_keeps_the_row_in_its_own_words_with_the_link_cleared(self):
        paper = self.paper("Family papers")
        row = self.row("Family papers", document=paper, priority="first")
        self.store().delete("documents__documents", paper)
        saved = self.store().get(TABLE, row)
        self.assertEqual((saved["name"], saved["document"]), ("Family papers", None))
        self.assertIn("Family papers", self.sheet())
        self.assertIn("Family papers", self.page(f"/t/{TABLE}/{row}?mode=edit"))
        self.store().update(TABLE, row, {"name": "Family papers, in the blue folder"})
        self.assertEqual(self.store().get(TABLE, row)["name"], "Family papers, in the blue folder")

    def test_switching_documents_off_keeps_the_row_and_the_link_by_its_id(self):
        paper = self.paper("Family papers")
        row = self.row("Family papers", document=paper)
        self.switch(documents=False)
        store = self.store()
        self.assertIn(TABLE, store.registry)
        self.assertNotIn("documents__documents", store.registry)
        store.update(TABLE, row, {"name": "Papers folder"})
        self.assertEqual(store.get(TABLE, row)["document"], paper)
        with self.assertRaises(records.ValidationError):
            store.update(TABLE, row, {"document": None})
        page = self.page(f"/t/{TABLE}/{row}?mode=edit")
        self.assertIn("A Document link is saved. Switch on Documents to see or change it.", page)
        self.assertIn("Papers folder", self.sheet())
        self.switch(documents=True)
        self.assertIn("Family papers", self.page(f"/t/{TABLE}/{row}"))

    def test_a_row_with_no_links_at_all_is_a_complete_row(self):
        row = self.row("Spare glasses")
        self.assertEqual(self.store().get(TABLE, row)["priority"], "next")
        self.assertIn("Spare glasses", self.sheet())

    def test_a_row_with_no_carrier_asks_who_would_take_it_and_a_carrier_stops_the_question(self):
        row = self.row("Water bottles")
        asks = [g.message for g in watch.gaps(self.conn, self.store().registry) if g.table == TABLE]
        self.assertEqual(asks, ["Who would take Water bottles? Choose a person, or leave it until your household has decided."])
        self.store().update(TABLE, row, {"carrier": self.person("Carlos Garcia")})
        self.assertEqual([g for g in watch.gaps(self.conn, self.store().registry) if g.table == TABLE], [])

    def test_adding_a_row_changes_nothing_in_the_records_it_points_at(self):
        paper = self.paper("Family papers", self.place("Study"))
        before = dict(self.store().get("documents__documents", paper))
        self.row("Family papers", document=paper)
        self.assertEqual(dict(self.store().get("documents__documents", paper)), before)


class GrabListPrivacyTests(GrabListCase):
    def private_row(self):
        study = self.place("Study")
        paper = self.paper("Family papers", study, notes=DOC_NOTE)
        return self.row("Family papers", priority="first", document=paper, private_place=HIDDEN_SPOT, notes=PRIVATE_NOTE,
                        place=None, carrier=self.person("Jane Smith"))

    def test_a_private_place_and_private_notes_are_not_in_the_sheet_the_list_the_export_or_a_helper_read(self):
        self.private_row()
        self.row("Torch", place=self.place("Hall closet"))
        sheet = self.sheet()
        self.assertIn("Family papers", sheet)
        self.assertIn("Jane Smith", sheet)
        self.assertIn("Hall closet", sheet)
        self.assertNotIn("This sheet includes private details", sheet)
        client = self.client()
        listing = self.page(f"/t/{TABLE}", client)
        files = self.export()
        mine = [n for n, v in files.items() if "Family papers" in v and "What to take" in v]
        self.assertTrue(mine, list(files))  # the Grab list's own export is there, and it is the one checked
        text = "\n".join(files[n] for n in mine)
        _, granted = helpers.issue(self.conn, self.data, "Grab list reader", "read", ["grab_list"])
        reply = client.get(f"/api/v1/tables/{TABLE}/records", base_url=BASE, headers={"Authorization": f"Bearer {granted}"})
        self.assertEqual(reply.status_code, 200)
        helper = reply.get_data(as_text=True)
        self.assertIn("Family papers", helper)
        for private in (PRIVATE_NOTE, HIDDEN_SPOT, DOC_NOTE):
            for where, body in (("sheet", sheet), ("list", listing), ("export", text), ("helper", helper)):
                self.assertNotIn(private, body, (private, where))

    def test_a_linked_documents_own_place_and_notes_never_print_through_the_row(self):
        study = self.place("Study")
        paper = self.paper("Family papers", study, notes=DOC_NOTE)
        self.row("Family papers", document=paper, priority="first")
        sheet = self.sheet()
        self.assertNotIn("Study", sheet)
        self.assertNotIn(DOC_NOTE, sheet)

    def test_the_private_place_and_notes_wait_behind_show_and_never_travel(self):
        table = modules.load_module(ROOT / "modules" / "grab_list").tables["things"]
        self.assertEqual((table.travels, table.suggestions), ("never", False))
        for name in ("private_place", "notes"):
            self.assertTrue(table.columns[name].sensitive, name)
            self.assertEqual(table.columns[name].travels, "never", name)
        row = self.private_row()
        page = self.page(f"/t/{TABLE}/{row}")
        self.assertNotIn(PRIVATE_NOTE, page)
        self.assertNotIn(HIDDEN_SPOT, page)

    def test_there_is_no_field_for_a_number_a_code_or_a_copy(self):
        table = modules.load_module(ROOT / "modules" / "grab_list").tables["things"]
        self.assertEqual(set(table.columns), {"name", "priority", "rank", "place", "private_place", "item",
                                              "document", "carrier", "notes"})
        words = (ROOT / "modules" / "grab_list" / "labels.toml").read_text(encoding="utf-8")
        self.assertIn("never a code, a combination or a number.", words)
        self.assertEqual(table.columns["private_place"].guard, "where_kept")
        self.assertIn("Do not type its number.", words)

    def test_a_helper_may_not_suggest_rows(self):
        helper, _ = helpers.issue(self.conn, self.data, "Grab helper", "suggest", ["grab_list"])
        with self.assertRaises(ProposalError):
            proposals.submit(self.conn, self.store().registry, helper, {
                "request_key": "g-1", "why": "Invented.",
                "entries": [{"table": TABLE, "values": {"name": "Torch", "priority": "first"}}]})

    def test_the_sheet_says_what_the_household_wrote_and_claims_nothing_about_being_prepared(self):
        self.row("Torch", place=self.place("Hall closet"), priority="first")
        sheet = self.sheet().lower()
        self.assertIn("follow current local instructions", sheet)
        self.assertIn("the list your household wrote", sheet)
        for claim in ("you are safe", "is safe", "prepared", "ready", "complete list", "all set"):
            self.assertNotIn(claim, sheet, claim)


class GrabListSheetTests(GrabListCase):
    def test_every_row_prints_with_a_count_and_nothing_is_cut(self):
        hall = self.place("Hall closet")
        with db.transaction(self.conn):
            for n in range(201):
                self.store().create_in(TABLE, {"name": f"Invented thing {n:03d}", "place": hall, "priority": "next"})
        sheet = self.sheet()
        self.assertEqual(len(re.findall(r"Invented thing \d{3}", sheet)), 201)
        self.assertIn("201 things", sheet)
        self.assertNotIn("Not complete", sheet)
        self.assertIn("Printed ", sheet)

    def test_the_three_sections_keep_their_order_and_their_own_counts(self):
        hall = self.place("Hall closet")
        self.row("Second thing", priority="first", rank=2, place=hall)
        self.row("First thing", priority="first", rank=1, place=hall)
        self.row("Later thing", priority="next", place=hall)
        self.row("Spare thing", priority="if_time", place=hall)
        sheet = self.sheet()
        self.assertLess(sheet.index("Take first"), sheet.index("Take next"))
        self.assertLess(sheet.index("Take next"), sheet.index("Only if there is time"))
        self.assertLess(sheet.index("First thing"), sheet.index("Second thing"))
        self.assertLess(sheet.index("Second thing"), sheet.index("Later thing"))
        self.assertLess(sheet.index("Later thing"), sheet.index("Spare thing"))
        self.assertIn("2 things", sheet)
        self.assertEqual(sheet.count("1 thing<"), 2)

    def test_a_moved_place_prints_its_new_full_path_and_an_empty_sheet_says_so(self):
        self.assertIn("data-empty-list", self.sheet())
        kitchen, garage = self.place("Kitchen"), self.place("Garage")
        shelf = self.place("Shelf 3", kitchen)
        self.row("Torch", place=shelf)
        self.assertIn("Kitchen › Shelf 3", self.sheet())
        self.store().update("stock__places", shelf, {"inside": garage})
        self.assertIn("Garage › Shelf 3", self.sheet())

    def test_other_sheets_keep_their_row_cap(self):
        from dashboard.web import sheets
        self.assertEqual(sheets.ROW_LIMIT, 200)
        module = modules.load_module(ROOT / "modules" / "grab_list")
        self.assertTrue(all(s["complete"] for sheet in module.sheets for s in sheet["sections"]))
