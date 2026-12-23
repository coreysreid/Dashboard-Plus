"""Tests for the Home inventory module: belongings by full place path, a complete sheet, and private details kept off it (decision 0175)."""
import io
import re
import shutil
import zipfile
from datetime import datetime, timezone

from support import ROOT, TempDirTestCase
from dashboard import __version__
from dashboard.core import db, export, helpers, modules, records, settings, startup, watch
from dashboard.web.app import create_app

PORT = 5175
BASE = f"http://127.0.0.1:{PORT}"
SERIAL = "DEMO-SERIAL-7781"
PAID = "1234.56"
RECEIPT = "Blue paperwork folder"
NOTE = "Invented private note"
TABLE = "home_inventory__belongings"


class HomeInventoryTestCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        for name in ("stock", "home_inventory"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.records = records.Records(self.conn, self.registry)

    def place(self, name, inside=None):
        values = {"name": name}
        if inside:
            values["inside"] = inside
        return self.records.create("stock__places", values)

    def belonging(self, name, room=None, **values):
        return self.records.create(TABLE, {"name": name, "room": room, **values})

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

    def sheet(self, version="redacted", client=None):
        """The sheet as a person gets it: a pressed button, redacted unless the detailed one is chosen (0360)."""
        client = client or self.client()
        data = {"_csrf": client.csrf, "version": version, "confirm": "yes"}
        return client.post("/sheet/home_inventory/claim_list", data=data, base_url=BASE).get_data(as_text=True)

    def export(self):
        raw = export.build(self.conn, self.registry, __version__, now=datetime(2026, 12, 9, tzinfo=timezone.utc))
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            return {n: archive.read(n).decode("utf-8-sig") for n in archive.namelist()}


class HomeInventoryTests(HomeInventoryTestCase):
    def test_module_loads_needs_only_stock_and_every_screen_opens(self):
        self.assertEqual(self.report.module_problems, {})
        module = modules.load_module(ROOT / "modules" / "home_inventory")
        self.assertEqual((module.requires, module.outbound_hosts), (["stock"], []))
        client = self.client()
        for path in ("/t/home_inventory__belongings", "/t/home_inventory__belongings/new", "/sheet/home_inventory/claim_list"):  # the sheet opens on its choice
            self.assertEqual(client.get(path, base_url=BASE).status_code, 200, path)
        self.assertIn("Add one belonging, starting with a room you know well.",
                      (ROOT / "modules" / "home_inventory" / "labels.toml").read_text(encoding="utf-8"))

    def test_201_belongings_print_as_201_rows_with_a_count_and_no_cut(self):
        room = self.place("Study")
        with db.transaction(self.conn):
            for n in range(201):
                self.records.create_in(TABLE, {"name": f"Invented belonging {n:03d}", "room": room})
        sheet = self.sheet()
        self.assertEqual(len(re.findall(r"Invented belonging \d{3}", sheet)), 201)
        self.assertIn("201 belongings", sheet)
        self.assertNotIn("Not complete", sheet)
        self.assertIn("Printed ", sheet)
        self.assertIn("Invented belonging 200", sheet)

    def test_one_belonging_is_counted_in_the_singular(self):
        self.belonging("Lamp", self.place("Study"))
        self.assertIn("1 belonging<", self.sheet())

    def test_same_name_shelves_in_different_rooms_stay_apart_by_full_path(self):
        kitchen, garage = self.place("Kitchen"), self.place("Garage")
        pantry = self.place("Pantry", kitchen)
        shelf_k, shelf_g = self.place("Shelf 3", pantry), self.place("Shelf 3", garage)
        self.belonging("Rice cooker", shelf_k)
        self.belonging("Paint tin", shelf_g)
        self.belonging("Kettle", kitchen)
        sheet = self.sheet()
        for heading in ("Kitchen › Pantry › Shelf 3", "Garage › Shelf 3"):
            self.assertEqual(sheet.count(heading), 1, heading)
        # Garage, then the Kitchen itself, then the places inside it
        order = [sheet.index(h) for h in ("Garage › Shelf 3", "Kitchen <", "Kitchen › Pantry › Shelf 3")]
        self.assertEqual(order, sorted(order))
        self.assertLess(sheet.index("Garage › Shelf 3"), sheet.index("Paint tin"))
        self.assertLess(sheet.index("Paint tin"), sheet.index("Kettle"))
        self.assertLess(sheet.index("Kettle"), sheet.index("Kitchen › Pantry › Shelf 3"))
        self.assertLess(sheet.index("Kitchen › Pantry › Shelf 3"), sheet.index("Rice cooker"))

    def test_a_moved_place_shows_its_new_path(self):
        kitchen, garage = self.place("Kitchen"), self.place("Garage")
        shelf = self.place("Shelf 3", kitchen)
        self.belonging("Rice cooker", shelf)
        self.assertIn("Kitchen › Shelf 3", self.sheet())
        self.records.update("stock__places", shelf, {"inside": garage})
        sheet = self.sheet()
        self.assertIn("Garage › Shelf 3", sheet)
        self.assertNotIn("Kitchen › Shelf 3", sheet)

    def test_a_belonging_with_no_place_is_listed_last_under_its_own_heading(self):
        self.belonging("Lost lamp")
        self.belonging("Desk", self.place("Study"))
        sheet = self.sheet()
        self.assertIn("No place chosen", sheet)
        self.assertLess(sheet.index("Desk"), sheet.index("Lost lamp"))

    def test_each_group_has_a_heading_row_in_its_table_head_so_it_repeats_on_a_new_page(self):
        self.belonging("Desk", self.place("Study"))
        sheet = self.sheet()
        self.assertRegex(sheet, r'<thead>\s*<tr class="group-row"><th[^>]*>Study')
        self.assertIn("thead { display: table-header-group; }", sheet)

    def test_private_details_are_not_on_the_sheet_the_list_the_export_or_a_helper_read(self):
        room = self.place("Study")
        self.belonging("Laptop", room, serial=SERIAL, paid=PAID, receipt_kept=RECEIPT, photos_kept="Backup folder",
                       notes=NOTE, make_model="ExampleBook")
        sheet = self.sheet()
        self.assertIn("Laptop", sheet)
        self.assertIn("ExampleBook", sheet)
        self.assertNotIn("This sheet includes private details", sheet)
        client = self.client()
        listing = self.page("/t/home_inventory__belongings", client)
        text = "\n".join(self.export().values())
        _, granted = helpers.issue(self.conn, self.data, "Inventory reader", "read", ["home_inventory"])
        reply = client.get("/api/v1/tables/home_inventory__belongings/records", base_url=BASE,
                           headers={"Authorization": f"Bearer {granted}"})
        self.assertEqual(reply.status_code, 200)
        helper = reply.get_data(as_text=True)
        self.assertIn("Laptop", helper)
        for private in (SERIAL, PAID, "1,234", RECEIPT, "Backup folder", NOTE):
            for where, body in (("sheet", sheet), ("list", listing), ("export", text), ("helper", helper)):
                self.assertNotIn(private, body, (private, where))
        self.assertNotIn("<th>Serial number", sheet)

    def test_sensitive_details_start_only_on_this_computer(self):
        table = modules.load_module(ROOT / "modules" / "home_inventory").tables["belongings"]
        self.assertEqual(table.travels, "never")
        for name in ("serial", "paid", "receipt_kept", "photos_kept", "notes"):
            self.assertTrue(table.columns[name].sensitive, name)
            self.assertEqual(table.columns[name].travels, "never", name)

    def test_a_blank_serial_is_allowed_and_laptops_stay_separate_rows(self):
        room = self.place("Study")
        self.belonging("Laptop", room, serial="DEMO-A")
        self.belonging("Laptop", room, serial="DEMO-B")
        self.belonging("Laptop", room)
        self.assertEqual(self.sheet().count("Laptop"), 3)

    def test_a_missing_room_asks_the_specific_question(self):
        self.belonging("Lamp")
        asks = [g.message for g in watch.gaps(self.conn, self.registry) if g.table == TABLE]
        self.assertEqual(asks, ["Which room or place holds Lamp? Add it so your inventory is easier to use."])

    def test_a_place_that_still_holds_a_belonging_cannot_be_deleted(self):
        room = self.place("Study")
        self.belonging("Lamp", room)
        with self.assertRaises(Exception):
            self.records.delete("stock__places", room)

    def test_other_sheets_keep_their_row_cap(self):
        from dashboard.web import sheets
        self.assertEqual(sheets.ROW_LIMIT, 200)
        module = modules.load_module(ROOT / "modules" / "stock")
        self.assertFalse(any(s["complete"] for sheet in module.sheets for s in sheet["sections"]))
