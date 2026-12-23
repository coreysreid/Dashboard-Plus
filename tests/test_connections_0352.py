"""Tests for Connections underneath (decision 0352): every helper becomes a connection with nothing lost, a backup from before still restores, one function decides what may cross, and only a program is ever given anything."""
import json
import re
import sqlite3

from support import ROOT, TempDirTestCase
from dashboard.core import connections, db, helpers, migrations, records, restore, startup
from dashboard.core.schema import target_table

PETS = "pets__pets"
OLD_COLUMNS = ["id", "key_id", "slug", "name", "access", "modules", "created_at", "last_used_at", "revoked_at",
               "rotated_at", "key_pending_at", "key_generation", "health_yes_at", "access_hints_yes_at", "lists"]
# Every shape a helper can have had: (key_id, access, parts, revoked, pending, generation, health, hints, lists)
OLD = [("k1", "suggest", ["pets", "stock"], None, None, 0, None, None, None),  # from before decision 0308
       ("k2", "read", ["pets"], None, None, 3, "2026-06-01T00:00:00+00:00", None, [PETS, "pets__treatments"]),
       ("k3", "suggest", ["home_layout"], "2026-07-01T00:00:00+00:00", None, 1, None, "2026-06-02T00:00:00+00:00",
        ["home_layout__exits"]),
       ("k4", "suggest", ["people"], None, "2026-07-02T00:00:00+00:00", 2, None, None, []),  # every list taken back
       ("k5", "suggest", ["gone_part"], None, None, 0, None, None, ["gone_part__things"])]  # a part since removed


def old_rule(helper, registry: dict) -> dict:
    """What decisions 0074 to 0308 gave a helper, written out again here so the program is not its own witness:
    {list: (details sent, private details held back, links hidden)}."""
    layouts = {f"{i.module.name}__{i.table.ledger['layouts']}" for i in registry.values()
               if i.table.ledger and i.table.ledger.get("layouts")}
    given = {n for n, i in registry.items() if i.module.name in helper.modules and not i.table.private
             and (helper.health_yes_at is not None or not i.table.health) and n not in layouts
             and (helper.lists is None or n in helper.lists)}
    found = {}
    for name in given:
        info = registry[name]
        held = {c.name for c in info.table.columns.values()
                if c.sensitive or (c.guard == "where_kept" and helper.access_hints_yes_at is None)}
        links = {c.name for c in info.table.columns.values() if c.type in ("link", "links")
                 and target_table(info.module.name, c) not in given}
        found[name] = (tuple(c for c in info.table.columns if c not in held | links), held, links)
    return found


class MoveTests(TempDirTestCase):
    """A data file from before, moved onto connections."""

    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        self.data.mkdir()
        self.path = self.data / "dashboard.db"
        self.core = migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER)
        conn = db.connect(self.path)
        migrations.migrate(conn, {migrations.CORE_TRACK: [m for m in self.core if m.number < 26]})
        for number, (key_id, access, parts, off, pending, count, health, hints, lists) in enumerate(OLD, 1):
            conn.execute(f"INSERT INTO core__helpers ({', '.join(OLD_COLUMNS)}) VALUES ({', '.join('?' * 15)})",
                         (number * 3, key_id, f"helper-{key_id}", f"Helper {key_id}", access, json.dumps(parts),
                          "2026-05-01T00:00:00+00:00", "2026-05-02T00:00:00+00:00", off, None, pending, count, health,
                          hints, None if lists is None else json.dumps(lists)))
        conn.execute("INSERT INTO core__helper_batches (id, helper_id, request_key, body_hash, why, created_at) "
                     "VALUES (7, 6, 'r1', 'h', 'Invented', '2026-06-01')")
        conn.execute("INSERT INTO core__helper_allowances (helper_id, day, extra, granted_at, granted_by) "
                     "VALUES (6, '2026-06-01', 200, '2026-06-01', 'person')")
        conn.commit()
        self.before = self.rows(conn)
        conn.close()

    def rows(self, conn) -> list[dict]:
        return [{k: (json.loads(r[k]) if k in ("lists", "modules") and r[k] is not None else r[k]) for k in OLD_COLUMNS}
                for r in conn.execute("SELECT * FROM core__helpers ORDER BY id")]

    def move(self):
        conn = db.connect(self.path)
        self.addCleanup(conn.close)
        migrations.migrate(conn, {migrations.CORE_TRACK: self.core})
        return conn

    def test_nothing_is_lost_and_every_suggestion_still_belongs_to_its_helper(self):
        conn = self.move()
        self.assertEqual(self.rows(conn), self.before)  # the old name still answers the same
        found = {h.id: h for h in helpers.all_helpers(conn)}
        self.assertEqual(len(found), len(OLD))
        for row in self.before:
            helper = found[row["id"]]
            self.assertEqual({k: getattr(helper, k) for k in OLD_COLUMNS}, row)
            self.assertEqual(helper.kind, connections.PROGRAM)
        self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
        for table in ("core__helper_batches", "core__helper_allowances"):
            self.assertIn(connections.TABLE, conn.execute("SELECT sql FROM sqlite_master WHERE name = ?",
                                                          (table,)).fetchone()[0])
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO core__helper_batches (helper_id, request_key, body_hash, why, created_at) "
                         "VALUES (999, 'x', 'h', 'x', 'x')")

    def test_the_update_keeps_a_copy_from_before_and_that_copy_restores_with_the_same_answers(self):
        report = startup.prepare(self.data, ROOT / "modules")
        copy = next(iter((self.data / "backups").glob("before-update-*.db")))
        old = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
        self.addCleanup(old.close)
        self.assertEqual(old.execute("SELECT type FROM sqlite_master WHERE name = 'core__helpers'").fetchone()[0], "table")
        self.assertEqual(old.execute("SELECT COUNT(*) FROM core__helpers").fetchone()[0], len(OLD))
        keys = {f"{n:064x}": row[0] for n, row in enumerate(OLD) if row[3] is None}  # no key for the one turned off
        helpers._write_keys(self.data, keys)

        def answers():
            conn = db.connect(self.path)
            try:
                registry = records.build_registry(report.loaded)
                return {h.key_id: (h.active, h.access, h.modules, h.lists,
                                   sorted(n for n in helpers.allowed_registry(registry, h) if not registry[n].table.health))
                        for h in helpers.all_helpers(conn)}
            finally:
                conn.close()
        now = answers()
        restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", copy.name), report.loaded)
        self.assertEqual(answers(), now)  # but the health and access hint yeses are asked again, as in 0305
        conn = db.connect(self.path)
        self.addCleanup(conn.close)
        self.assertFalse(any(h.reads_health or h.reads_access_hints for h in helpers.all_helpers(conn)))

    def test_the_old_name_can_change_what_it_could_but_never_which_lists_are_given(self):
        conn = self.move()
        conn.execute("UPDATE core__helpers SET access = 'read' WHERE id = 3")
        self.assertEqual(helpers.get(conn, 3).access, "read")
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("UPDATE core__helpers SET lists = '[\"people__people\"]' WHERE id = 3")
        self.assertIsNone(helpers.get(conn, 3).lists)


class DecideTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.parts = sorted({i.module.name for i in self.registry.values()})

    def kinds(self):
        """Links of every shape: each part alone, all, health and hint yeses, some lists, older with every list."""
        every = sorted(self.registry)
        shapes = [([p], None) for p in self.parts] + [(self.parts, None), (self.parts, every), (self.parts, every[::2]),
                                                      (self.parts[::2], every), (self.parts, []), ([], every)]
        for parts, lists in shapes:
            for health in (None, "x"):
                for hints in (None, "x"):
                    yield connections.Connection(1, "k", "s", "N", "suggest", parts, "x", None, None, None, None, 0,
                                                 health, hints, lists)

    def test_the_one_function_gives_every_list_exactly_what_the_rules_before_it_gave(self):
        tried = 0
        for link in self.kinds():
            wanted = old_rule(link, self.registry)
            self.assertEqual(set(helpers.allowed_registry(self.registry, link)), set(wanted))
            for name, info in self.registry.items():
                answer = connections.may_cross(link, self.registry, name)
                if name not in wanted:
                    self.assertEqual(answer, connections.NOTHING, name)
                    continue
                self.assertEqual((answer.yes, answer.details, set(answer.kept), set(answer.hidden)),
                                 (True, *wanted[name]), name)
                self.assertEqual(helpers.private_columns(info, link), answer.kept)
                self.assertEqual({c.name for c in helpers.hidden_links(info, link, self.registry)}, answer.hidden)
                tried += 1
        self.assertGreater(tried, 500)

    def test_a_deleted_record_an_unknown_list_and_a_list_switched_off_never_cross(self):
        link = connections.Connection(1, "k", "s", "N", "suggest", self.parts, "x", None, None)
        self.assertTrue(connections.may_cross(link, self.registry, PETS, {"deleted_at": None}).yes)
        self.assertFalse(connections.may_cross(link, self.registry, PETS, {"deleted_at": "2026-01-01"}).yes)
        self.assertFalse(connections.may_cross(link, self.registry, "nothing__here").yes)
        off = {n: i for n, i in self.registry.items() if i.module.name != "pets"}
        self.assertFalse(connections.may_cross(link, off, PETS).yes)

    def test_only_a_program_is_ever_given_anything(self):
        helper, _key = helpers.issue(self.conn, self.data, "Later device", "suggest", self.parts, sorted(self.registry))
        for kind in connections.KINDS[1:]:
            self.conn.execute("UPDATE core__connections SET kind = ? WHERE id = ?", (kind, helper.id))
            self.conn.commit()
            self.assertIsNone(helpers.get(self.conn, helper.id))  # nor on Settings, Connections or behind a key
            self.assertIsNone(helpers.verify(self.conn, self.data, f"Bearer {_key}"))
            link = connections.Connection(1, "k", "s", "N", "suggest", self.parts, "x", None, None, kind=kind)
            self.assertEqual(connections.lists_crossing(link, self.registry), {})
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("UPDATE core__connections SET kind = 'anything' WHERE id = ?", (helper.id,))

    def test_a_connection_starts_with_no_yes_and_only_the_lists_ticked(self):
        helper, _key = helpers.issue(self.conn, self.data, "New one", "read", ["pets"], [PETS])
        self.assertEqual((helper.lists, helper.reads_health, helper.reads_access_hints), ([PETS], False, False))
        self.assertEqual(set(connections.lists_crossing(helper, self.registry)), {PETS})

    def test_no_other_file_works_out_what_a_connection_may_see(self):
        """The rule's own words (a helper's yeses and lists against a table) are in connections.py only."""
        for path in sorted((ROOT / "src" / "dashboard").rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            if path.name != "connections.py":
                self.assertIsNone(re.search(r"not \w+\.table\.health\)|\.name in \w+\.modules\b", text), str(path))
