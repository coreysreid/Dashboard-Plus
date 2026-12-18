"""Tests for links to records kept on this computer (decision 0304): the kept-here marker, reminder moves by sharing, and no derived writes out of health or private lists."""
import json
import shutil
import uuid

from support import ROOT, TempDirTestCase, share_as_before_0306
from dashboard.core import db, modules, records, startup, sync
from dashboard.core import sync_sharing as sharing

PEOPLE, INFO, DOSES = "people__people", "people__important_info", "medicine_doses__doses"
PLACES = "stock__places"
DOCS, COPIES, COPY_JOIN = "documents__documents", "documents__copy_places", "documents__documents__copies"
BILLS, INSURANCE, VEHICLES = "bills_insurance__commitments", "vehicles__insurance", "vehicles__vehicles"
MARKER = {"kept_here": True}


class KeptLinkCase(TempDirTestCase):
    MODULES = ("people", "stock", "medical", "medicine_doses", "documents", "home_layout", "vehicles", "utilities",
               "bills_insurance")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.report = startup.prepare(self.tmp / "data", self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.tmp / "data" / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        share_as_before_0306(self.conn, self.report.loaded)  # decision 0306: about lists already shared

    def gid(self, table, local_id):
        return self.conn.execute(f"SELECT global_id FROM {table} WHERE id = ?", (local_id,)).fetchone()[0]

    def reset_choices(self):
        """Back to every list shared as before decision 0306, health lists not answered."""
        self.conn.execute(f"DELETE FROM {sharing.TABLE}")
        share_as_before_0306(self.conn, self.report.loaded)

    def choose(self, **choices):
        sharing.apply(self.conn, self.registry, {k.replace("_dot_", "."): v for k, v in choices.items()})

    def lines(self, table):
        return [e for e in sync.changes(self.conn, limit=100_000) if e["table_name"] == table]

    def everything(self, registry=None):
        """Every waiting line and the whole first copy, as text: what a later stage could send."""
        return json.dumps(sync.changes(self.conn, limit=100_000)) + json.dumps(sync.snapshot(self.conn, registry or
                                                                                              self.registry))

    def copied(self, table, local_id, registry=None):
        found = sync.snapshot(self.conn, registry or self.registry)["records"]
        return next(r for r in found if r["table"] == table and r["id"] == self.gid(table, local_id))


class WireFormTests(KeptLinkCase):
    def test_the_marker_carries_no_id_and_is_not_an_id(self):
        self.assertEqual(sync.KEPT_LINK, MARKER)
        self.assertTrue(sync.is_kept_link({"kept_here": True}))
        self.assertFalse(sync.is_kept_link(str(uuid.uuid4())))
        self.assertFalse(sync.is_kept_link(None))

    def test_a_link_into_a_list_kept_here_travels_as_the_marker_in_the_log_and_the_copy(self):
        self.choose(stock__places="local")
        place = self.store.create(PLACES, {"name": "Invented pantry"})
        other = self.store.create(PLACES, {"name": "Invented shed"})
        item = self.store.create(DOCS, {"name": "Invented will", "kind": "will", "place": place})
        self.store.update(DOCS, item, {"place": other})
        made, moved = self.lines(DOCS)
        self.assertEqual(made["patch"]["place"], MARKER)
        self.assertEqual(moved["patch"], {"place": MARKER})
        self.assertEqual(moved["columns"], ["place"])  # the field name still says the link changed
        self.assertEqual(self.copied(DOCS, item)["values"]["place"], MARKER)
        text = self.everything()
        for kept in (self.gid(PLACES, place), self.gid(PLACES, other), "Invented pantry", "Invented shed"):
            self.assertNotIn(kept, text)

    def test_an_empty_link_stays_empty_and_a_shared_target_keeps_its_id(self):
        place = self.store.create(PLACES, {"name": "Invented pantry"})
        plain = self.store.create(DOCS, {"name": "Invented lease", "kind": "property"})
        item = self.store.create(DOCS, {"name": "Invented will", "kind": "will", "place": place})
        self.assertIsNone(self.copied(DOCS, plain)["values"]["place"])
        self.assertEqual(self.copied(DOCS, item)["values"]["place"], self.gid(PLACES, place))
        self.assertEqual(self.lines(DOCS)[-1]["patch"]["place"], self.gid(PLACES, place))

    def health_records(self):
        person = self.store.create(PEOPLE, {"name": "Rosa Garcia", "lives_here": True})
        med = self.store.create(INFO, {"person": person, "kind": "medication", "detail": "Invented tablet 5"})
        dose = self.store.create(DOSES, {"recipient": person, "medication": med, "given_at": "2026-11-20T08:00:00",
                                         "amount": "2.5", "unit": "tablet"})
        return person, med, dose

    def test_a_shared_dose_never_names_a_medical_detail_that_is_not_answered_or_kept_here(self):
        for answer in (None, "local"):
            with self.subTest(medical_details=answer or "not answered"):
                self.reset_choices()
                self.conn.execute(f"DELETE FROM {sync.LOG}")
                self.choose(medicine_doses__doses="shared", **({"people__important_info": answer} if answer else {}))
                person, med, dose = self.health_records()
                line = self.lines(DOSES)[-1]
                self.assertEqual(line["patch"]["medication"], MARKER)
                self.assertEqual(line["patch"]["recipient"], self.gid(PEOPLE, person))  # People is shared
                self.assertEqual(self.copied(DOSES, dose)["values"]["medication"], MARKER)
                text = self.everything()
                self.assertNotIn(self.gid(INFO, med), text)
                self.assertNotIn("Invented tablet 5", text)
                self.assertNotIn(INFO, text)  # not even the list's name

    def test_a_link_into_a_module_that_is_off_here_is_the_marker(self):
        car = self.store.create(VEHICLES, {"name": "Invented car"})
        bill = self.store.create(BILLS, {"name": "Invented cover", "kind": "bill", "category": "electricity",
                                         "vehicle": car})
        self.assertEqual(self.copied(BILLS, bill)["values"]["vehicle"], self.gid(VEHICLES, car))
        without = {k: v for k, v in self.registry.items() if not k.startswith("vehicles__")}
        self.assertEqual(self.copied(BILLS, bill, without)["values"]["vehicle"], MARKER)
        self.assertNotIn(self.gid(VEHICLES, car), json.dumps(sync.snapshot(self.conn, without)))
        # a change written while Vehicles is off here writes the marker too
        sync.record(self.conn, self.registry[BILLS], bill, "update", {"vehicle": None}, {"vehicle": car},
                    registry=without)
        self.assertEqual(self.lines(BILLS)[-1]["patch"], {"vehicle": MARKER})

    def test_without_a_registry_a_link_to_another_list_fails_closed(self):
        place = self.store.create(PLACES, {"name": "Invented pantry"})
        item = self.store.create(DOCS, {"name": "Invented will", "kind": "will", "place": place})
        sync.record(self.conn, self.registry[DOCS], item, "update", {"place": None}, {"place": place})
        self.assertEqual(self.lines(DOCS)[-1]["patch"], {"place": MARKER})
        inside = self.store.create(PLACES, {"name": "Invented shelf", "inside": place})  # same list: a real ID
        sync.record(self.conn, self.registry[PLACES], inside, "update", {"inside": None}, {"inside": place})
        self.assertEqual(self.lines(PLACES)[-1]["patch"], {"inside": self.gid(PLACES, place)})

    def test_pairs_into_a_list_kept_here_are_not_written_or_copied(self):
        self.choose(documents__copy_places="local")
        drive = self.store.create(COPIES, {"name": "Invented drive"})
        doc = self.store.create(DOCS, {"name": "Invented will", "kind": "will", "copies": [drive]})
        self.store.update(DOCS, doc, {"copies": []})
        self.assertEqual(self.lines(COPY_JOIN), [])
        self.assertEqual([p for p in sync.snapshot(self.conn, self.registry)["pairs"] if p["table"] == COPY_JOIN], [])
        self.assertNotIn(self.gid(COPIES, drive), self.everything())


class TighterAndLooserTests(KeptLinkCase):
    def test_keeping_a_list_here_cleans_links_and_pairs_into_it_from_waiting_lines(self):
        place = self.store.create(PLACES, {"name": "Invented pantry"})
        drive = self.store.create(COPIES, {"name": "Invented drive"})
        item = self.store.create(DOCS, {"name": "Invented will", "kind": "will", "place": place, "copies": [drive]})
        self.assertEqual(self.lines(DOCS)[-1]["patch"]["place"], self.gid(PLACES, place))
        self.assertEqual(len(self.lines(COPY_JOIN)), 1)
        self.choose(stock__places="local", documents__copy_places="local")
        self.assertEqual(self.lines(DOCS)[-1]["patch"]["place"], MARKER)
        self.assertEqual(self.lines(COPY_JOIN), [])
        text = self.everything()
        self.assertNotIn(self.gid(PLACES, place), text)
        self.assertNotIn(self.gid(COPIES, drive), text)
        self.assertEqual(self.copied(DOCS, item)["values"]["name"], "Invented will")  # the paper itself still goes

    def test_an_unanswered_health_list_is_cleaned_out_of_other_lists_lines_at_start(self):
        self.choose(medicine_doses__doses="shared", people__important_info="shared")
        person = self.store.create(PEOPLE, {"name": "Rosa Garcia", "lives_here": True})
        med = self.store.create(INFO, {"person": person, "kind": "medication", "detail": "Invented tablet 5"})
        self.store.create(DOSES, {"recipient": person, "medication": med, "given_at": "2026-11-20T08:00:00"})
        self.assertEqual(self.lines(DOSES)[-1]["patch"]["medication"], self.gid(INFO, med))
        self.conn.execute(f"DELETE FROM {sharing.TABLE} WHERE table_name = ?", (INFO,))  # back to "not answered"
        sharing.hold_unanswered(self.conn, self.registry)
        self.assertEqual(self.lines(DOSES)[-1]["patch"]["medication"], MARKER)
        self.assertNotIn(self.gid(INFO, med), self.everything())

    def test_sharing_a_list_again_gives_the_links_to_reconnect(self):
        self.choose(stock__places="local", documents__copy_places="local")
        place = self.store.create(PLACES, {"name": "Invented pantry"})
        drive = self.store.create(COPIES, {"name": "Invented drive"})
        doc = self.store.create(DOCS, {"name": "Invented will", "kind": "will", "place": place, "copies": [drive]})
        self.assertEqual(sync.relink(self.conn, self.registry, {PLACES, COPIES}), {"records": [], "pairs": []})
        self.choose(stock__places="shared", documents__copy_places="shared")
        again = sync.relink(self.conn, self.registry, {PLACES, COPIES})
        self.assertIn({"table": DOCS, "id": self.gid(DOCS, doc), "values": {"place": self.gid(PLACES, place)}},
                      again["records"])
        self.assertEqual(again["pairs"], [{"table": COPY_JOIN, "from": self.gid(DOCS, doc),
                                           "to": self.gid(COPIES, drive)}])
        self.assertEqual(self.copied(DOCS, doc)["values"]["place"], self.gid(PLACES, place))
        for row in again["records"]:  # only links into the lists shared again, never another link
            info = self.registry[row["table"]]
            for column in row["values"]:
                self.assertIn(info.table.columns[column].to, ("places", "stock.places", "copy_places"))


class ReminderMoveTests(KeptLinkCase):
    def move(self, state="moved"):
        car = self.store.create(VEHICLES, {"name": "Invented car"})
        policy = self.store.create(INSURANCE, {"vehicle": car, "name": "Invented cover", "renew_by": "2027-01-10"})
        bill = None
        if state != "kept":
            bill = self.store.create(BILLS, {"name": "Invented cover", "kind": "bill", "category": "electricity"})
        self.conn.execute(
            "INSERT INTO core__reminder_moves (source_table, source_id, source_global_id, target_table, target_id, "
            "target_global_id, state, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'x', 'x')",
            (INSURANCE, policy, self.gid(INSURANCE, policy), BILLS, bill, self.gid(BILLS, bill) if bill else None,
             state))
        return policy, bill

    def moves(self, registry=None):
        return sync.snapshot(self.conn, registry or self.registry)["reminder_moves"]

    def test_a_move_between_two_shared_lists_is_in_the_copy(self):
        policy, bill = self.move()
        self.assertEqual(self.moves(), [{"from_table": INSURANCE, "from": self.gid(INSURANCE, policy),
                                         "to_table": BILLS, "to": self.gid(BILLS, bill), "state": "moved"}])

    def test_a_move_that_names_a_list_kept_here_or_off_is_left_out(self):
        policy, bill = self.move()
        self.move("kept")
        for kept, local_id in ((INSURANCE, policy), (BILLS, bill)):
            with self.subTest(kept=kept):
                self.reset_choices()
                self.choose(**{kept: "local"})
                self.assertEqual(self.moves(), [])
                text = json.dumps(sync.snapshot(self.conn, self.registry))
                self.assertNotIn(self.gid(kept, local_id), text)  # nothing of the list kept here: not even its ID
                self.assertNotIn(kept, text)
        self.reset_choices()
        without = {k: v for k, v in self.registry.items() if not k.startswith("vehicles__")}
        self.assertEqual(self.moves(without), [])
        self.assertEqual(len(self.moves()), 2)


class DerivedWriteRuleTests(TempDirTestCase):
    """No effect or copy out of a health or private list into a more open one (decision 0304)."""

    def copy(self, name, change=None):
        folder = self.tmp / "modules" / name
        shutil.copytree(ROOT / "modules" / name, folder)
        if change:
            path = folder / "tables.toml"
            text = path.read_text(encoding="utf-8")
            for old, new in change:
                self.assertIn(old, text)
                text = text.replace(old, new, 1)
            path.write_text(text, encoding="utf-8")
        return folder

    def problems(self, folder):
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        return " ".join(caught.exception.problems)

    def test_every_shipped_module_and_example_loads_under_the_rule(self):
        found, failures = modules.discover(ROOT / "modules")
        self.assertEqual(failures, {})
        self.assertEqual(len(modules.dependency_order(found, failures)), len(found))
        self.assertEqual(failures, {})
        for folder in (ROOT / "examples").iterdir():
            if (folder / "module.toml").exists():
                modules.load_module(folder)

    DEMO = '''name = "demo"
title = "Demo"
version = "1.0.0"
description = "A made-up module for tests."
core_api = "1"
kind = "declarative"
requires = []
outbound_hosts = []
'''
    TABLES = '''[tables.things]
title = "Things"
{things}columns.name = {{ type = "text", required = true }}
columns.count = {{ type = "decimal" }}

[tables.uses]
title = "Uses"
{uses}columns.thing = {{ type = "link", to = "things", required = true, on_delete = "restrict" }}
columns.amount = {{ type = "decimal", required = true }}
columns.direction = {{ type = "choice", required = true, choices = ["in", "out"] }}

[tables.uses.{kind}]
{rule}
'''
    ADJUSTS = 'link = "thing"\nquantity = "count"\namount = "amount"\ndirection = "direction"\nadds = ["in"]'
    TOTAL = 'link = "thing"\namount = "amount"\ninto = "count"'

    def demo(self, kind, rule, uses="", things=""):
        self.write("modules/demo/module.toml", self.DEMO)
        self.write("modules/demo/tables.toml", self.TABLES.format(kind=kind, rule=rule, uses=uses, things=things))
        return self.tmp / "modules" / "demo"

    def test_adjusts_and_total_out_of_a_health_or_private_list_need_a_list_as_closed(self):
        health, private = "health = true\n", "private = true\nsuggestions = false\n"
        for kind, rule in (("adjusts", self.ADJUSTS), ("total", self.TOTAL)):
            with self.subTest(kind=kind):
                said = self.problems(self.demo(kind, rule, uses=health))
                self.assertIn("a health list, so it may only write into a list that is health too; 'things' is not",
                              said)
                self.assertIn("decision 0304", said)
                said = self.problems(self.demo(kind, rule, uses=private))
                self.assertIn("a private list, so it may only write into a list that is private too", said)
                said = self.problems(self.demo(kind, rule, uses=health, things=private))
                self.assertIn("health list, so it may only write into a list that is health too", said)
                modules.load_module(self.demo(kind, rule, uses=health, things=health))
                modules.load_module(self.demo(kind, rule, uses=private, things=private))
                modules.load_module(self.demo(kind, rule, things=health))  # an open list may write into a closed one

    ACTION = '''[tables.things]
title = "Things"
{things}columns.name = {{ type = "text", required = true }}
columns.last_done = {{ type = "date" }}
columns.note = {{ type = "text" }}

[[tables.things.actions]]
key = "done"
label = "Mark done"
done = "Marked done on {{done_on}}."
adds = {{ table = "uses", link = "thing", ask = ["done_on"], copy = {{ note = "note" }} }}
{latest}
[tables.uses]
title = "Uses"
{uses}columns.thing = {{ type = "link", to = "things", required = true, on_delete = "restrict" }}
columns.done_on = {{ type = "date", required = true }}
columns.note = {{ type = "text" }}
'''

    def action(self, things="", uses="", latest=True):
        self.write("modules/demo/module.toml", self.DEMO)
        self.write("modules/demo/tables.toml", self.ACTION.format(
            things=things, uses=uses, latest='latest = { date = "done_on", into = "last_done" }\n' if latest else ""))
        return self.tmp / "modules" / "demo"

    def test_an_action_that_adds_a_record_or_writes_a_date_back_follows_the_rule(self):
        health = "health = true\n"
        said = self.problems(self.action(things=health, latest=False))
        self.assertIn("action 'done': the record it adds starts from 'things', a health list", said)
        said = self.problems(self.action(uses=health))
        self.assertIn("action 'done', latest: the date written back starts from 'uses', a health list", said)
        modules.load_module(self.action(uses=health, latest=False))  # an open list may add into a health one
        modules.load_module(self.action(things=health, uses=health))
        modules.load_module(self.action())

    def failures(self, *names, change=None, changed=None):
        for name in names:
            self.copy(name, change if name == changed else None)
        found, failures = modules.discover(self.tmp / "modules")
        modules.dependency_order(found, failures)
        return failures

    def test_takes_from_out_of_a_health_list_into_stock_is_refused(self):
        # A health list can't have near_shift (decision 0268), so it goes too, leaving takes_from as the one problem.
        near_shift = '[tables.servings.near_shift]\nper = "pet"\nwhen = "given_at"\nfirst = "food"\nentry = "first feeding of"\n'
        said = self.failures("people", "pets", "stock", "pet_feeding", changed="pet_feeding",
                             change=[("[tables.servings]\n", "[tables.servings]\nhealth = true\n"), (near_shift, "")])
        self.assertIn("takes_from: the Stock out it writes starts from 'servings', a health list",
                      " ".join(failures_of(said, "pet_feeding")))

    def test_takes_over_from_a_health_list_into_an_open_list_is_refused(self):
        said = self.failures("people", "stock", "vehicles", "bills_insurance", changed="vehicles",
                             change=[("[tables.insurance]\n", "[tables.insurance]\nhealth = true\n")])
        self.assertIn("takes_over: a moved reminder starts from 'vehicles.insurance', a health list",
                      " ".join(failures_of(said, "bills_insurance")))


def failures_of(failures, name):
    return failures.get(name, [])
