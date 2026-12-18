"""Tests for the pairing consent record (decision 0302): the rules agreed, a fresh yes for more, the first copy as agreed, lists shared again, and what blocks pairing."""
import json
import re
import shutil
import tomllib
from unittest import mock

from support import ROOT, TempDirTestCase, share_as_before_0306
from dashboard.core import db, records, settings, startup, sync, sync_consent
from dashboard.core import sync_sharing as sharing

PEOPLE, INFO, DOSES = "people__people", "people__important_info", "medicine_doses__doses"
ITEMS, PLACES, MOVES, REFUNDS = "stock__items", "stock__places", "stock__movements", "stock__refunds"
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
SECRETS = ("Invented tablet 5", "Invented allergy", "Invented beans note", "987.65")


class ConsentTestCase(TempDirTestCase):
    MODULES = ("people", "stock", "medicine_doses")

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
        self.store = records.Records(self.conn, self.registry)
        share_as_before_0306(self.conn, self.report.loaded)  # decision 0306: about lists already shared
        settings.put(self.conn, "household.country", "Australia")

    def fill(self):
        """Invented records with values that must never reach a consent record."""
        person = self.store.create(PEOPLE, {"name": "Rosa Garcia"})
        med = self.store.create(INFO, {"person": person, "kind": "medication", "detail": SECRETS[0]})
        self.store.create(INFO, {"person": person, "kind": "allergy", "detail": SECRETS[1]})
        self.store.create(DOSES, {"recipient": person, "medication": med, "given_at": "2026-11-20T08:00:00",
                                  "amount": "2.5", "unit": "tablet"})
        beans = self.store.create(ITEMS, {"name": "Kidney beans", "category": "pantry", "unit": "tins",
                                          "notes": SECRETS[2]})
        self.store.create(MOVES, {"item": beans, "reason": "bought", "amount": 2, "happened_on": "2026-11-18",
                                  "price": SECRETS[3], "price_basis": "total"})
        return beans

    def answer(self, choice="local"):
        sharing.apply(self.conn, self.registry, {INFO: choice, DOSES: choice})

    def agree(self, **kwargs):
        return sync_consent.record(self.conn, self.registry, kwargs.pop("name", "User 2's laptop"),
                                   kwargs.pop("agreed_by", "User 1"), **kwargs)

    def count(self):
        return self.conn.execute(f"SELECT COUNT(*) FROM {sync_consent.TABLE}").fetchone()[0]

    def mark(self):
        return self.conn.execute("SELECT COALESCE(MAX(id), 0) FROM core__audit").fetchone()[0]


class BlockingTests(ConsentTestCase):
    def test_unanswered_health_lists_block_pairing_but_check_is_unchanged(self):
        self.assertEqual(sync.check(self.conn, self.registry), [])  # what its callers always saw
        blocks = sync.before_pairing(self.conn, self.registry)
        self.assertEqual(len(blocks), 2)
        for name in (INFO, DOSES):
            self.assertTrue(any(name in b and "Share them or keep them here?" in b for b in blocks), name)
        with self.assertRaises(sync_consent.ConsentError) as refused:
            self.agree()
        self.assertIn("Share them or keep them here?", str(refused.exception))
        self.assertEqual(self.count(), 0)
        self.answer()
        self.assertEqual(sync.before_pairing(self.conn, self.registry), [])
        self.agree()
        self.assertEqual(self.count(), 1)

    def test_a_problem_check_finds_blocks_pairing_and_the_first_copy(self):
        self.answer()
        consent = self.agree()
        self.conn.execute("CREATE TABLE zzz__stray (id INTEGER PRIMARY KEY)")
        self.conn.commit()
        self.assertTrue(sync.check(self.conn, self.registry))
        self.assertEqual(sync.before_pairing(self.conn, self.registry), sync.check(self.conn, self.registry))
        with self.assertRaises(sync_consent.ConsentError):
            self.agree()
        with self.assertRaises(sync_consent.ConsentError):
            sync_consent.first_copy(self.conn, self.registry, consent)
        self.assertEqual(self.count(), 1)


class RecordTests(ConsentTestCase):
    def test_a_consent_keeps_names_and_choice_words_only(self):
        self.fill()
        self.answer()
        sharing.apply(self.conn, self.registry, {f"{MOVES}.price": "shared", PLACES: "local"})
        consent = self.agree()
        self.assertRegex(consent["pairing_id"], UUID)
        self.assertEqual((consent["name"], consent["agreed_by"]), ("User 2's laptop", "User 1"))
        self.assertEqual(consent["rules"], sharing.current(self.conn, self.registry))
        words = set(sharing.LIST_CHOICES) | set(sharing.DETAIL_CHOICES) | {sharing.ASK}
        for key, choice in consent["rules"].items():
            table, _, column = key.partition(".")
            self.assertIn(table, self.registry)
            if column:
                self.assertIn(column, self.registry[table].table.columns)
            self.assertIn(choice, words)
        versions = {name: tomllib.loads((ROOT / "modules" / name / "module.toml").read_text(encoding="utf-8"))["version"]
                    for name in ("medicine_doses", "people", "stock")}  # each module's own version, whatever it is now
        self.assertEqual(consent["modules"], versions)
        state = sync.read_state(self.conn)
        self.assertEqual((consent["epoch"], consent["household_id"]), (state["epoch"], state["household_id"]))
        self.assertEqual(consent["exchange_schema"], sync.EXCHANGE_SCHEMA)
        row = json.dumps([list(r) for r in self.conn.execute(f"SELECT * FROM {sync_consent.TABLE}")])
        for secret in SECRETS + ("Rosa Garcia", "Kidney beans"):
            self.assertNotIn(secret, row)
        (audit,) = self.conn.execute("SELECT * FROM core__audit WHERE table_name = ?", (sync_consent.TABLE,)).fetchall()
        self.assertEqual((audit["action"], audit["record_id"]), ("sync_consent", consent["id"]))
        self.assertLess(consent["audit_mark"], audit["id"])
        self.assertEqual(sync_consent.latest(self.conn, consent["pairing_id"]), consent)

    def test_the_name_and_who_agreed_are_checked(self):
        self.answer()
        for name, by in (("", "User 1"), ("   ", "User 1"), ("x" * 61, "User 1"), ("User 2's laptop", ""),
                         ("Laptop\nsecond line", "User 1"), ("Card 4111 1111 1111 1111", "User 1"),
                         ("User 2's laptop", "password: hunter22")):
            with self.assertRaises(sync_consent.ConsentError, msg=repr((name, by))):
                self.agree(name=name, agreed_by=by)
        self.assertEqual(self.count(), 0)
        self.assertEqual(self.agree(name="  Kitchen PC  ")["name"], "Kitchen PC")

    def test_rules_shown_on_screen_must_still_be_todays(self):
        self.answer()
        shown = sharing.current(self.conn, self.registry)
        sharing.apply(self.conn, self.registry, {f"{MOVES}.price": "shared"})
        with self.assertRaises(sync_consent.ConsentError) as refused:
            self.agree(shown=shown)
        self.assertIn("changed", str(refused.exception))
        self.assertEqual(self.count(), 0)
        self.agree(shown=sharing.current(self.conn, self.registry))

    def test_a_fresh_yes_adds_a_row_for_the_same_pairing(self):
        self.answer()
        first = self.agree()
        sharing.apply(self.conn, self.registry, {f"{MOVES}.price": "shared"})
        again = self.agree(pairing_id=first["pairing_id"])
        self.assertEqual(again["pairing_id"], first["pairing_id"])
        self.assertEqual(sync_consent.latest(self.conn, first["pairing_id"]), again)
        self.assertEqual([c["id"] for c in sync_consent.consents(self.conn)], [first["id"], again["id"]])
        with self.assertRaises(sync_consent.ConsentError):
            self.agree(pairing_id="00000000-0000-4000-8000-000000000000")
        self.assertIsNone(sync_consent.latest(self.conn, "00000000-0000-4000-8000-000000000000"))

    def test_the_database_refuses_an_empty_name(self):
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(f"INSERT INTO {sync_consent.TABLE} (pairing_id, name, agreed_by, agreed_at, "
                              f"household_id, epoch, exchange_schema, rules, modules) VALUES "
                              f"(?, '', 'User 1', 'now', 'h', 1, 1, '{{}}', '{{}}')", ("0" * 36,))


class FreshYesTests(ConsentTestCase):
    def test_nothing_changed_needs_no_yes(self):
        self.answer()
        found = sync_consent.needs_fresh_yes(self.conn, self.registry, self.agree())
        self.assertEqual((found["more"], found["now_kept_here"], found["needs_yes"]), ([], [], False))
        self.assertEqual((found["modules_changed"], found["epoch_changed"]), ([], False))

    def test_more_uses_the_same_definition_as_the_page_confirmation(self):
        self.answer()
        consent = self.agree()
        wanted = {f"{MOVES}.price": "shared", DOSES: "shared", REFUNDS: "shared_not_private"}
        expected = sharing.starts(self.conn, self.registry, wanted)
        sharing.apply(self.conn, self.registry, wanted)
        found = sync_consent.needs_fresh_yes(self.conn, self.registry, consent)
        shape = lambda entries: [(e["table"], [c.name for c in e["columns"]], e["list_starts"], e["private"])
                                 for e in entries]
        self.assertEqual(shape(found["more"]), shape(expected))
        self.assertTrue(found["needs_yes"])
        self.assertTrue(found["private"])
        self.assertEqual(found["now_kept_here"], [])

    def test_tighter_needs_no_yes_and_is_said_as_now_kept_here(self):
        self.answer("shared")
        consent = self.agree()
        sharing.apply(self.conn, self.registry, {PLACES: "local", f"{ITEMS}.notes": "local", DOSES: "local"})
        found = sync_consent.needs_fresh_yes(self.conn, self.registry, consent)
        self.assertFalse(found["needs_yes"])
        self.assertEqual(found["more"], [])
        kept = {e["table"]: e for e in found["now_kept_here"]}
        self.assertEqual(set(kept), {PLACES, ITEMS, DOSES})
        self.assertTrue(kept[PLACES]["list_stops"] and kept[DOSES]["list_stops"])
        self.assertEqual([c.name for c in kept[ITEMS]["columns"]], ["notes"])
        self.assertFalse(kept[ITEMS]["list_stops"])

    def test_a_list_or_detail_the_agreement_never_named_needs_a_yes(self):
        self.answer()
        consent = self.agree()
        consent["rules"].pop(PLACES)  # as if Places came with a module switched on after the agreement
        consent["rules"].pop(f"{ITEMS}.notes")  # as if its module only now lets the detail travel
        consent["modules"]["stock"] = "0.9.0"
        found = sync_consent.needs_fresh_yes(self.conn, self.registry, consent)
        more = {e["table"]: e for e in found["more"]}
        self.assertTrue(more[PLACES]["list_starts"])
        self.assertEqual([c.name for c in more[ITEMS]["columns"]], ["notes"])
        self.assertTrue(found["needs_yes"])
        self.assertEqual(found["modules_changed"], ["stock"])


class FirstCopyTests(ConsentTestCase):
    def test_the_first_copy_is_exactly_what_was_agreed(self):
        self.fill()
        self.answer()
        consent = self.agree()
        then = sync.snapshot(self.conn, self.registry)
        sharing.apply(self.conn, self.registry, {f"{MOVES}.price": "shared", INFO: "shared"})
        today = json.dumps(sync.snapshot(self.conn, self.registry))
        self.assertIn(SECRETS[1], today)  # today's choices would send more
        copy = sync_consent.first_copy(self.conn, self.registry, consent)
        self.assertEqual(copy["records"], then["records"])
        self.assertEqual(copy["pairs"], then["pairs"])
        self.assertEqual(copy["rules"], "agreed")
        text = json.dumps(copy)
        for secret in (SECRETS[0], SECRETS[1], SECRETS[3]):  # kept here when agreed; the beans note was shared
            self.assertNotIn(secret, text)
        self.assertIn(SECRETS[2], text)
        self.assertNotIn("rules", sync.snapshot(self.conn, self.registry))  # today's default is as it was

    def test_kept_here_since_the_agreement_stays_out_of_the_first_copy(self):
        self.fill()
        self.answer()
        consent = self.agree()
        sharing.apply(self.conn, self.registry, {ITEMS: "local", f"{PEOPLE}.name": "local"})
        copy = sync_consent.first_copy(self.conn, self.registry, consent)
        self.assertFalse([r for r in copy["records"] if r["table"] == ITEMS])
        (person,) = [r for r in copy["records"] if r["table"] == PEOPLE]
        self.assertNotIn("name", person["values"])
        self.assertIn("name", person["withheld"])
        self.assertNotIn("Kidney beans", json.dumps(copy))

    def test_a_link_into_a_list_kept_here_when_agreed_goes_as_the_marker(self):
        beans = self.fill()
        self.answer()
        sharing.apply(self.conn, self.registry, {ITEMS: "local"})
        consent = self.agree()
        sharing.apply(self.conn, self.registry, {ITEMS: "shared"})  # shared again since, so today's copy has it
        bean_id = self.conn.execute(f"SELECT {sync.ID} FROM {ITEMS} WHERE id = ?", (beans,)).fetchone()[0]
        (move,) = [r for r in sync.snapshot(self.conn, self.registry)["records"] if r["table"] == MOVES]
        self.assertEqual(move["values"]["item"], bean_id)
        copy = sync_consent.first_copy(self.conn, self.registry, consent)
        (move,) = [r for r in copy["records"] if r["table"] == MOVES]
        self.assertEqual(move["values"]["item"], sync.KEPT_LINK)  # decisions 0302 and 0304 together
        self.assertNotIn(bean_id, json.dumps(copy))

    def test_a_list_the_agreement_never_named_is_not_copied(self):
        self.fill()
        self.answer()
        consent = self.agree()
        consent["rules"].pop(ITEMS)
        copy = sync_consent.first_copy(self.conn, self.registry, consent)
        self.assertFalse([r for r in copy["records"] if r["table"] == ITEMS])
        self.assertTrue([r for r in copy["records"] if r["table"] == MOVES])

    def test_a_reminder_move_naming_a_list_kept_here_is_left_out(self):
        self.answer()
        sharing.apply(self.conn, self.registry, {PLACES: "local"})
        consent = self.agree()
        moves = [{"from_table": ITEMS, "from": "a", "to_table": MOVES, "to": "b", "state": "moved"},
                 {"from_table": ITEMS, "from": "c", "to_table": PLACES, "to": "d", "state": "moved"},
                 {"from_table": "gone__list", "from": "e", "to_table": ITEMS, "to": "f", "state": "moved"}]
        with mock.patch.object(sync, "_reminder_moves", return_value=moves):
            self.assertEqual(sync.snapshot(self.conn, self.registry)["reminder_moves"], moves)  # as before
            copy = sync_consent.first_copy(self.conn, self.registry, consent)
        self.assertEqual(copy["reminder_moves"], moves[:1])


class SharedAgainTests(ConsentTestCase):
    def test_lists_and_details_shared_again_after_a_point(self):
        self.answer()
        apply = lambda wanted: sharing.apply(self.conn, self.registry, wanted)
        apply({PLACES: "local", f"{PEOPLE}.phone": "local"})
        mark = self.mark()
        apply({PLACES: "shared"})  # kept here, now shared again
        apply({DOSES: "shared"})  # answered "keep them here", now shared
        apply({f"{PEOPLE}.phone": "shared"})  # a detail kept here, now shared
        apply({MOVES: "shared_not_private"})
        apply({MOVES: "shared"})  # its private details now travel
        apply({ITEMS: "local"})
        apply({ITEMS: "shared"})
        apply({ITEMS: "local"})  # back to kept here: nothing of it goes, nothing to copy
        found = sharing.shared_again(self.conn, self.registry, after_id=mark)
        self.assertEqual([(e["key"], e["kind"]) for e in found],
                         [(PLACES, "list"), (DOSES, "list"), (f"{PEOPLE}.phone", "detail"),
                          (MOVES, "private details")])
        self.assertTrue(all(e["id"] > mark for e in found))
        self.assertEqual(sharing.shared_again(self.conn, self.registry, after_id=self.mark()), [])

    def test_a_health_list_not_answered_then_shared_counts_and_undo_does_not(self):
        sharing.apply(self.conn, self.registry, {INFO: "local"})
        entry = sharing.apply(self.conn, self.registry, {DOSES: "shared"})
        found = sharing.shared_again(self.conn, self.registry)
        self.assertEqual([e["key"] for e in found], [DOSES])
        sharing.undo(self.conn, self.registry, entry)
        self.assertEqual(sharing.shared_again(self.conn, self.registry), [])

    def test_by_time_and_since_a_consent(self):
        self.answer()
        sharing.apply(self.conn, self.registry, {PLACES: "local"})
        consent = self.agree()
        self.assertEqual(sync_consent.shared_again_since(self.conn, self.registry, consent), [])
        sharing.apply(self.conn, self.registry, {PLACES: "shared"})
        (entry,) = sync_consent.shared_again_since(self.conn, self.registry, consent)
        self.assertEqual(entry["key"], PLACES)
        self.assertEqual(sharing.shared_again(self.conn, self.registry, after_time="2999-01-01T00:00:00+00:00"), [])
        self.assertEqual(len(sharing.shared_again(self.conn, self.registry, after_time="2000-01-01T00:00:00+00:00")), 1)


class FilesTests(TempDirTestCase):
    def test_the_decision_is_recorded_indexed_and_on_the_roadmap(self):
        (found,) = (ROOT / "docs" / "decisions").glob("0302-*.md")
        text = found.read_text(encoding="utf-8")
        for said in ("not used until pairing", "How hard it is to undo", "downsides"):
            self.assertIn(said, text)
        self.assertIn("0302", (ROOT / "docs" / "decisions" / "INDEX.md").read_text(encoding="utf-8"))
        self.assertIn("0302", (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8"))

    def test_core_code_names_no_module(self):
        source = (ROOT / "src" / "dashboard" / "core" / "sync_consent.py").read_text(encoding="utf-8")
        for name in ("medicine", "people", "pets", "doses", "stock"):
            self.assertNotIn(f'"{name}', source)
