"""Tests for the Utilities module: services linked to People and to an exact Home layout meter, a printed fault phone, a private account reference, and meter readings (0244).

These follow the 12 checks in Lane B's draft (its ACCEPTANCE.md, now in git history) that a computer can run (decision 0099).
Checks about reading a screen at 320 pixels wide and printing on A4 and Letter are done in the browser check and screenshots."""
import io
import re
import shutil
import zipfile
from datetime import date, datetime, timezone

from support import ROOT, TempDirTestCase
from dashboard import __version__
from dashboard.core import backups, db, export, helpers, modules, records, restore, settings, startup, watch
from dashboard.core.schema import next_migration_sql
from dashboard.web.app import create_app
import load_example

PORT = 5137
BASE = f"http://127.0.0.1:{PORT}"
ACCOUNT = "••••7731"
PRIVATE_NOTE = "Invented private note 4412"
NO_CONTACT = "Who would you contact about a fault with Home electricity? Add a People contact if you have one."
NO_PHONE = "What is the fault-line number for Home electricity? Add it to the People contact."
READINGS = "utilities__readings"
LOWER = ("This is lower than the last reading. Check the service and unit before saving; a new or reset meter can "
         "start lower.")
MIXED = ("The reading before this one for this service is in kWh. Dashboard does not convert units. Check the unit on "
         "the meter before saving.")


class UtilitiesTestCase(TempDirTestCase):
    MODULES = ("people", "stock", "home_layout", "utilities")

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
        self.garage = self.records.create("stock__places", {"name": "Garage"})
        self.meter = self.records.create("home_layout__meters", {"name": "Electricity meter", "kind": "electricity",
                                                                 "place": self.garage})
        self.provider = self.records.create("people__people", {"name": "Example Energy"})
        self.faults = self.records.create("people__people", {"name": "Example Energy Faults", "phone": "0491 570 162"})

    def service(self, name="Home electricity", **values):
        values = {"kind": "electricity", "provider": self.provider, "fault_contact": self.faults,
                  "meter": self.meter, **values}
        return self.records.create("utilities__services", {"name": name, **values})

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

    def gaps(self):
        return [g.message for g in watch.gaps(self.conn, self.registry) if g.table.startswith("utilities__")]

    def export(self):
        raw = export.build(self.conn, self.registry, __version__, now=datetime(2026, 11, 21, tzinfo=timezone.utc))
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            return {n: archive.read(n).decode("utf-8-sig") for n in archive.namelist()}


class UtilitiesModuleTests(UtilitiesTestCase):
    def test_1_it_starts_with_its_dependencies_and_the_empty_list_says_what_to_add(self):
        self.assertEqual(self.report.module_problems, {})
        module = modules.load_module(ROOT / "modules" / "utilities")
        self.assertEqual((module.requires, module.optional_requires, module.outbound_hosts),
                         (["people"], ["home_layout"], []))  # Home layout only for the meter (decision 0115)
        client = self.client()
        from dashboard.web import display
        self.assertEqual(display.empty_hint(self.registry["utilities__services"]),
                         "Add one household service and who to contact about a fault.")  # the Home page shows the first such prompt
        self.assertIn("Nothing in Utilities and household accounts yet.", self.page("/t/utilities__services", client))
        for path in ("/t/utilities__services/new", "/sheet/utilities/utility_contacts"):
            self.assertEqual(client.get(path, base_url=BASE).status_code, 200, path)

    def test_2_the_phone_lives_in_people_and_follows_a_change_onto_the_sheet(self):
        self.service()
        sheet = self.page("/sheet/utilities/utility_contacts")
        for shown in ("Utility contacts", "Home electricity", "Example Energy", "Example Energy Faults", "0491 570 162",
                      "Electricity meter"):
            self.assertIn(shown, sheet)
        self.records.update("people__people", self.faults, {"phone": "0491 570 199"})
        later = self.page("/sheet/utilities/utility_contacts")
        self.assertIn("0491 570 199", later)
        self.assertNotIn("0491 570 162", later)
        self.assertNotIn("phone", set(modules.load_module(ROOT / "modules" / "utilities").tables["services"].columns))

    def test_3_the_meter_is_an_exact_row_or_blank_and_never_typed_text(self):
        internet = self.service("Home internet", kind="internet", meter=None)
        self.assertIsNone(self.records.get("utilities__services", internet)["meter"])
        power = self.service()
        self.assertEqual(self.records.get("utilities__services", power)["meter"], self.meter)
        for bad in ("Electricity meter", 99999):
            with self.assertRaises(records.ValidationError, msg=bad):
                self.service("Bad link", meter=bad)
        client = self.client()
        reply = client.post("/t/utilities__services/new", data={"_csrf": client.csrf, "name": "Typed", "kind": "gas",
                                                                 "meter": "Electricity meter"}, base_url=BASE)
        self.assertEqual(reply.status_code, 422)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM utilities__services WHERE name = 'Typed'").fetchone()[0], 0)
        self.assertIn("Electricity meter", self.page("/t/utilities__services/new", client))  # offered as a choice

    def test_5_moving_the_place_updates_our_home_and_keeps_the_meter_link_and_a_place_with_a_meter_stays(self):
        service = self.service()
        kitchen = self.records.create("stock__places", {"name": "Kitchen"})
        shed = self.records.create("stock__places", {"name": "Shed", "inside": kitchen})
        self.records.update("home_layout__meters", self.meter, {"place": shed})
        self.assertIn("Kitchen › Shed", self.page("/sheet/home_layout/our_home"))
        self.records.update("stock__places", shed, {"inside": self.garage})
        home = self.page("/sheet/home_layout/our_home")
        self.assertIn("Garage › Shed", home)
        self.assertNotIn("Kitchen › Shed", home)
        self.assertEqual(self.records.get("utilities__services", service)["meter"], self.meter)
        with self.assertRaises(records.ValidationError):
            self.records.delete("stock__places", shed)
        self.assertIsNone(self.records.get("stock__places", shed)["deleted_at"])

    def test_6_the_account_reference_and_note_stay_off_lists_sheets_pages_attention_exports_and_helpers_until_shown(self):
        service = self.service(account_last4=ACCOUNT, notes=PRIVATE_NOTE)
        client = self.client()
        paths = ["/", "/attention", "/t/utilities__services", f"/t/utilities__services/{service}",
                 "/sheet/utilities/utility_contacts", "/sheet/home_layout/our_home", "/t/people__people"]
        for path in paths:
            with self.subTest(path=path):
                text = self.page(path, client)
                for private in (ACCOUNT, PRIVATE_NOTE):
                    self.assertNotIn(private, text)
        shown = client.post(f"/t/utilities__services/{service}/reveal", data={"column": "account_last4", "_csrf": client.application.config["CSRF_TOKEN"]}, base_url=BASE, headers={"Accept": "application/json"}).get_json()
        self.assertEqual(shown["value"], ACCOUNT)  # only the Show button's request returns it
        self.assertEqual(client.post(f"/t/utilities__services/{service}/reveal", data={"column": "name", "_csrf": client.application.config["CSRF_TOKEN"]}, base_url=BASE, headers={"Accept": "application/json"}).status_code, 404)
        for name, text in self.export().items():
            with self.subTest(export=name):
                self.assertNotIn(ACCOUNT, text)
                self.assertNotIn(PRIVATE_NOTE, text)
        _, granted = helpers.issue(self.conn, self.data, "Utilities reader", "read", ["utilities"])
        reply = client.get("/api/v1/tables/utilities__services/records", base_url=BASE,
                           headers={"Authorization": f"Bearer {granted}"})
        self.assertEqual(reply.status_code, 200)
        self.assertIn("Home electricity", reply.get_data(as_text=True))
        for private in (ACCOUNT, PRIVATE_NOTE):
            self.assertNotIn(private, reply.get_data(as_text=True))
        module = modules.load_module(ROOT / "modules" / "utilities")
        columns = module.tables["services"].columns
        self.assertEqual({n for n, c in columns.items() if c.sensitive}, {"account_last4", "notes"})
        self.assertEqual({n for n in columns if re.search(r"password|login|code|card|pin", n)}, set())
        form = self.page("/t/utilities__services/new", client)
        self.assertIn("Only the last 4 digits", form)
        self.assertIn("Avoid passwords, login codes and payment card details", form)

    def test_7_missing_contact_and_missing_phone_are_each_asked_and_adding_clears_them(self):
        service = self.service(fault_contact=None)
        self.assertEqual(self.gaps(), [NO_CONTACT])
        nameless = self.records.create("people__people", {"name": "Example Faults Desk"})
        self.records.update("utilities__services", service, {"fault_contact": nameless})
        self.assertEqual(self.gaps(), [NO_PHONE])
        self.assertIn(NO_PHONE, self.page("/attention"))
        self.records.update("people__people", nameless, {"phone": "0491 570 163"})
        self.assertEqual(self.gaps(), [])

    def test_8_the_sheet_prints_service_kind_provider_contact_phone_and_meter_and_never_private_values(self):
        long_name = "Example long-named provider of electricity for a very big household " * 3
        self.records.update("people__people", self.provider, {"name": long_name.strip()})
        self.service(account_last4=ACCOUNT, notes=PRIVATE_NOTE)
        self.service("Home internet", kind="internet", meter=None)
        sheet = self.page("/sheet/utilities/utility_contacts")
        for shown in ("Check it with your provider before relying on this page", "Home electricity", "Electricity",
                      long_name.strip(), "Example Energy Faults", "0491 570 162", "Electricity meter", "Home internet"):
            self.assertIn(shown, sheet)
        for left_out in (ACCOUNT, PRIVATE_NOTE, "<th>Last 4 digits", "<th>Notes"):
            self.assertNotIn(left_out, sheet)

    def test_9_deleting_a_contact_or_meter_clears_the_link_keeps_the_service_and_undo_adds_no_duplicate(self):
        service = self.service()
        self.records.delete("people__people", self.faults)
        self.assertIsNone(self.records.get("utilities__services", service)["fault_contact"])
        self.assertEqual(self.gaps(), [NO_CONTACT])
        self.records.delete("people__people", self.provider)
        self.assertIsNone(self.records.get("utilities__services", service)["provider"])
        self.records.delete("home_layout__meters", self.meter)
        kept = self.records.get("utilities__services", service)
        self.assertIsNone(kept["meter"])
        sheet = self.page("/sheet/utilities/utility_contacts")
        self.assertIn("Home electricity", sheet)
        self.assertNotIn("Garage", sheet)
        self.assertNotIn("Electricity meter", sheet)
        self.records.restore("home_layout__meters", self.meter)
        count = self.conn.execute("SELECT COUNT(*) FROM utilities__services WHERE deleted_at IS NULL").fetchone()[0]
        self.assertEqual(count, 1)

    def test_10_switching_it_off_hides_it_and_switching_on_returns_every_link_and_changes_no_other_module(self):
        self.service(account_last4=ACCOUNT)
        client = self.client()
        self.assertIn("/t/utilities__services", self.page("/", client))
        before = self.snapshot()
        settings.set_module_enabled(self.conn, "utilities", False)
        self.assertEqual(client.get("/t/utilities__services", base_url=BASE).status_code, 404)
        self.assertEqual(client.get("/sheet/utilities/utility_contacts", base_url=BASE).status_code, 404)
        self.assertNotIn("/t/utilities__services", self.page("/", client))
        self.assertEqual(self.snapshot(), before)
        settings.set_module_enabled(self.conn, "utilities", True)
        self.assertEqual(self.snapshot(), before)
        sheet = self.page("/sheet/utilities/utility_contacts", client)
        for shown in ("Home electricity", "Example Energy Faults", "Electricity meter"):
            self.assertIn(shown, sheet)

    def snapshot(self):
        return {t: [tuple(r) for r in self.conn.execute(f"SELECT * FROM {t} ORDER BY id")]
                for t in ("utilities__services", "people__people", "home_layout__meters", "stock__places")}

    def test_11_no_provider_number_outage_instruction_payment_step_or_reading_is_preloaded_or_given_as_advice(self):
        for table in ("utilities__services", "utilities__readings"):  # no reading is preloaded either (0244)
            self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 0)
        text = " ".join(p.read_text(encoding="utf-8").lower() for p in (ROOT / "modules" / "utilities").glob("*.toml"))
        self.assertNotRegex(text, r"\d{4} ?\d{3} ?\d{3}")
        for advice in ("pay your bill", "report an outage", "call us", "should call", "emergency number", "you should"):
            self.assertNotIn(advice, text)
        self.assertIn("check it with your provider", text)

    def test_12_the_migration_matches_its_description_links_two_modules_and_changes_no_shipped_table(self):
        module = modules.load_module(ROOT / "modules" / "utilities")
        self.assertIsNone(next_migration_sql(module))
        sql = (ROOT / "modules" / "utilities" / "migrations" / "0001_initial.sql").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"CREATE TABLE (\S+)", sql), ["utilities__services"])
        for reference in ("people__people(id) ON DELETE SET NULL", "home_layout__meters(id) ON DELETE SET NULL"):
            self.assertIn(reference, sql)
        created = re.findall(r"CREATE (?:TABLE|INDEX) (\S+)", sql)
        self.assertTrue(all(name.startswith("utilities__") for name in created), created)
        self.assertNotRegex(sql, r"(?m)^\s*(ALTER|DROP|UPDATE|INSERT|DELETE)\b")

    def test_13_the_list_record_page_and_picker_show_the_meters_full_place_path(self):
        yard = self.records.create("stock__places", {"name": "Front yard"})
        box = self.records.create("stock__places", {"name": "Meter box", "inside": yard})
        self.records.update("home_layout__meters", self.meter, {"name": "Water meter", "place": box})
        service = self.service("Home water", kind="water")
        client = self.client()
        shown = "Water meter — Front yard › Meter box"
        for path in ("/t/utilities__services", f"/t/utilities__services/{service}",
                     "/sheet/utilities/utility_contacts"):
            self.assertIn(shown, self.page(path, client), path)
        self.records.update("stock__places", box, {"name": "Meter cupboard"})
        self.assertIn("Water meter — Front yard › Meter cupboard", self.page("/t/utilities__services", client))
        self.records.update("home_layout__meters", self.meter, {"place": None})  # no place: just the name
        listed = self.page("/t/utilities__services", client)
        self.assertIn("Water meter", listed)
        self.assertNotIn("Water meter —", listed)

    def test_14_with_place_is_checked_in_the_module_file_and_home_layout_is_optional(self):
        module = modules.load_module(ROOT / "modules" / "utilities")
        self.assertEqual(module.tables["services"].columns["meter"].with_place, "place")
        self.assertEqual(module.requires, ["people"])  # decision 0115 replaces 0106's hard requirement
        self.assertTrue(module.tables["services"].columns["meter"].optional)
        problems = []
        modules._check_tables("t", {"tables": {"x": {"title": "X", "description": "d",
                                                    "columns": {"name": {"type": "text", "with_place": "place"}}}}},
                              [], problems)
        self.assertTrue(any("with_place" in p for p in problems), problems)

    def reading(self, service, day, value, unit="kwh"):
        return self.records.create(READINGS, {"service": service, "read_on": day, "reading": value, "unit": unit})

    def test_15_meter_readings_are_drawn_on_the_service_page_with_the_change_in_words_and_never_a_cost(self):
        """Decision 0244: dots joined by a line on a fitted scale, the change since the reading before in words,
        a table of the same values, and a caveat that these are not the provider's figures or a bill."""
        power = self.service()
        for day, value in (("2026-11-01", 12000.5), ("2026-11-15", 12150), ("2026-12-01", 12330.25)):
            self.reading(power, day, value)
        page = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", self.page(f"/t/utilities__services/{power}")))
        self.assertIn("Last recorded: 12330.25 kWh on 01/12/26 · 3 meter readings recorded", page)
        self.assertIn("Since the reading before, on 15/11/26: up 180.25 kWh, from 12150 kWh to 12330.25 kWh.", page)
        self.assertIn("That is about 11.27 kWh a day on average over those 16 days, not the amount on any one day.", page)
        self.assertIn("on a scale starting at 12000 kWh, not 0", page)
        self.assertIn("15/11/26: 12150 kWh", page)
        self.assertIn("not the provider&#39;s figures or a bill. Nothing here works out a cost.", page)
        for word in ("$", "cost of", "you used", "too much", "you saved", "money saved"):  # not the list sort box's "saved view" (0380)
            self.assertNotIn(word, page.replace("works out a cost", ""))
        water = self.service("Home water", kind="water", meter=None)
        self.reading(water, "2026-11-20", 310.4, "kl")
        self.assertNotIn("310.4", self.page(f"/t/utilities__services/{power}"), "each service shows its own readings")

    def test_16_a_lower_reading_or_another_unit_asks_first_and_save_as_entered_keeps_both(self):
        power, client = self.service(), self.client()
        self.reading(power, "2026-11-15", 12150)
        form = {"service": power, "read_on": "2026-11-20", "reading": "11000", "unit": "kwh", "then": "done"}
        held = client.post(f"/t/{READINGS}/new", data={"_csrf": client.csrf, **form}, base_url="http://127.0.0.1:5137")
        text = held.get_data(as_text=True)
        self.assertIn(LOWER, text)
        self.assertIn("Save as entered", text)
        token = re.search(r'name="_confirm" value="([^"]+)"', text).group(1)
        saved = client.post(f"/t/{READINGS}/new", base_url="http://127.0.0.1:5137",
                            data={"_csrf": client.csrf, **form, "_confirm": token, "then": "", "_then": "done"})
        self.assertEqual(saved.status_code, 302)
        mixed = client.post(f"/t/{READINGS}/new", base_url="http://127.0.0.1:5137",
                            data={"_csrf": client.csrf, **dict(form, read_on="2026-11-25", reading="13000", unit="mj")})
        self.assertIn(MIXED, mixed.get_data(as_text=True))
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {READINGS}").fetchone()[0], 2)

    def test_17_a_service_with_readings_cannot_be_deleted_and_the_readings_export_without_private_values(self):
        power = self.service(notes=PRIVATE_NOTE)
        self.reading(power, "2026-11-15", 12150)
        with self.assertRaises(records.ValidationError):
            self.records.delete("utilities__services", power)
        files = self.export()
        readings = next(text for name, text in files.items() if "readings" in name and name.startswith("utilities"))
        self.assertIn("12150", readings)
        self.assertNotIn(PRIVATE_NOTE, "".join(files.values()))

    def test_18_meter_readings_only_add_up_so_analysis_never_offers_them(self):
        from dashboard.core import analysis
        keys = {m.key for m in analysis.measures(self.registry)}
        self.assertNotIn(f"dots.{READINGS}", keys)
        self.assertTrue(self.registry[READINGS].table.chart["running"])
        problems = []
        modules._check_chart("tables.toml", self.registry[READINGS].table,
                             dict(self.registry[READINGS].table.chart, running="yes"), problems)
        self.assertTrue(any("'running' must be true or false" in p for p in problems), problems)

    def test_19_the_average_a_day_between_readings_is_drawn_with_an_equal_table_and_no_bar_for_a_lower_one(self):
        """Decision 0248: one bar per pair of readings next to each other, the rise over the days between them; a
        lower reading or no change is said in words with no bar, and a pair on one day has no row."""
        power = self.service()
        for day, value in (("2026-11-01", 12000.5), ("2026-11-15", 12150), ("2026-12-01", 12330.25),
                           ("2026-12-01", 12331), ("2026-12-05", 40), ("2026-12-09", 40)):
            self.reading(power, day, value)
        page = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", self.page(f"/t/utilities__services/{power}")))
        self.assertIn("Average a day between readings", page)
        self.assertIn("an average, not the amount on any one day, and not a bill or a cost.", page)
        self.assertIn("01/11/26 15/11/26 14 10.68 kWh a day", page)
        self.assertIn("15/11/26 01/12/26 16 11.27 kWh a day", page)
        self.assertIn("01/12/26 05/12/26 4 lower than the reading before: not averaged", page)
        self.assertIn("05/12/26 09/12/26 4 no change", page)
        self.assertNotIn("01/12/26 01/12/26", page)
        self.assertIn("1 Nov 26", page)  # the bar's name keeps the year: readings can span years
        for word in ("$", "cost of", "you used", "too much", "new meter"):
            self.assertNotIn(word, page.replace("not a bill or a cost", "").replace("works out a cost", ""))

    def test_19_one_reading_or_only_lower_ones_draw_no_average(self):
        power = self.service()
        self.reading(power, "2026-11-01", 500)
        self.assertNotIn("Average a day between readings", self.page(f"/t/utilities__services/{power}"))
        self.reading(power, "2026-11-20", 400)
        self.assertNotIn("Average a day between readings", self.page(f"/t/utilities__services/{power}"))

    def test_20_each_fault_line_joins_the_emergency_sheets_with_nothing_private(self):
        client = self.client()
        self.assertNotIn("Outages and faults", self.page("/sheet/people/emergency", client))  # no service, no section
        self.service(account_last4=ACCOUNT)
        sheet = self.page("/sheet/people/emergency", client)
        part = sheet[sheet.index("Outages and faults"):]
        for shown in ("Check it with your provider before relying on it.", "Outage or fault line", "Home electricity",
                      "Example Energy Faults", "0491 570 162"):
            self.assertIn(shown, part)
        self.assertLess(sheet.index("Who to call"), sheet.index("Outages and faults"))
        self.assertNotIn(ACCOUNT[-4:], sheet)
        self.assertNotIn("includes private details", sheet)  # the fridge copy stays an ordinary sheet (0252)
        medical = client.post("/sheet/people/emergency_medical", data={"_csrf": client.csrf}, base_url=BASE)
        self.assertIn("0491 570 162", medical.get_data(as_text=True))
        settings.set_module_enabled(self.conn, "utilities", False)
        self.assertNotIn("Outages and faults", self.page("/sheet/people/emergency", client))

    def test_home_page_has_a_utilities_card_and_the_sheet_link(self):
        page = self.page("/")
        self.assertIn("/t/utilities__services", page)
        self.assertIn("/sheet/utilities/utility_contacts", page)


class UtilitiesExampleAndBackupTests(TempDirTestCase):
    def test_4_each_example_has_one_service_linked_to_one_exact_meter_at_its_place(self):
        for household, service, meter, place, phone in (
                ("smith", "Home electricity", "Electricity meter", "Garage", "0491 570 162"),
                ("garcia", "Apartment electricity", "Apartment electricity meter", "Hall closet", "(415) 555-0112"),
                ("taylor", "Flat water", "Flat water meter", "Kitchen cupboard", "07700 900791")):
            with self.subTest(household=household):
                data = self.tmp / household
                load_example.load(household, data, today=date(2026, 6, 1))
                conn = db.connect(data / "dashboard.db")
                self.addCleanup(conn.close)
                rows = conn.execute(
                    "SELECT s.name, m.name AS meter, p.name AS place, f.phone, s.account_last4 "
                    "FROM utilities__services s JOIN home_layout__meters m ON m.id = s.meter "
                    "JOIN stock__places p ON p.id = m.place JOIN people__people f ON f.id = s.fault_contact").fetchall()
                self.assertEqual([tuple(r)[:4] for r in rows], [(service, meter, place, phone)])
                self.assertTrue(rows[0]["account_last4"].startswith("••••"))
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM home_layout__meters WHERE name = ?", (meter,)).fetchone()[0], 1)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM home_layout__meters").fetchone()[0], 1)

    def test_4b_each_example_has_meter_readings_that_only_go_up_in_one_unit(self):
        for household, service, unit, count in (("smith", "Home electricity", "kwh", 6),
                                                ("garcia", "Apartment electricity", "kwh", 5),
                                                ("taylor", "Flat water", "m3", 4)):
            with self.subTest(household=household):
                data = self.tmp / household
                load_example.load(household, data, today=date(2026, 6, 1))
                conn = db.connect(data / "dashboard.db")
                self.addCleanup(conn.close)
                rows = conn.execute(
                    "SELECT s.name, r.read_on, r.reading, r.unit FROM utilities__readings r "
                    "JOIN utilities__services s ON s.id = r.service ORDER BY r.read_on").fetchall()
                self.assertEqual(len(rows), count)
                self.assertEqual({(r["name"], r["unit"]) for r in rows}, {(service, unit)})
                values = [float(r["reading"]) for r in rows]
                self.assertEqual(values, sorted(values))
                self.assertLess(rows[-1]["read_on"], "2026-06-01")

    def test_12b_restore_then_undo_keeps_the_exact_meter_link_and_the_private_value(self):
        data = self.tmp / "smith"
        load_example.load("smith", data, today=date(2026, 6, 1))
        report = startup.prepare(data)
        backups.daily(data, today=date(2026, 6, 1))
        conn = db.connect(data / "dashboard.db")
        store = records.Records(conn, records.build_registry(report.loaded))
        row = conn.execute("SELECT id, meter, account_last4 FROM utilities__services").fetchone()
        self.assertEqual(row["account_last4"], "••••0101")
        store.update("utilities__services", row["id"], {"meter": None, "account_last4": "••••0102"})
        conn.close()

        def saved():
            c = db.connect(data / "dashboard.db")
            try:
                return tuple(c.execute("SELECT meter, account_last4 FROM utilities__services").fetchone())
            finally:
                c.close()

        chosen = restore.get({"data": data / "backups"}, "data", "daily-2026-06-01.db")
        restore.restore(data, chosen, report.loaded)
        self.assertEqual(saved(), (row["meter"], "••••0101"))
        restore.undo(data, report.loaded)
        self.assertEqual(saved(), (None, "••••0102"))
