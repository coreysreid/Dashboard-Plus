"""Tests for the redacted or detailed choice on printed sheets and the export (decisions 0360 to 0362): pressed buttons, redacted first, private values never in a redacted page, no secrets either way."""
import io
import json
import zipfile

from support import ROOT
from dashboard.core import export, modules
import test_module_grab_list as grab
import test_module_home_inventory as inv
from test_module_home_inventory import BASE, HomeInventoryTestCase, NOTE, PAID, RECEIPT, SERIAL

SHEET = "/sheet/home_inventory/claim_list"


class SheetChoiceTests(HomeInventoryTestCase):
    def belongings(self):
        room = self.place("Study")
        self.belonging("Laptop", room, serial=SERIAL, paid=PAID, receipt_kept=RECEIPT, photos_kept="Backup folder",
                       notes=NOTE, make_model="ExampleBook")

    def post(self, client, **form):
        return client.post(SHEET, data={"_csrf": client.csrf, **form}, base_url=BASE).get_data(as_text=True)

    def test_the_address_alone_asks_and_holds_no_value_in_its_markup(self):
        self.belongings()
        client = self.client()
        for path in (SHEET, SHEET + "?version=detailed&confirm=yes"):
            page = self.page(path, client)
            self.assertIn("Show redacted sheet", page)
            self.assertIn("Show detailed sheet", page)
            self.assertLess(page.index("Show redacted sheet"), page.index("Show detailed sheet"), "redacted comes first")
            self.assertIn("(suggested)", page)
            self.assertIn("safe to hand to a visitor", page)
            self.assertIn("anyone holding the paper can read", page)
            self.assertNotIn("data-print", page)
            for private in (SERIAL, PAID, RECEIPT, "Laptop"):
                self.assertNotIn(private, page)
            for label in ("Serial number", "What you paid"):  # labels only, never a value
                self.assertIn(label, page, "the choice names what the detailed sheet adds, by label only")

    def test_the_redacted_sheet_never_carries_a_private_value_or_a_private_heading(self):
        self.belongings()
        page = self.post(self.client(), version="redacted")
        self.assertIn("Laptop", page)
        self.assertIn("data-print", page)
        self.assertIn('data-sheet-version="redacted"', page)
        for private in (SERIAL, PAID, "1,234", RECEIPT, "Backup folder", NOTE, "<th>Serial number", "<th>What you paid"):
            self.assertNotIn(private, page)

    def test_anything_but_the_detailed_button_gives_the_redacted_sheet(self):
        self.belongings()
        client = self.client()
        for form in ({}, {"version": "everything"}, {"confirm": "yes"}):
            page = self.post(client, **form)
            self.assertNotIn(SERIAL, page, form)
            self.assertIn('data-sheet-version="redacted"', page)

    def test_the_detailed_sheet_asks_once_more_and_then_shows_the_private_details_but_never_notes(self):
        self.belongings()
        client = self.client()
        asked = self.post(client, version="detailed")
        self.assertIn("data-sheet-confirm", asked)
        self.assertIn("Yes, show the detailed sheet", asked)
        self.assertIn("No, show the redacted sheet", asked)
        for private in (SERIAL, PAID, RECEIPT, "Laptop", "data-print"):
            self.assertNotIn(private, asked)
        shown = self.post(client, version="detailed", confirm="yes")
        self.assertIn('data-sheet-version="detailed"', shown)
        self.assertIn("Anyone holding the paper can read them", shown)
        for private in (SERIAL, "1,234.56", RECEIPT, "Backup folder"):
            self.assertIn(private, shown)
        self.assertNotIn(NOTE, shown, "free-text notes could hold anything, so no sheet prints them")
        self.assertIn("data-print", shown)

    def test_the_choice_needs_the_pages_own_token(self):
        self.assertEqual(self.client().post(SHEET, data={"version": "redacted"}, base_url=BASE).status_code, 400)

    def test_the_choice_is_per_print_and_never_remembered(self):
        self.belongings()
        client = self.client()
        self.post(client, version="detailed", confirm="yes")
        again = self.page(SHEET, client)
        self.assertIn("Show redacted sheet", again)
        self.assertNotIn(SERIAL, again)

    def test_a_private_column_must_be_a_real_private_column_in_the_sheet_file(self):
        module = modules.load_module(ROOT / "modules" / "home_inventory")
        self.assertEqual(module.sheets[0]["sections"][0]["private_columns"],
                         ["serial", "paid", "receipt_kept", "photos_kept"])
        for name in module.sheets[0]["sections"][0]["private_columns"]:
            self.assertTrue(module.tables["belongings"].columns[name].sensitive)
        sheets = self.tmp / "modules" / "home_inventory" / "sheets.toml"
        text = sheets.read_text(encoding="utf-8")
        sheets.write_text(text.replace('"serial", "paid"', '"name", "paid"'), encoding="utf-8")
        with self.assertRaises(Exception):
            modules.load_module(self.tmp / "modules" / "home_inventory")


class GoBagChoiceTests(grab.GrabListCase):
    PATH = "/sheet/grab_list/grab_list"

    def post(self, client, **form):
        return client.post(self.PATH, data={"_csrf": client.csrf, **form}, base_url=grab.BASE).get_data(as_text=True)

    def test_a_private_place_is_printed_only_on_the_detailed_sheet_and_notes_never(self):
        self.row("Family papers", priority="first", private_place=grab.HIDDEN_SPOT, notes=grab.PRIVATE_NOTE)
        client = self.client()
        asked = self.page(self.PATH, client)
        self.assertIn("Show redacted sheet", asked)
        self.assertNotIn("Family papers", asked)
        redacted = self.post(client, version="redacted")
        self.assertIn("Family papers", redacted)
        for private in (grab.HIDDEN_SPOT, grab.PRIVATE_NOTE):
            self.assertNotIn(private, redacted)
        detailed = self.post(client, version="detailed", confirm="yes")
        self.assertIn(grab.HIDDEN_SPOT, detailed)
        self.assertNotIn(grab.PRIVATE_NOTE, detailed)


class ExportChoiceTests(HomeInventoryTestCase):
    def post(self, **form):
        client = self.client()
        reply = client.post("/settings/export", data={"_csrf": client.csrf, **form}, base_url=BASE)
        return reply

    def files(self, reply):
        with zipfile.ZipFile(io.BytesIO(reply.data)) as archive:
            return {n: archive.read(n).decode("utf-8-sig") for n in archive.namelist()}

    def setUp(self):
        super().setUp()
        self.belonging("Laptop", self.place("Study"), serial=SERIAL, paid=PAID, receipt_kept=RECEIPT, notes=NOTE)

    def test_the_page_offers_both_with_their_pros_and_cons_and_redacted_first(self):
        page = self.page("/settings/export")
        self.assertLess(page.index("Download redacted records"), page.index("Download detailed records"))
        self.assertIn("(suggested)", page)
        self.assertIn("safer to email", page)
        self.assertIn("anyone who opens the file can read your private details", page)
        self.assertIn("Serial number (Belongings)", page)
        self.assertNotIn(SERIAL, page)

    def test_a_plain_press_or_the_redacted_button_leaves_private_details_out(self):
        for form in ({}, {"version": "redacted"}, {"confirm": "yes"}):
            reply = self.post(**form)
            self.assertEqual(reply.mimetype, "application/zip", form)
            files = self.files(reply)
            self.assertNotIn(SERIAL, "".join(files.values()), form)
            self.assertFalse(json.loads(files["manifest.json"])["detailed"])

    def test_the_detailed_button_asks_first_and_sends_no_file_until_yes(self):
        reply = self.post(version="detailed", include_deleted="yes")
        self.assertEqual(reply.mimetype, "text/html")
        page = reply.get_data(as_text=True)
        self.assertIn("data-export-confirm", page)
        self.assertIn('name="include_deleted"', page, "ticks carry over")
        self.assertNotIn(SERIAL, page)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__audit WHERE action = 'export'").fetchone()[0], 0)

    def test_after_yes_the_detailed_export_has_private_columns_and_says_so_in_history_and_the_files(self):
        files = self.files(self.post(version="detailed", confirm="yes"))
        text = files[f"{TABLE}.csv"] if (TABLE := inv.TABLE) else ""
        for private in (SERIAL, PAID, RECEIPT):
            self.assertIn(private, text)
        manifest = json.loads(files["manifest.json"])
        self.assertTrue(manifest["detailed"])
        self.assertIn("detailed export", files["README.txt"])
        line = self.conn.execute("SELECT after FROM core__audit WHERE action = 'export'").fetchone()[0]
        self.assertTrue(json.loads(line)["detailed"])
        self.assertNotIn(SERIAL, line)

    def test_a_detailed_export_still_leaves_out_private_history_and_unticked_health_lists(self):
        manifest = json.loads(self.files(self.post(version="detailed", confirm="yes"))["manifest.json"])
        self.assertFalse(manifest["includes_health_lists"])
        self.assertTrue(all(not t["table"].startswith("doses") for t in manifest["tables"]))
