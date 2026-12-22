"""Tests for What is sensitive (decision 0351): every private detail has one tag with a reason, a household can mark more, and a marked detail reaches no helper on any route."""
import io
import json
import re
import shutil
import zipfile
from datetime import date, datetime, timezone

from support import ROOT, TempDirTestCase
from dashboard.core import backups, db, export, helpers, modules, proposals, records, restore, sensitive, settings, startup
from dashboard.core.schema import table_name
from dashboard.web import sensitive_page
from dashboard.web.app import create_app

PORT = 5352
BASE = f"http://127.0.0.1:{PORT}"
ITEMS, PLACES, MOVES = "stock__items", "stock__places", "stock__movements"
# Details a helper given the list has always been sent, though they sound like money or a number (decision 0351 says
# why they are still ordinary). A new one must be tagged, or named here with a reason in a decision record.
STILL_ORDINARY = {
    "wine__bottles.price",       # given to helpers since the Wine list was made
    "pets__vet_visits.cost",     # inside a health list, so given only with the health yes
}
SOUNDS_SENSITIVE = re.compile(r"(^|_)(price|cost|paid|amount_paid|balance|salary|income|serial|registration|vin|"
                              r"account|policy|reference|microchip_number|diagnosis|last4|last_digits)(_|$)")


def shipped():
    found, problems = modules.discover(ROOT / "modules")
    assert not problems, problems
    for module in found:
        for table in module.tables.values():
            yield table_name(module.name, table.name), table


class TagTests(TempDirTestCase):
    def test_every_private_detail_and_every_private_or_health_list_has_one_reason(self):
        tagged = 0
        for name, table in shipped():
            if table.private or table.health:
                self.assertIn(sensitive.list_reason(table), sensitive.REASONS, name)
            else:
                self.assertIsNone(sensitive.list_reason(table), name)
            for column in list(table.columns.values()) + list(table.retired.values()):
                if column.sensitive:
                    self.assertIn(sensitive.reason(table, column), sensitive.REASONS, f"{name}.{column.name}")
                    tagged += 1
                else:
                    self.assertIsNone(sensitive.reason(table, column))
        self.assertGreater(tagged, 60)
        self.assertEqual(tuple(sensitive.REASONS), modules.TAGS)

    def test_the_reasons_are_the_ones_a_household_would_give(self):
        tables = dict(shipped())
        for key, wanted in {"home_inventory__belongings.serial": "number", "vehicles__vehicles.registration": "number",
                            "money__accounts.last_digits": "number", "money__transactions.payee": "money",
                            "stock__movements.price": "money", "stock__movements.currency": "money",
                            "people__important_info.detail": "medical", "medicine_doses__doses.amount": "medical",
                            "collections__items.notes": "personal"}.items():
            name, _, detail = key.partition(".")
            self.assertEqual(sensitive.reason(tables[name], tables[name].columns[detail]), wanted, key)
        self.assertEqual(sensitive.list_reason(tables["money__money_back"]), "money")
        self.assertEqual(sensitive.list_reason(tables["pets__treatments"]), "medical")

    def test_a_new_amount_price_or_serial_detail_without_a_tag_fails_here(self):
        found = {f"{name}.{c.name}" for name, table in shipped() for c in table.columns.values()
                 if not c.sensitive and (c.type == "money" or SOUNDS_SENSITIVE.search(c.name))
                 and c.type not in ("link", "links", "boolean", "choice", "date")}
        self.assertEqual(found, STILL_ORDINARY)

    def test_a_tag_must_be_known_and_sit_on_something_private(self):
        folder = self.tmp / "wine"
        shutil.copytree(ROOT / "modules" / "wine", folder)
        text = (folder / "tables.toml").read_text(encoding="utf-8")
        price = 'columns.price = { type = "money", min = 0 }'
        self.assertIn(price, text)
        for new, said in (('min = 0, sensitive = true, travels = "never", tag = "secret" }', "unknown tag 'secret'"),
                          ('min = 0, tag = "money" }', "goes only on a private detail")):
            (folder / "tables.toml").write_text(text.replace(price, price.replace("min = 0 }", new)),
                                                encoding="utf-8")
            with self.assertRaises(modules.ModuleError) as caught:
                modules.load_module(folder)
            self.assertIn(said, str(caught.exception))


class MarkTests(TempDirTestCase):
    """A stock household with one helper that may read and suggest in the whole of Stock."""

    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "household.country", "Australia")
        settings.put(self.conn, "setup.done", True)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.place = self.store.create(PLACES, {"name": "QZPLACE cupboard"})
        self.item = self.store.create(ITEMS, {"name": "QZITEM beans", "unit": "tin", "minimum": "20",
                                              "place": self.place, "quantity": "7", "notes": "QZNOTE by the door"},
                                      actor="person")
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        self.helper, self.key = helpers.issue(self.conn, self.data, "Pantry helper", "suggest", ["stock"])

    def get(self, path):
        return self.client.get("/api/v1/" + path, base_url=BASE, headers={"Authorization": f"Bearer {self.key}"})

    def send(self, *entries, key="r1"):
        return self.client.post("/api/v1/proposals", base_url=BASE, data=json.dumps(
            {"request_key": key, "why": "Invented", "entries": list(entries)}), headers={
                "Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})

    def form(self, path, **data):
        return self.client.post(path, base_url=BASE, data=dict(data, _csrf=self.app.config["CSRF_TOKEN"]))

    def mark(self, *details):
        return sensitive.mark(self.conn, self.registry, {tuple(d.split(".")) for d in details})

    def everything(self) -> str:
        paths = ["me", "guide", "tables", "attention", "batches", f"tables/{ITEMS}/records",
                 f"tables/{ITEMS}/records/{self.item}", f"tables/{MOVES}/records", f"tables/{PLACES}/records"]
        return "".join(self.get(p).get_data(as_text=True) for p in paths)

    def test_a_marked_detail_is_on_no_helper_route_from_the_next_request(self):
        for words in ("QZNOTE", "QZITEM", "QZPLACE"):
            self.assertIn(words, self.everything())
        self.assertEqual(self.mark(f"{ITEMS}.notes"), 1)
        self.assertNotIn("QZNOTE", self.everything())
        self.assertIn("QZITEM", self.get(f"tables/{ITEMS}/records").get_data(as_text=True))
        self.mark(f"{ITEMS}.name", f"{PLACES}.name")
        got = self.everything()
        for words in ("QZNOTE", "QZITEM", "QZPLACE"):  # nor in what needs attention, which repeats names
            self.assertNotIn(words, got)
        items = next(t for t in self.get("tables").get_json()["tables"] if t["table"] == ITEMS)
        self.assertNotIn("notes", {c["name"] for c in items["columns"]})
        self.assertFalse(items["can_suggest"])  # a new item needs its name, which a helper can no longer send
        self.assertEqual(items["reason"], helpers.NEEDS_PRIVATE)

    def test_a_marked_detail_is_refused_in_a_suggestion_and_a_change(self):
        self.mark(f"{ITEMS}.notes")
        new = self.send({"table": ITEMS, "values": {"name": "Oats", "notes": "x"}})
        change = self.send({"kind": "change", "table": ITEMS, "id": self.item, "revision": 1, "set": {"notes": "x"}})
        for answer in (new, change):
            self.assertEqual((answer.status_code, answer.get_json()["error"]), (403, "private_detail"))
        self.assertEqual(self.send({"table": ITEMS, "values": {"name": "Oats"}}, key="r2").status_code, 201)

    def test_the_words_of_a_refusal_never_repeat_what_was_marked(self):
        out = {"table": MOVES, "values": {"item": self.item, "amount": "50", "reason": "used"}}
        named = {"table": ITEMS, "values": {"name": "Oats", "place": "QZPLACE"}}
        self.assertIn("7", json.dumps(self.send(out).get_json()["problems"]))
        self.assertIn("Places", json.dumps(self.send(named).get_json()["problems"]))
        self.mark(f"{ITEMS}.quantity", f"{PLACES}.name")
        for entry in (out, named):
            answer = self.send(entry).get_json()
            self.assertEqual({p["message"] for p in answer["problems"]}, {proposals.TOLD_LESS})

    def test_a_suggestion_checked_before_the_mark_cannot_land_after_it(self):
        checked = helpers.get(self.conn, self.helper.id)
        self.mark(f"{ITEMS}.notes")
        with db.transaction(self.conn):
            self.assertFalse(helpers.still_current(self.conn, checked))
            self.assertTrue(helpers.still_current(self.conn, helpers.get(self.conn, self.helper.id)))

    def test_a_mark_changes_nothing_else(self):
        moment = datetime(2026, 11, 20, tzinfo=timezone.utc)

        def rest():
            page = self.client.get(f"/t/{ITEMS}/{self.item}", base_url=BASE).get_data(as_text=True)
            sheet = self.client.get("/sheet/stock/supplies", base_url=BASE).get_data(as_text=True)
            files = zipfile.ZipFile(io.BytesIO(export.build(self.conn, self.registry, "0", now=moment)))
            return page, sheet, {name: files.read(name) for name in files.namelist()}
        before = rest()
        self.mark(f"{ITEMS}.notes", f"{ITEMS}.name")
        self.assertEqual(rest(), before)

    def test_a_modules_own_tag_cannot_be_marked_or_taken_off(self):
        with self.assertRaises(sensitive.MarkError):
            self.mark(f"{MOVES}.price")
        with self.assertRaises(sensitive.MarkError):
            self.mark(f"{ITEMS}.nothing")
        self.assertFalse(sensitive.take_off(self.conn, MOVES, "price"))
        self.assertEqual(self.form("/settings/sensitive/take-off", detail=f"{MOVES}.price", sure="yes").status_code, 409)
        self.assertIn("price", helpers.private_columns(self.registry[MOVES], helpers.get(self.conn, self.helper.id)))

    def test_the_page_lists_reasons_marks_more_and_asks_before_taking_a_mark_off(self):
        page = self.client.get("/settings/sensitive", base_url=BASE).get_data(as_text=True)
        self.assertIn("a serial, registration or account number", page)
        self.assertIn("The whole list is sensitive (medical)", page)
        self.assertNotIn("QZ", page)  # names of lists and details, never a record
        self.assertEqual(self.form("/settings/sensitive").status_code, 422)
        self.assertEqual(self.form("/settings/sensitive", detail=f"{ITEMS}.notes").status_code, 302)
        self.assertIn("marked by your household", self.client.get("/settings/sensitive", base_url=BASE).get_data(as_text=True))
        asked = self.form("/settings/sensitive/take-off", detail=f"{ITEMS}.notes")
        self.assertIn("Pantry helper", asked.get_data(as_text=True))
        self.assertIn((ITEMS, "notes"), sensitive.marks(self.conn))  # only asked so far
        self.assertEqual(self.form("/settings/sensitive/take-off", detail=f"{ITEMS}.notes", sure="yes").status_code, 302)
        self.assertEqual(sensitive.marks(self.conn), frozenset())
        self.assertIn("QZNOTE", self.everything())
        lines = self.conn.execute("SELECT action, after FROM core__audit WHERE table_name = ? ORDER BY id",
                                  (sensitive.TABLE,)).fetchall()
        self.assertEqual([r[0] for r in lines], ["sensitive_mark", "sensitive_unmark"])
        self.assertEqual(json.loads(lines[0][1]), {"list": ITEMS, "detail": "notes"})

    def test_a_helper_not_given_the_list_is_not_named_when_a_mark_is_taken_off(self):
        self.mark(f"{ITEMS}.notes")
        helpers.set_lists(self.conn, self.helper.id, self.registry, {ITEMS}, set())
        self.assertEqual(sensitive_page._would_get(self.conn, self.registry, ITEMS, "notes"), [])

    def test_a_restore_and_its_undo_never_take_a_mark_off(self):
        backups.daily(self.data, today=date(2026, 6, 1))  # a copy with no mark
        self.mark(f"{ITEMS}.notes")
        self.conn.close()
        folders = {"data": self.data / "backups"}
        restore.restore(self.data, restore.get(folders, "data", "daily-2026-06-01.db"), self.report.loaded)
        conn = db.connect(self.data / "dashboard.db")
        self.assertEqual(sensitive.marks(conn), {(ITEMS, "notes")})
        sensitive.mark(conn, self.registry, {(ITEMS, "name")})  # marked after the restore
        conn.close()
        restore.undo(self.data, self.report.loaded)
        conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(conn.close)
        self.assertEqual(sensitive.marks(conn), {(ITEMS, "notes"), (ITEMS, "name")})
