"""Tests for reads kept for one page (decision 0199): every example household's pages are the same with and without them, and a change is never hidden."""
import re
import sqlite3
from datetime import date
from unittest import mock

from support import EXAMPLE_HOUSEHOLDS, ROOT, TempDirTestCase
from dashboard.core import db, settings, startup
from dashboard.web.app import create_app
import load_example

BASE = "http://127.0.0.1:5199"
FIXED_PAGES = ("/", "/attention", "/to-do", "/to-do/week", "/to-do/calendar")


def page_paths(conn: sqlite3.Connection, registry: dict) -> list[str]:
    """Home, Needs attention, Things to do, and for every list that has records: the list, its first record's page,
    its calendar and that record's timeline (a path that answers 404 is skipped by the caller)."""
    paths = list(FIXED_PAGES)
    for name, info in sorted(registry.items()):
        first = conn.execute(f"SELECT MIN(id) FROM {name} WHERE deleted_at IS NULL").fetchone()[0]
        if first is None:
            continue
        paths += [f"/t/{name}", f"/t/{name}/{first}", f"/timeline/{name}/{first}"]
        if info.table.calendar:
            paths.append(f"/calendar/{name}")
    return paths


class SamePagesTests(TempDirTestCase):
    """The proof that keeping reads changes nothing a household sees."""

    def render(self, app, paths: list[str]) -> dict[str, str]:
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        stamp = re.compile(r"\d{1,2}(:|%3A)\d\d( ?[ap]m)?")  # the minute a page is drawn may turn between two runs
        shown = {}
        for path in paths:
            response = client.get(path, base_url=BASE)
            if response.status_code == 404:
                continue
            shown[path] = (response.status_code, stamp.sub("TIME", response.get_data(as_text=True)))
        return shown

    def test_every_example_household_looks_the_same_with_and_without_kept_reads(self):
        compared = 0
        for household in EXAMPLE_HOUSEHOLDS:
            with self.subTest(household=household):
                data = self.tmp / household
                load_example.load(household, data)
                report = startup.prepare(data, ROOT / "modules")
                app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
                app.config["PORT"] = 5199
                from dashboard.core import records
                conn = db.connect(data / "dashboard.db")
                try:
                    paths = page_paths(conn, records.build_registry(report.loaded))
                finally:
                    conn.close()
                kept = self.render(app, paths)
                with mock.patch.object(db, "keep_reads", lambda conn: None):
                    fresh = self.render(app, paths)
                self.assertEqual(sorted(kept), sorted(fresh))
                for path in kept:
                    self.assertEqual(kept[path], fresh[path], f"{household}: {path}")
                compared += len(kept)
        self.assertGreater(compared, 200)


class KeptReadTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.conn = db.connect(self.tmp / "t.db")
        self.addCleanup(self.conn.close)
        self.conn.execute("CREATE TABLE core__settings (key TEXT PRIMARY KEY, value TEXT, updated_at TEXT)")
        self.conn.execute("CREATE TABLE things (id INTEGER PRIMARY KEY, name TEXT)")
        self.conn.execute("INSERT INTO things (name) VALUES ('Example thing')")
        self.reads = []
        self.conn.set_trace_callback(self.reads.append)

    def test_a_connection_that_does_not_keep_reads_always_asks(self):
        for _ in range(3):
            self.assertEqual(db.row_by_id(self.conn, "things", 1)["name"], "Example thing")
        self.assertEqual(len(self.reads), 3)

    def test_a_kept_read_is_asked_once_until_forgotten(self):
        db.keep_reads(self.conn)
        self.addCleanup(db.forget_reads, self.conn)
        for _ in range(3):
            db.row_by_id(self.conn, "things", 1)
            db.kept_rows(self.conn, "SELECT * FROM things ORDER BY id")
        self.assertEqual(len(self.reads), 2)
        db.forget_reads(self.conn)
        db.row_by_id(self.conn, "things", 1)
        self.assertEqual(len(self.reads), 3)

    def test_a_change_through_the_connection_is_read_afresh(self):
        db.keep_reads(self.conn)
        self.addCleanup(db.forget_reads, self.conn)
        self.assertIsNone(settings.get(self.conn, "household.country"))
        settings.put(self.conn, "household.country", "Australia")
        self.assertEqual(settings.get(self.conn, "household.country"), "Australia")
        self.conn.execute("UPDATE things SET name = 'Renamed thing' WHERE id = 1")
        self.assertEqual(db.row_by_id(self.conn, "things", 1)["name"], "Renamed thing")

    def test_a_kept_setting_is_a_fresh_copy_each_time(self):
        settings.put(self.conn, "household.list", ["a"])
        db.keep_reads(self.conn)
        self.addCleanup(db.forget_reads, self.conn)
        settings.get(self.conn, "household.list").append("b")
        self.assertEqual(settings.get(self.conn, "household.list"), ["a"])

    def test_a_page_that_saves_is_not_kept_and_a_closed_page_is_forgotten(self):
        data = self.tmp / "home"
        load_example.load("taylor", data, today=date.today())
        app = create_app("t", lambda: None, startup.prepare(data, ROOT / "modules"), data_dir=data, session_key="k")
        app.config["PORT"] = 5199
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        before = len(db._kept_reads)
        seen = []
        real = db.keep_reads
        with mock.patch.object(db, "keep_reads", lambda conn: (seen.append(conn), real(conn))):
            client.get("/", base_url=BASE)
            client.post("/settings", base_url=BASE, data={"_csrf": app.config["CSRF_TOKEN"]})
        self.assertEqual(len(seen), 1)  # only the GET
        self.assertEqual(len(db._kept_reads), before)  # forgotten when the page closed its connection
