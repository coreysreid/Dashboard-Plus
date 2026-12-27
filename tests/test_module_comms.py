"""Tests for the Comms module (decision 0403): minimal saves, reminders, Mark tested, the Comms plan sheet, privacy and deletes.

Call signs here are the invented placeholders EXAMPLE1 and EXAMPLE2, which are not allocations, and frequencies are made up."""
import csv
import html
import io
import re
import shutil
import zipfile
from datetime import date, datetime, timedelta, timezone

from support import ROOT, TempDirTestCase
from dashboard import __version__
from dashboard.core import dates, db, export, fraud_guard, helpers, modules, records, settings, startup, sync, watch
from dashboard.core import sync_sharing as sharing
from dashboard.core.schema import next_migration_sql
from dashboard.web.app import create_app
import load_example

PORT = 5403
BASE = f"http://127.0.0.1:{PORT}"
MODULE = ROOT / "modules" / "comms"
TABLES = ("plan", "devices", "tests", "channels", "call_signs", "log")
LOG_WORDS = "Invented words heard on the air"
PRIVATE = "Invented private log note"
NOTES = "Invented ordinary plan note"


class CommsCase(TempDirTestCase):
    MODULES = ("people", "stock", "comms")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.records = records.Records(self.conn, self.registry)
        self.today = date.today()
        settings.put(self.conn, "setup.done", True)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def day(self, offset):
        return (self.today + timedelta(days=offset)).isoformat()

    def get(self, path):
        return self.client.get(path, base_url=BASE)

    def text(self, path):
        return html.unescape(self.get(path).get_data(as_text=True))

    def post(self, path, data):
        return self.client.post(path, data=dict(data, _csrf=self.app.config["CSRF_TOKEN"]), base_url=BASE)

    def make(self, table, **values):
        return self.records.create(f"comms__{table}", values)

    def row(self, table, record_id):
        return self.records.get(f"comms__{table}", record_id)

    def person(self, name="Person A", **values):
        return self.records.create("people__people", {"name": name, **values})

    def due(self):
        return {i.name: i.detail for i in watch.expiring(self.conn, self.registry, self.today)
                if i.table.startswith("comms__")}


class ScreenTests(CommsCase):
    def test_the_module_loads_and_every_list_form_and_sheet_opens(self):
        module = modules.load_module(MODULE)
        self.assertEqual((module.requires, module.optional_requires, module.outbound_hosts), (["people"], ["stock"], []))
        self.assertIsNone(next_migration_sql(module))
        for table in TABLES:
            for path in (f"/t/comms__{table}", f"/t/comms__{table}/new"):
                self.assertEqual(self.get(path).status_code, 200, path)
        self.assertEqual(self.get("/sheet/comms/plan").status_code, 200)

    def test_each_list_saves_with_only_its_required_fields(self):
        person = self.person()
        now = datetime.now().replace(second=0, microsecond=0)
        sent = {"plan": {"who": "Grandparents", "way": "radio"},
                "devices": {"name": "Blue handheld", "kind": "cb"},
                "channels": {"name": "Family channel"},
                "call_signs": {"person": str(person)},
                "log": {"station": "EXAMPLE1", "contacted_at": now.isoformat(timespec="minutes")}}
        for table, values in sent.items():
            reply = self.post(f"/t/comms__{table}/new", values)
            self.assertEqual(reply.status_code, 302, (table, reply.get_data(as_text=True)[:3000]))
            self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM comms__{table}").fetchone()[0], 1, table)

    def test_it_works_with_stock_not_installed_and_keeps_a_saved_place(self):
        place = self.records.create("stock__places", {"name": "Hall cupboard"})
        device = self.make("devices", name="Blue handheld", kind="cb", place=place)
        self.assertIn("Hall cupboard", self.text("/sheet/comms/plan"))
        shutil.rmtree(self.tmp / "modules" / "stock")
        report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(report.module_problems, {})
        self.app = create_app("t", lambda: None, report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        for table in TABLES:
            self.assertEqual(self.get(f"/t/comms__{table}/new").status_code, 200, table)
        self.assertIn("Switch on Household stock to see or change it.", self.text(f"/t/comms__devices/{device}?mode=edit"))
        self.assertNotIn("Hall cupboard", self.text("/sheet/comms/plan"))
        self.assertEqual(self.post("/t/comms__devices/new", {"name": "Second", "kind": "ham"}).status_code, 302)
        self.assertEqual(self.conn.execute("SELECT place FROM comms__devices WHERE id = ?", (device,)).fetchone()[0], place)


class SafeFieldTests(CommsCase):
    def test_no_field_asks_for_a_licence_number_key_login_or_pin(self):
        module = modules.load_module(MODULE)
        for table in module.tables.values():
            for name in table.columns:
                self.assertIsNone(fraud_guard.forbidden_field(name), name)
                self.assertNotRegex(name, r"licen|number|\bkey\b|login|\bpin\b|password")
        labels = (MODULE / "labels.toml").read_text(encoding="utf-8")
        for label in re.findall(r'label = "([^"]+)"', labels):
            self.assertIsNone(fraud_guard.forbidden_field(label), label)

    def test_a_card_number_or_a_pin_typed_into_notes_is_refused(self):
        device = self.make("devices", name="Messenger", kind="satellite")
        for table, base in (("plan", {"who": "Grandparents", "way": "radio"}),
                            ("devices", {"name": "Other", "kind": "other"}),
                            ("channels", {"name": "Family channel"}),
                            ("tests", {"device": device, "result": "worked"}),
                            ("log", {"station": "EXAMPLE1"})):
            for bad in ("PIN 4821", "4111 1111 1111 1111"):
                with self.assertRaises(records.ValidationError, msg=(table, bad)):
                    self.make(table, notes=bad, **base)


class ReminderTests(CommsCase):
    def test_a_test_is_reminded_two_weeks_before_and_not_for_a_device_put_away(self):
        soon = self.make("devices", name="Soon", kind="cb", test_again=self.day(14))
        self.make("devices", name="Later", kind="cb", test_again=self.day(15))
        self.make("devices", name="Late", kind="ham", test_again=self.day(-1))
        self.make("devices", name="Away", kind="ham", test_again=self.day(1), not_in_use=True)
        self.assertEqual(sorted(self.due()), ["Late", "Soon"])
        self.assertIn("radio or device test due", self.due()["Soon"])
        self.records.update("comms__devices", soon, {"not_in_use": True})
        self.assertEqual(sorted(self.due()), ["Late"])

    def test_a_licence_is_reminded_ninety_days_before_until_the_date_moves_on(self):
        person = self.person()
        held = self.make("call_signs", person=person, call_sign="EXAMPLE1", renew_by=self.day(90))
        self.make("call_signs", person=person, call_sign="EXAMPLE2", renew_by=self.day(91))
        self.assertEqual(list(self.due()), ["Person A, EXAMPLE1"])
        self.records.update("comms__call_signs", held, {"renew_by": self.day(400)})
        self.assertEqual(self.due(), {})

    def test_gaps_ask_only_about_rows_written_down(self):
        self.assertEqual([g for g in watch.gaps(self.conn, self.registry) if g.message.startswith(("Which channel", "What number"))], [])
        person = self.person()
        self.make("plan", who="Grandparents", way="radio")
        self.make("plan", who="Neighbour", way="phone_call", person=person)
        asked = [g.message for g in watch.gaps(self.conn, self.registry)]
        self.assertIn("Which channel would you use to reach Grandparents by radio?", asked)
        self.assertTrue(any(m.startswith("What number would you ring for Person A?") for m in asked), asked)
        self.records.update("people__people", person, {"phone": "0491 570 156"})
        asked = [g.message for g in watch.gaps(self.conn, self.registry)]
        self.assertFalse(any(m.startswith("What number") for m in asked), asked)


class MarkTestedTests(CommsCase):
    def mark(self, device, **fields):
        page = self.get(f"/t/comms__devices/{device}/do/tested").get_data(as_text=True)
        form = {"operation": re.search(r'name="operation" value="([^"]+)"', page).group(1),
                "revision": re.search(r'name="revision" value="(\d+)"', page).group(1),
                "tested_on": dates.show(self.day(0), dates.household_style(self.conn)), "tested_by": "",
                "result": "problem", "notes": "No answer", "next_choice": "repeat"}
        form.update(fields)
        return page, self.post(f"/t/comms__devices/{device}/do/tested", form)

    def test_mark_tested_adds_a_test_sets_the_dates_leaves_how_it_is_alone_and_undoes(self):
        device = self.make("devices", name="Blue handheld", kind="cb", state="working", test_again=self.day(3),
                           repeat_count=6, repeat_unit="months")
        page = self.get(f"/t/comms__devices/{device}/do/tested").get_data(as_text=True)
        choice = re.search(r'type="radio" name="([^"]+)" value="(repeat[^"]*)"', page)
        self.assertIsNotNone(choice, page[-3000:])
        _, reply = self.mark(device, **{choice.group(1): choice.group(2)})
        self.assertEqual(reply.status_code, 302, html.unescape(reply.get_data(as_text=True))[-3000:])
        after = self.row("devices", device)
        self.assertEqual(after["last_tested"], self.day(0))
        self.assertGreater(after["test_again"], self.day(150))
        self.assertEqual(after["state"], "working")  # an action can't set it from the result
        test = self.conn.execute("SELECT * FROM comms__tests WHERE deleted_at IS NULL").fetchone()
        self.assertEqual((test["device"], test["result"], test["notes"]), (device, "problem", "No answer"))
        self.assertIn("Had a problem", self.text(f"/t/comms__devices/{device}"))  # the timeline on the device's page
        note = self.text(reply.headers["Location"])
        undo = re.search(r'<form[^>]+action="([^"]*undo[^"]*)"', note)
        self.assertIsNotNone(undo, note[:4000])
        fields = dict(re.findall(r'name="(operation|revision)" value="([^"]+)"', note))
        self.assertIn(self.post(undo.group(1), fields).status_code, (200, 302))
        back = self.row("devices", device)
        self.assertEqual((back["last_tested"], back["test_again"]), (None, self.day(3)))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM comms__tests WHERE deleted_at IS NULL").fetchone()[0], 0)


class SheetTests(CommsCase):
    def fill(self):
        person = self.person("Person B", phone="0491 570 156")
        channel = self.make("channels", name="Family channel", frequency="Channel 99 (made up)", tone="Tone made up")
        self.make("plan", who="Third to try", way="satellite", try_order=3)
        self.make("plan", who="First to try", way="phone_call", try_order=1, person=person, notes=NOTES)
        self.make("plan", who="Second to try", way="radio", try_order=2, channel=channel, listen_times="On the hour")
        self.make("devices", name="Blue handheld", kind="cb", power="Spare cells", notes=NOTES)
        self.make("devices", name="Retired handheld", kind="cb", not_in_use=True)
        self.make("call_signs", person=person, call_sign="EXAMPLE1", notes=NOTES)
        self.make("log", station="EXAMPLE2", channel=channel, place_text=LOG_WORDS, notes=PRIVATE)

    def test_rows_print_in_try_order_with_the_phone_and_channel_details(self):
        self.fill()
        sheet = self.text("/sheet/comms/plan")
        order = [sheet.index(w) for w in ("First to try", "Second to try", "Third to try")]
        self.assertEqual(order, sorted(order))
        first = sheet[order[0]:order[1]]
        self.assertIn("0491 570 156", first)
        second = sheet[order[1]:order[2]]
        for word in ("Channel 99 (made up)", "Tone made up", "On the hour"):
            self.assertIn(word, second)
        self.assertIn("not permission to transmit", sheet)
        self.assertIn("Spare cells", sheet)

    def test_a_person_with_only_another_phone_still_prints_a_number(self):
        person = self.person("Person C", other_phone="0491 570 157")
        self.make("plan", who="Grandparents", way="phone_call", person=person)
        self.assertIn("0491 570 157", self.text("/sheet/comms/plan"))

    def test_the_sheet_never_prints_the_log_notes_call_signs_or_a_device_put_away(self):
        self.fill()
        sheet = self.text("/sheet/comms/plan")
        for word in (PRIVATE, LOG_WORDS, "EXAMPLE1", "EXAMPLE2", NOTES, "Retired handheld"):
            self.assertNotIn(word, sheet)


class PrivacyTests(CommsCase):
    def fill_log(self):
        self.make("log", station="EXAMPLE1", place_text=LOG_WORDS, notes=PRIVATE)

    def test_the_log_stays_on_this_computer_even_before_any_sharing_answer(self):
        self.fill_log()
        self.assertEqual(sharing.current(self.conn, self.registry)["comms__log"], "local")
        self.assertNotIn("comms__log", sharing.unanswered(self.conn, self.registry))
        self.assertEqual([e for e in sync.changes(self.conn, limit=10_000) if e["table_name"] == "comms__log"], [])
        module = modules.load_module(MODULE)
        log = module.tables["log"]
        self.assertEqual((log.travels, log.suggestions), ("never", False))
        notes = log.columns["notes"]
        self.assertTrue(notes.sensitive)

    def test_the_export_has_the_log_but_not_its_private_notes(self):
        self.fill_log()
        raw = export.build(self.conn, self.registry, __version__, now=datetime(2026, 12, 9, tzinfo=timezone.utc))
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            files = {n: archive.read(n).decode("utf-8-sig") for n in archive.namelist()}
        rows = list(csv.reader(io.StringIO(files["comms__log.csv"])))
        self.assertEqual(rows[1][rows[0].index("Who (call sign or name)")], "EXAMPLE1")
        self.assertNotIn("Private notes", rows[0])
        self.assertFalse(any(PRIVATE in text for text in files.values()))

    def test_a_connection_may_read_but_not_add_log_entries_and_never_sees_private_notes(self):
        self.fill_log()
        _, key = helpers.issue(self.conn, self.data, "Reader", "read", ["comms"])
        auth = {"Authorization": f"Bearer {key}"}
        reply = self.client.get("/api/v1/tables/comms__log/records", base_url=BASE, headers=auth)
        self.assertEqual(reply.status_code, 200)
        self.assertNotIn(PRIVATE, reply.get_data(as_text=True))
        sent = self.client.post("/api/v1/suggestions", base_url=BASE, headers=auth, json={"suggestions": [
            {"table": "comms__log", "values": {"station": "EXAMPLE2"}}]})
        self.assertGreaterEqual(sent.status_code, 400)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM comms__log").fetchone()[0], 1)


class RemovalTests(CommsCase):
    def test_removing_a_channel_or_device_clears_the_links_and_takes_the_tests_with_the_device(self):
        channel = self.make("channels", name="Family channel")
        device = self.make("devices", name="Blue handheld", kind="cb")
        plan = self.make("plan", who="Grandparents", way="radio", channel=channel, device=device)
        entry = self.make("log", station="EXAMPLE1", channel=channel)
        test = self.make("tests", device=device, result="worked")
        self.records.delete("comms__channels", channel)
        self.records.delete("comms__devices", device)
        self.assertEqual((self.row("plan", plan)["channel"], self.row("plan", plan)["device"]), (None, None))
        self.assertIsNone(self.row("log", entry)["channel"])
        self.assertEqual(self.conn.execute("SELECT deleted_at IS NOT NULL FROM comms__tests WHERE id = ?",
                                           (test,)).fetchone()[0], 1)

    def test_a_person_with_a_call_sign_is_kept_and_other_links_to_a_person_are_cleared(self):
        holder, other = self.person("Holder"), self.person("Other")
        self.make("call_signs", person=holder)
        plan = self.make("plan", who="Friend", way="radio", person=other)
        device = self.make("devices", name="Blue handheld", kind="cb", kept_by=other)
        with self.assertRaises(records.ValidationError):
            self.records.delete("people__people", holder)
        self.records.delete("people__people", other)
        self.assertIsNone(self.row("plan", plan)["person"])
        self.assertIsNone(self.row("devices", device)["kept_by"])


class ExampleTests(TempDirTestCase):
    def test_the_garcia_example_loads_a_small_comms_set_with_nothing_due_or_missing(self):
        load_example.load("garcia", self.tmp / "garcia", today=date(2026, 6, 1))
        conn = db.connect(self.tmp / "garcia" / "dashboard.db")
        self.addCleanup(conn.close)
        found, failures = modules.discover(ROOT / "modules")
        self.assertEqual(failures, {})
        counts = {t: conn.execute(f"SELECT COUNT(*) FROM comms__{t}").fetchone()[0]
                  for t in ("devices", "channels", "plan", "log")}
        self.assertEqual(counts, {"devices": 2, "channels": 2, "plan": 3, "log": 1})
        registry = records.build_registry(found)
        self.assertEqual([i for i in watch.expiring(conn, registry, date(2026, 6, 1)) if i.table.startswith("comms__")], [])
        for row in conn.execute("SELECT frequency FROM comms__channels"):
            self.assertIn("made up", row[0])
