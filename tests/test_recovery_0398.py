"""Tests for data safety and scale before 2.0 (decision 0398): a damaged, emptied, locked, read-only or full data file on start, on Save and exit, on backup and on restore says in plain words what happened and what to do and never loses the earlier good copy; a household of about 20,000 records stays quick (Home, a list, a filtered list, name search, export, backup, restore) and a filter gives the same rows as a plain reading of the list; very long, emoji, right-to-left, accented and quote or angle-bracket text comes through pages, exports and sheets unbroken; and dates around midnight, a clock change and another time zone give the same day to expiry, due and Go back by."""
import csv
import hashlib
import io
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from contextlib import closing
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from support import ROOT, TempDirTestCase, freeze_today
import load_example
from dashboard.core import backups, db, encryption, encryption_store as store_, records, restore, settings, startup, watch
from dashboard.errors import PlainError
from dashboard.web.app import create_app

PORT = 5398
BASE = f"http://127.0.0.1:{PORT}"
FORBIDDEN = re.compile(r"traceback|sqlite|sqlite3|errno|operationalerror|databaseerror", re.IGNORECASE)


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plain_words(case: unittest.TestCase, text: str, *, says: tuple = ()) -> None:
    """A message for a household: no traceback, no database program, and (when asked) the words that tell what to do."""
    case.assertFalse(FORBIDDEN.search(text), text)
    case.assertGreater(len(text), 30, text)
    for word in says:
        case.assertIn(word, text)


class SmithCase(TempDirTestCase):
    """The made-up Smith household with one good daily backup, in a data folder of its own."""

    _template = None  # the household is made once (about 5 seconds) and copied for each test

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if SmithCase._template is None:
            keep = tempfile.TemporaryDirectory()
            SmithCase._keep = keep
            SmithCase._template = Path(keep.name) / "data"
            load_example.load("smith", SmithCase._template, today=date(2026, 6, 1))
            startup.prepare(SmithCase._template)
            backups.daily(SmithCase._template, today=date(2026, 6, 1))

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        shutil.copytree(self._template, self.data)
        self.report = startup.prepare(self.data)
        self.good = self.data / "backups" / "daily-2026-06-01.db"
        self.file = self.data / "dashboard.db"

    def damage(self, kind: str) -> None:
        """Turn the data file into one of the ways a file is found after a stick is pulled or a disk fails."""
        whole = self.file.read_bytes()
        self.file.write_bytes({"zero": b"", "short": whole[:100], "half": whole[:len(whole) // 2],
                               "header": b"SQLite format 3\x00" + os.urandom(3000), "words": b"hello, I am not a database " * 90,
                               "encrypted_cut": db.ENCRYPTED + os.urandom(40)}[kind])

    def client(self, **changes):
        app = create_app("token", lambda: None, self.report, data_dir=self.data, session_key="key")
        app.config["PORT"] = PORT
        app.config.update(changes)
        browser = app.test_client()
        browser.get("/?key=key", base_url=BASE)
        return app, browser


class StartTests(SmithCase):
    """Opening a data folder whose file is not whole (decision 0398)."""

    def test_a_damaged_file_is_not_opened_and_the_page_says_where_the_newest_copy_is(self):
        before = sha(self.good)
        for kind in ("short", "half", "header", "words"):
            with self.subTest(kind=kind):
                shutil.copyfile(self.good, self.file)
                self.damage(kind)
                kept = sha(self.file)
                with self.assertRaises(db.DatabaseError) as caught:
                    startup.prepare(self.data)
                plain_words(self, str(caught.exception), says=("damaged", "daily-2026-06-01.db", "never delete"))
                self.assertEqual(sha(self.file), kept, "the damaged file is left exactly as it was")
                self.assertEqual(sha(self.good), before, "the good copy is never touched")

    def test_an_emptied_file_is_not_started_over_while_there_are_backups_to_use(self):
        self.damage("zero")
        with self.assertRaises(db.DatabaseError) as caught:
            startup.prepare(self.data)
        plain_words(self, str(caught.exception), says=("empty", "daily-2026-06-01.db"))
        self.assertEqual(self.file.stat().st_size, 0)

    def test_an_emptied_file_with_no_backups_is_a_new_household(self):
        folder = self.tmp / "fresh"
        folder.mkdir()
        (folder / "dashboard.db").write_bytes(b"")
        startup.prepare(folder)
        with closing(sqlite3.connect(folder / "dashboard.db")) as conn:
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_a_folder_where_the_file_belongs_is_named_and_left_alone(self):
        folder = self.tmp / "odd"
        (folder / "dashboard.db").mkdir(parents=True)
        with self.assertRaises(db.DatabaseError) as caught:
            startup.prepare(folder)
        plain_words(self, str(caught.exception), says=("folder", "dashboard.db"))
        self.assertTrue((folder / "dashboard.db").is_dir())

    def test_a_locked_file_a_read_only_folder_a_full_drive_and_a_drive_pulled_each_say_so(self):
        sets = {"locked": sqlite3.OperationalError("database is locked"),
                "read-only": sqlite3.OperationalError("attempt to write a readonly database"),
                "denied": PermissionError(13, "Permission denied"),
                "full": sqlite3.OperationalError("database or disk is full"),
                "no space": OSError(28, "No space left on device"),
                "pulled": sqlite3.OperationalError("disk I/O error"),
                "gone": sqlite3.OperationalError("unable to open database file"),
                "damaged": sqlite3.DatabaseError("database disk image is malformed")}
        words = {"locked": "in use", "read-only": "cannot be written", "denied": "cannot be written", "full": "full",
                 "no space": "full", "pulled": "plugged in", "gone": "plugged in", "damaged": "damaged"}
        before = sha(self.file)
        for name, error in sets.items():
            with self.subTest(name), mock.patch.object(startup.migrations, "migrate", side_effect=error):
                with self.assertRaises(PlainError) as caught:
                    startup.prepare(self.data)
                plain_words(self, str(caught.exception), says=(words[name],))
        self.assertEqual(sha(self.file), before)

    def test_a_real_lock_held_by_another_program_is_said_as_that(self):
        holder = sqlite3.connect(self.file, isolation_level=None)
        self.addCleanup(holder.close)
        holder.execute("BEGIN EXCLUSIVE")
        with mock.patch.object(db, "BUSY_TIMEOUT_MS", 50), self.assertRaises(PlainError) as caught:
            startup.prepare(self.data)
        plain_words(self, str(caught.exception), says=("another program",))

    def test_the_command_line_says_it_in_words_and_never_prints_a_traceback(self):
        self.damage("words")
        run = subprocess.run([sys.executable, "-m", "dashboard", "--data", str(self.data), "--no-browser", "--no-extra-backup"],
                             capture_output=True, text=True, timeout=60, env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
        self.assertEqual(run.returncode, 1)
        plain_words(self, run.stdout + run.stderr, says=("damaged", "daily-2026-06-01.db"))

    def test_a_plain_file_where_an_encrypted_one_is_expected_and_the_reverse_are_told_apart(self):
        with mock.patch.object(encryption, "ROUNDS", 1000):
            with self.assertRaises(encryption.EncryptionError) as caught:  # nothing is encrypted here
                store_.unlock(self.data, "copper lantern river bench", bytes(range(16)))
            plain_words(self, str(caught.exception), says=("not encrypted",))
            made = store_.make_keys("copper lantern river bench")
            store_.turn_on(self.data, made)
            self.addCleanup(self.close_store)
            self.assertTrue(store_.is_on(self.data))
            store = db.store_for(self.file)
            store.save(force=True)
            whole = self.file.read_bytes()
            self.assertTrue(whole.startswith(db.ENCRYPTED))
            store_.lock(self.data)
            for cut in (len(db.ENCRYPTED) + 7, len(whole) // 2, len(whole) - 1):
                self.file.write_bytes(whole[:cut])
                with self.assertRaises(encryption.EncryptionError) as caught:
                    store_.unlock(self.data, "copper lantern river bench", made.secret)
                plain_words(self, str(caught.exception), says=("damaged",))
                self.assertEqual(self.file.read_bytes(), whole[:cut])
            self.file.write_bytes(whole)  # whole again: it opens
            self.assertIsNotNone(store_.unlock(self.data, "copper lantern river bench", made.secret))

    def close_store(self):
        path = self.file
        store = db.store_for(path)
        db.set_store(path, None)
        if store is not None:
            store.close()


class KilledWriterTests(SmithCase):
    """A stick pulled in the middle of a write is a writer that stops at once: the file is the one from before."""

    def run_child(self, code: str) -> int:
        return subprocess.run([sys.executable, "-c", code], env={**os.environ, "PYTHONPATH": f"{ROOT / 'src'}"},
                              timeout=60).returncode

    def test_a_save_that_is_cut_off_leaves_the_records_as_they_were(self):
        with closing(sqlite3.connect(self.file)) as conn:
            before = conn.execute("SELECT COUNT(*) FROM people__people").fetchone()[0]
        code = (f"import os\nfrom dashboard.core import db\nconn = db.connect({str(self.file)!r})\nconn.execute('BEGIN IMMEDIATE')\n"
                "for i in range(50):\n    conn.execute(\"INSERT INTO people__people (name, lives_here, created_at, updated_at) "
                "VALUES ('Cut off ' || ?, 1, 'x', 'x')\", (i,))\nos._exit(9)\n")
        self.assertEqual(self.run_child(code), 9)
        startup.prepare(self.data)
        with closing(sqlite3.connect(self.file)) as conn:
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM people__people").fetchone()[0], before)

    def test_a_backup_that_is_cut_off_keeps_the_earlier_copy_and_leaves_no_copy_that_looks_whole(self):
        kept = sha(self.good)
        code = ("import os\nfrom datetime import date\nfrom dashboard.core import backups, db\n"
                "db.replace_file = lambda *a: os._exit(9)\n"
                f"backups.daily({str(self.data)!r}, today=date(2026, 6, 2))\n")
        self.assertEqual(self.run_child(code), 9)
        self.assertEqual(sha(self.good), kept)
        self.assertFalse((self.data / "backups" / "daily-2026-06-02.db").exists())
        found = restore.find({"data": self.data / "backups"})
        self.assertEqual([c.name for c in found], ["daily-2026-06-01.db"])  # the half-written file is not offered
        self.assertEqual(restore.check(found[0], restore.known_tracks(self.report.loaded), full=True).state, "ready")

    def test_a_save_of_encrypted_records_that_is_cut_off_leaves_the_file_from_before(self):
        with mock.patch.object(encryption, "ROUNDS", 1000):
            made = store_.make_keys("copper lantern river bench")
            store_.turn_on(self.data, made)
            self.addCleanup(self.close_store)
            db.store_for(self.file).save(force=True)
            whole = self.file.read_bytes()
            store_.lock(self.data)
        code = ("import os\nfrom dashboard.core import encryption, db\ndb.replace_file = lambda *a: os._exit(9)\n"
                f"lock, key = encryption.make_lock('x', bytes(16))\nencryption.write_whole(__import__('pathlib').Path({str(self.file)!r}), "
                "encryption.seal(lock, key, b'new'))\n")
        self.assertEqual(self.run_child(code), 9)
        self.assertEqual(self.file.read_bytes(), whole)  # the earlier file is whole; the new one never took its name
        with mock.patch.object(encryption, "ROUNDS", 1000):
            self.assertIsNotNone(store_.unlock(self.data, "copper lantern river bench", made.secret))

    close_store = StartTests.close_store


class BackupTests(SmithCase):
    """A backup that cannot be made keeps the earlier copies and tells the household."""

    def test_a_full_drive_during_a_backup_keeps_every_earlier_copy_and_is_said_on_home(self):
        kept = sha(self.good)
        with mock.patch.object(db, "keep_made_time", side_effect=OSError(28, "No space left on device")):
            with self.assertRaises(OSError):
                backups.daily(self.data, today=date(2026, 6, 2))
        self.assertEqual(sha(self.good), kept)
        self.assertEqual(sorted(p.name for p in (self.data / "backups").glob("*.db*") if p.name != "status.json"),
                         ["daily-2026-06-01.db"], "no half-made copy is left to be mistaken for a good one")
        report = backups.status(self.data)
        self.assertIn("full", report["main_failed"]["reason"])
        _, browser = self.client()
        page = browser.get("/", base_url=BASE).get_data(as_text=True)
        self.assertIn("The last backup could not be made (the disk is full)", page)
        plain_words(self, page.split("The last backup could not be made", 1)[1][:300])
        backups.daily(self.data, today=date(2026, 6, 3))  # space again: the note goes
        self.assertNotIn("main_failed", backups.status(self.data))
        self.assertNotIn("could not be made", browser.get("/", base_url=BASE).get_data(as_text=True))

    def test_a_read_only_folder_is_said_as_that(self):
        with mock.patch.object(db, "keep_made_time", side_effect=PermissionError(13, "denied")):
            with self.assertRaises(OSError):
                backups.on_close(self.data)
        self.assertIn("no permission", backups.status(self.data)["main_failed"]["reason"])

    def test_a_backup_of_a_damaged_data_file_is_refused_and_earlier_copies_stay(self):
        kept = sha(self.good)
        self.damage("half")
        with self.assertRaises(Exception):
            backups.daily(self.data, today=date(2026, 6, 2))
        self.assertEqual(sha(self.good), kept)
        self.assertFalse((self.data / "backups" / "daily-2026-06-02.db").exists())


class RestoreTests(SmithCase):
    """A restore of a copy that is not whole changes nothing and says so."""

    def test_every_kind_of_unusable_copy_is_refused_in_plain_words_and_the_records_stay(self):
        made = {"zero": b"", "short": self.good.read_bytes()[:100], "half": self.good.read_bytes()[:6000],
                "words": b"not a database " * 400, "header": b"SQLite format 3\x00" + os.urandom(3000),
                "encrypted_cut": db.ENCRYPTED + os.urandom(40)}
        before = sha(self.file)
        for name, raw in made.items():
            target = self.data / "backups" / f"daily-2026-07-{10 + list(made).index(name)}.db"
            target.write_bytes(raw)
            with self.subTest(name):
                copy = restore.get({"data": self.data / "backups"}, "data", target.name)
                copy = restore.check(copy, restore.known_tracks(self.report.loaded), full=True)
                self.assertNotIn(copy.state, ("ready", "update"))
                plain_words(self, copy.reason)
                with self.assertRaises(restore.RestoreError) as caught:
                    restore.restore(self.data, copy, self.report.loaded)
                plain_words(self, str(caught.exception), says=("Nothing was changed",))
        self.assertEqual(sha(self.file), before)
        self.assertEqual(sha(self.good), sha(self.data / "backups" / "daily-2026-06-01.db"))


class PagesTests(SmithCase):
    """What a page and Save and exit show when the drive fails under them."""

    def test_an_error_from_the_drive_on_any_page_is_said_in_words_with_what_to_do(self):
        _, browser = self.client()
        for error, word in ((sqlite3.DatabaseError("database disk image is malformed"), "damaged"),
                            (sqlite3.OperationalError("database or disk is full"), "full"),
                            (sqlite3.OperationalError("attempt to write a readonly database"), "cannot be written"),
                            (OSError(5, "Input/output error"), "plugged in")):
            with self.subTest(word), mock.patch.object(watch, "expiring", side_effect=error):
                response = browser.get("/", base_url=BASE)
                text = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 500)
                plain_words(self, text.split("<main>", 1)[1].split("</main>", 1)[0], says=(word,))
                self.assertNotIn("Something went wrong. Your data is safe.", text)

    def test_save_and_exit_does_not_say_saved_while_encrypted_records_are_not_on_the_drive(self):
        self_file = self.file

        class Unsaved:
            unsaved = True
            calls = 0

            def connect(self):  # the records themselves are read as ever
                conn = sqlite3.connect(self_file)
                conn.row_factory = sqlite3.Row
                return conn

            def save(self, force=False):
                Unsaved.calls += 1
                raise store_.NotSaved(store_.NOT_SAVED)

        stopped = []
        app = create_app("token", lambda: stopped.append(1), self.report, data_dir=self.data, session_key="key")
        app.config["PORT"] = PORT
        browser = app.test_client()
        browser.get("/?key=key", base_url=BASE)
        with mock.patch.object(db, "store_for", return_value=Unsaved()):
            page = browser.post("/api/shutdown", base_url=BASE, data={"token": "token"}).get_data(as_text=True)
            self.assertEqual(stopped, [])
            self.assertIn("still open, so nothing was lost", page)
            self.assertNotIn("Saved and closed", page)
            plain_words(self, page, says=("Close anyway",))
            self.assertEqual(Unsaved.calls, 1)
            browser.post("/api/shutdown", base_url=BASE, data={"token": "token", "anyway": "1"})
            self.assertEqual(stopped, [1])  # a household that cannot fix the drive can still close

    def test_save_and_exit_closes_at_once_when_everything_is_on_the_drive(self):
        stopped = []
        app = create_app("token", lambda: stopped.append(1), self.report, data_dir=self.data, session_key="key")
        app.config["PORT"] = PORT
        browser = app.test_client()
        page = browser.post("/api/shutdown", base_url=BASE, data={"token": "token"}).get_data(as_text=True)
        self.assertEqual(stopped, [1])
        self.assertIn("Saved and closed", page)


# ----- about 20,000 records over many lists ---------------------------------------------------------------------

MODULES = ("people", "pets", "stock", "documents", "home_inventory", "collections", "wine", "lent_out", "home_care")
TODAY = date(2026, 11, 20)
SECONDS = 4.0  # a loose backstop, as in the other speed gates: every page below took well under 1.5 s on a Linux laptop


def big_household(root: Path) -> dict:
    """An invented household of about 20,000 records over fourteen lists (made up: every name begins "Example"), made once
    for the class (about 20 seconds) and only read by the tests. Returns how many of each list were made."""
    data, modules = root / "data", root / "modules"
    for name in MODULES:
        shutil.copytree(ROOT / "modules" / name, modules / name)
    report = startup.prepare(data, modules)
    assert not report.module_problems, report.module_problems
    conn = db.connect(data / "dashboard.db")
    conn.execute("PRAGMA synchronous=OFF")  # a throwaway folder: speed matters more than a crash-proof save
    settings.put(conn, "setup.done", True)
    for name in MODULES:
        settings.set_module_enabled(conn, name, True)
    store = records.Records(conn, records.build_registry(report.loaded))
    made: dict[str, int] = {}

    def add(table: str, values: dict) -> int:
        made[table] = made.get(table, 0) + 1
        return store.create(table, values)

    day = lambda i, year="2025": f"{year}-{i % 12 + 1:02d}-{i % 27 + 1:02d}"  # noqa: E731
    people = [add("people__people", {"name": f"Example Person {i}"}) for i in range(40)]
    places = [add("stock__places", {"name": f"Example place {i:03d}"}) for i in range(100)]
    for i in range(5000):
        item = add("stock__items", {"name": f"Example supply {i:05d}", "category": ("pantry", "cleaning", "first_aid")[i % 3],
                                    "quantity": 10, "unit": "packs", "minimum": 2, "place": places[i % 100], "expires": day(i, "2027")})
        if i < 6000:
            add("stock__movements", {"item": item, "reason": "bought", "amount": 1, "happened_on": day(i)})
    for i in range(800):
        add("documents__documents", {"name": f"Example document {i:04d}", "kind": "other", "holder": people[i % 40], "renew_by": day(i, "2027")})
    for i in range(3000):
        add("home_inventory__belongings", {"name": f"Example thing {i:05d}", "room": places[i % 100], "quantity": 1 + i % 3,
                                          "make_model": f"Model {i % 50}"})
    shelves = [add("collections__collections", {"name": f"Example collection {i}", "kind": "books"}) for i in range(6)]
    for i in range(2500):
        add("collections__items", {"collection": shelves[i % 6], "name": f"Example book {i:05d}", "catalogue_number": str(i),
                                  "condition": "good", "status": "owned"})
    wines = [add("wine__wines", {"name": f"Example wine {i:03d}", "producer": "Example", "vintage": 2000 + i % 25}) for i in range(300)]
    for i in range(600):
        add("wine__bottles", {"wine": wines[i % 300], "quantity": 1 + i % 6, "bought_on": day(i)})
        add("wine__tastings", {"wine": wines[i % 300], "tasted_on": day(i), "notes": "Example note"})
    for i in range(500):
        add("lent_out__loans", {"name": f"Example loan {i:04d}", "borrower": people[i % 40], "lent_on": day(i), "due_back": day(i, "2027")})
    jobs = [add("home_care__jobs", {"name": f"Example job {i:03d}", "kind": "other", "last_done": "2026-01-01", "repeat_count": 2,
                                    "repeat_unit": "weeks", "next_due": "2026-01-15"}) for i in range(100)]
    for i in range(1500):
        add("home_care__work_done", {"job": jobs[i % 100], "done_on": day(i)})
    conn.close()
    return made


class BigHouseholdTests(TempDirTestCase):
    """About 20,000 records: Home, a list, filtering, finding by name, export, backup and a restore (decision 0398)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._keep = tempfile.TemporaryDirectory()
        cls.root = Path(cls._keep.name)
        cls.made = big_household(cls.root)
        cls.data, cls.modules = cls.root / "data", cls.root / "modules"
        cls.report = startup.prepare(cls.data, cls.modules)
        cls.app = create_app("t", lambda: None, cls.report, data_dir=cls.data, session_key="k")
        cls.app.config["PORT"] = PORT
        cls.app.config["TODAY"] = lambda: TODAY
        cls.browser = cls.app.test_client()
        cls.browser.get("/?key=k", base_url=BASE)

    @classmethod
    def tearDownClass(cls):
        cls._keep.cleanup()
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)

    def open(self, path: str, status: int = 200):
        started = time.perf_counter()
        response = self.browser.get(path, base_url=BASE)
        seconds = time.perf_counter() - started
        self.assertEqual(response.status_code, status, path)
        return response.get_data(as_text=True), seconds

    def sql(self, query: str, *args) -> list:
        with closing(sqlite3.connect(self.data / "dashboard.db")) as conn:
            return conn.execute(query, args).fetchall()

    def test_it_is_about_twenty_thousand_records_over_many_lists(self):
        self.assertGreaterEqual(sum(self.made.values()), 20000)
        self.assertGreaterEqual(len(self.made), 14)

    def test_home_a_list_and_the_attention_and_to_do_pages_open_in_time(self):
        for label, path in (("Home", "/"), ("Needs attention", "/attention"), ("Things to do", "/to-do"),
                            ("Stock list", "/t/stock__items"), ("Movements", "/t/stock__movements"),
                            ("Belongings", "/t/home_inventory__belongings"), ("Last rows", "/t/stock__items/rows?offset=4950"),
                            ("A sorted list", "/t/collections__items?sort=name&desc=1"), ("Export page", "/settings/export"),
                            ("Backups", "/settings/backups"), ("Data health", "/settings/health")):
            with self.subTest(label):
                page, seconds = self.open(path)
                self.assertLess(seconds, SECONDS, f"{label}: {seconds:.2f} s")
                self.assertNotIn("Something went wrong", page)

    def test_a_list_page_asks_a_handful_of_questions_however_long_the_list_is(self):
        asked = []
        real = db.connect

        def counting(path):
            conn = real(path)
            conn.set_trace_callback(asked.append)
            return conn

        with mock.patch.object(db, "connect", counting):
            self.open("/t/stock__movements")
        self.assertLessEqual(len(asked), 30, asked[:5])

    def expected_ids(self, table: str, where: str, *args) -> list[int]:
        return [r[0] for r in self.sql(f"SELECT id FROM {table} WHERE deleted_at IS NULL AND {where} ORDER BY id", *args)]

    def ids_on(self, page: str) -> list[int]:
        return [int(i) for i in re.findall(r'href="/t/[a-z_]+/(\d+)(?:\?[^"]*)?"', page)]

    def test_a_filter_gives_the_rows_a_plain_reading_gives_and_does_so_in_time(self):
        from urllib.parse import urlencode
        for table, query, where, args in (
                ("stock__items", {"fc1": "category", "fo1": "is", "fv1": "Pantry"}, "category = ?", ("pantry",)),
                ("stock__items", {"fc1": "name", "fo1": "contains", "fv1": "SUPPLY 004"}, "lower(name) LIKE ?", ("%supply 004%",)),
                ("stock__items", {"fc1": "quantity", "fo1": "after", "fv1": "9", "fc2": "category", "fo2": "not", "fv2": "pantry"},
                 "quantity > 9 AND category != ?", ("pantry",)),
                ("stock__movements", {"fc1": "item", "fo1": "contains", "fv1": "supply 0012"}, "item IN (SELECT id FROM stock__items WHERE lower(name) LIKE ?)", ("%supply 0012%",)),
                ("home_inventory__belongings", {"fc1": "make_model", "fo1": "is", "fv1": "model 7"}, "lower(make_model) = ?", ("model 7",)),
                ("lent_out__loans", {"fc1": "lent_on", "fo1": "before", "fv1": "2025-04-01"}, "lent_on < ?", ("2025-04-01",)),
                ("collections__items", {"fc1": "catalogue_number", "fo1": "empty"}, "catalogue_number IS NULL OR catalogue_number = ''", ())):
            with self.subTest(table=table, query=query):
                want = self.expected_ids(table, where, *args)
                page, seconds = self.open(f"/t/{table}?{urlencode(query)}")
                self.assertLess(seconds, SECONDS)
                total = self.sql(f"SELECT COUNT(*) FROM {table} WHERE deleted_at IS NULL")[0][0]
                self.assertIn(f"Showing {len(want)} of {total}</strong>", page)
                self.assertEqual(self.ids_on(page)[:50], want[:50])
                if len(want) > 50:  # the next page of results, by the address the page offers
                    more, _ = self.open(f"/t/{table}/rows?offset=50&{urlencode(query)}")
                    self.assertEqual(self.ids_on(more)[:50], want[50:100])

    def test_every_returns_every_row_in_order_as_the_old_page_by_page_read_did(self):
        store = records.Records(db.connect(self.data / "dashboard.db"), records.build_registry(self.report.loaded))
        self.addCleanup(store.conn.close)
        old = []
        while True:
            rows = store.page("stock__items", offset=len(old), limit=records.MAX_PAGE)
            old += rows
            if len(rows) < records.MAX_PAGE:
                break
        self.assertEqual(store.every("stock__items"), old)
        self.assertEqual(len(old), 5000)

    def test_finding_a_name_while_typing_is_quick(self):
        page, seconds = self.open("/t/stock__items/suggest?column=name&q=supply 04123")
        self.assertLess(seconds, 1.0)
        self.assertIn("Example supply 04123", page)

    def test_the_export_holds_every_record_and_the_backup_and_a_restore_bring_them_back(self):
        started = time.perf_counter()
        response = self.browser.post("/settings/export", base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"]})
        self.assertLess(time.perf_counter() - started, 15)
        archive = zipfile.ZipFile(io.BytesIO(response.data))
        for table in ("stock__items", "stock__movements", "home_inventory__belongings", "collections__items"):
            rows = list(csv.reader(io.StringIO(archive.read(f"{table}.csv").decode("utf-8-sig"))))
            self.assertEqual(len(rows) - 1, self.made[table], table)
        folder = self.tmp / "copy"
        shutil.copytree(self.data, folder)
        started = time.perf_counter()
        made = backups.daily(folder, today=TODAY)
        self.assertLess(time.perf_counter() - started, 10)
        size = made[0].stat().st_size
        self.assertLess(size, 40 * 1024 * 1024, "about 20,000 records kept under 40 MB a copy")
        before = self.sql("SELECT COUNT(*) FROM stock__items")[0][0]
        with closing(sqlite3.connect(folder / "dashboard.db")) as conn:
            conn.execute("DELETE FROM stock__items WHERE id % 2 = 0")
            conn.execute("PRAGMA foreign_keys=OFF")
            conn.commit()
        copy = restore.get({"data": folder / "backups"}, "data", made[0].name)
        loaded = startup.prepare(folder, self.modules).loaded
        started = time.perf_counter()
        restore.restore(folder, copy, loaded)
        self.assertLess(time.perf_counter() - started, 10)
        with closing(sqlite3.connect(folder / "dashboard.db")) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM stock__items").fetchone()[0], before)
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")


# ----- long, emoji, right-to-left, accented and quote or angle-bracket text -------------------------------------

TEXTS = {"quotes": "O'Brien \"Q\" <zzq a=1>&amp; & <b>", "long": ("Example long note " * 700).strip() + " END",
         "emoji": "Cat \U0001F408\u200d\u2b1b family \U0001F468\u200d\U0001F469\u200d\U0001F467 flag \U0001F1E6\U0001F1FA \u2714\ufe0f",
         "rtl": "\u05e9\u05dc\u05d5\u05dd \u05e2\u05d5\u05dc\u05dd \u0645\u0631\u062d\u0628\u0627 \u0628\u0627\u0644\u0639\u0627\u0644\u0645",
         "accents": "Zo\u00eb M\u00fcller-\u00c5str\u00f6m \u00d1and\u00fa \u00c7a e\u0301 (e + accent)",
         "address": "https://example.org/" + "a" * 200}  # one word with no break in it, such as a web address


class TagFinder(HTMLParser):
    """Finds a tag or an attribute that a person's text made, which would be broken markup (the text uses <zzq>)."""

    def __init__(self, page: str):
        super().__init__()
        self.found = []
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag == "zzq":
            self.found.append(tag)


class OddTextTests(TempDirTestCase):
    """Odd text in every text field of every list the household can switch on (decision 0398)."""
    MODULES = ("people", "pets", "stock", "documents", "home_inventory", "collections", "lent_out", "home_care", "wine", "garden")

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._keep = tempfile.TemporaryDirectory()
        root = Path(cls._keep.name)
        cls.data, cls.modules = root / "data", root / "modules"
        for name in cls.MODULES:
            shutil.copytree(ROOT / "modules" / name, cls.modules / name)
        cls.report = startup.prepare(cls.data, cls.modules)
        conn = db.connect(cls.data / "dashboard.db")
        settings.put(conn, "setup.done", True)
        for name in cls.MODULES:
            settings.set_module_enabled(conn, name, True)
        registry = records.build_registry(cls.report.loaded)
        store = records.Records(conn, registry)
        cls.made: dict[str, list] = {}
        from dashboard.core.schema import target_table
        for table, info in registry.items():
            for kind, text in TEXTS.items():
                values = {c.name: text for c in info.table.columns.values()
                          if c.type in ("text", "longtext") and not c.guard and not c.unseen}
                if not values:
                    continue
                for c in info.table.columns.values():  # what else the list needs before it will save
                    if c.required and c.name not in values:
                        if c.type == "choice":
                            values[c.name] = c.choices[0].key
                        elif c.type == "link":
                            found = conn.execute(f"SELECT id FROM {target_table(info.module.name, c)} WHERE deleted_at IS NULL LIMIT 1").fetchone()
                            if found:
                                values[c.name] = found[0]
                        elif c.type == "date":
                            values[c.name] = "2026-06-01"
                        elif c.type in ("integer", "decimal", "measure", "money"):
                            values[c.name] = 1
                try:
                    made = store.create(table, values)
                    cls.made.setdefault(table, []).append((made, kind, set(values)))
                except records.ValidationError:
                    continue  # a list that needs more than text (a refund needs a priced purchase): it has none of this
        conn.close()
        cls.app = create_app("t", lambda: None, cls.report, data_dir=cls.data, session_key="k")
        cls.app.config["PORT"] = PORT
        cls.browser = cls.app.test_client()
        cls.browser.get("/?key=k", base_url=BASE)

    @classmethod
    def tearDownClass(cls):
        cls._keep.cleanup()
        super().tearDownClass()

    def page(self, path: str) -> str:
        response = self.browser.get(path, base_url=BASE)
        self.assertLess(response.status_code, 500, path)
        return response.get_data(as_text=True)

    def test_a_good_spread_of_lists_was_filled(self):
        self.assertGreaterEqual(len(self.made), 20)

    def test_no_page_of_any_list_has_broken_markup_or_loses_the_words(self):
        looked = words = 0
        for table, rows in self.made.items():
            first, last = rows[0][0], rows[-1][0]
            for path in (f"/t/{table}", f"/t/{table}/rows?offset=0", f"/t/{table}/{first}", f"/t/{table}/{last}",
                         f"/t/{table}/{first}/edit", f"/t/{table}/new"):
                text = self.page(path)
                looked += 1
                with self.subTest(path):
                    self.assertEqual(TagFinder(text).found, [], "a person's text became markup")
                    self.assertNotIn("<zzq", text)
                    self.assertNotRegex(text, r"(?i)traceback|sqlite")
            response = self.browser.get(f"/t/{table}/{first}", base_url=BASE)
            kind = rows[0][1]
            shown = {"quotes": "&lt;zzq a=1&gt;", "emoji": TEXTS["emoji"], "rtl": TEXTS["rtl"], "accents": TEXTS["accents"]}
            record = response.get_data(as_text=True).replace("&#34;", '"')
            if response.status_code == 200 and kind in shown and shown[kind] in record:
                words += 1  # its words are on the page, whole and as words
        self.assertGreater(words, 10)
        self.assertGreater(looked, 100)

    def test_the_home_attention_and_other_pages_are_whole_with_odd_names_in_every_list(self):
        for path in ("/", "/attention", "/to-do", "/review", "/analysis", "/recent", "/shopping", "/settings/export",
                     "/sheet/stock/supplies", "/sheet/home_inventory/belongings", "/sheet/people/emergency"):
            text = self.page(path)
            self.assertEqual(TagFinder(text).found, [], path)
            self.assertNotIn("<zzq", text, path)

    def test_the_export_keeps_every_word_exactly_and_only_guards_a_cell_a_spreadsheet_would_run(self):
        response = self.browser.post("/settings/export", base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"]})
        archive = zipfile.ZipFile(io.BytesIO(response.data))
        kept = {name: list(csv.DictReader(io.StringIO(archive.read(name).decode("utf-8-sig")))) for name in archive.namelist()
                if name.endswith(".csv")}
        for table, rows in self.made.items():
            if f"{table}.csv" not in kept:  # a list whose part is switched off (the pet plans) is not in the export
                continue
            sheet = kept[f"{table}.csv"]
            self.assertGreaterEqual(len(sheet), len(rows), table)  # a list may also have rows the program made itself
            cells = {cell for row in sheet for cell in row.values()}
            for _, kind, _ in rows:
                self.assertIn(TEXTS[kind], cells, f"{table}: {kind} was changed or lost in the export")

    def test_a_very_long_word_wraps_and_a_name_in_another_script_reads_the_right_way_round(self):
        style = (ROOT / "src/dashboard/web/templates/_style.css").read_text(encoding="utf-8")
        self.assertRegex(style, r"main h1, main h2[^{]*\{ overflow-wrap: anywhere; \}")
        self.assertRegex(style, r"main td, main dd, main h1, input, textarea \{ unicode-bidi: plaintext; \}")


# ----- midnight, a clock change and another time zone -----------------------------------------------------------

DAYS = {"Pacific/Auckland": ("2027-04-04", "2027-09-26"), "America/Los_Angeles": ("2027-03-14", "2027-11-07"),
        "Australia/Lord_Howe": ("2027-04-04", "2027-10-03"), "Europe/London": ("2027-03-28", "2027-10-31"),
        "UTC": ("2027-03-14", "2027-12-31"), "Asia/Kolkata": ("2027-03-14", "2027-06-01")}


@unittest.skipUnless(hasattr(time, "tzset"), "only Mac and Linux let a program change the computer's zone for a test")
class MidnightTests(unittest.TestCase):
    """Expiry, due and Go back by use the computer's own calendar day: the day turns at the computer's midnight, in any zone,
    on the day a clock changes, and in half-hour and 13-hour zones (decision 0398). Time is moved by changing what the
    computer's clock says (TZ and the time), not by freezing a date."""
    MODULES = ("people", "stock", "person_visits", "home_care")

    @classmethod
    def setUpClass(cls):
        cls._keep = tempfile.TemporaryDirectory()
        root = Path(cls._keep.name)
        cls.data, cls.modules = root / "data", root / "modules"
        for name in cls.MODULES:
            shutil.copytree(ROOT / "modules" / name, cls.modules / name)
        cls.report = startup.prepare(cls.data, cls.modules)
        conn = db.connect(cls.data / "dashboard.db")
        settings.put(conn, "setup.done", True)
        settings.put(conn, "household.go_back_days", "7")
        for name in cls.MODULES:
            settings.set_module_enabled(conn, name, True)
        store = records.Records(conn, records.build_registry(cls.report.loaded))
        person = store.create("people__people", {"name": "Example Person"})
        cls.window = [date.fromisoformat(d) + timedelta(days=k) for d in
                      {d for pair in DAYS.values() for d in pair} for k in range(-3, 4)]
        cls.window = sorted(set(cls.window))
        for day in cls.window:  # one of each for every day that matters, named by its date
            store.create("stock__items", {"name": f"Example tin {day}", "category": "pantry", "quantity": 1, "unit": "tins",
                                          "expires": day.isoformat()})
            store.create("person_visits__visits", {"person": person, "day": "2026-01-01", "kind": "gp", "reason": "Example",
                                                   "follow_up": day.isoformat()})
        conn.close()
        cls.app = create_app("t", lambda: None, cls.report, data_dir=cls.data, session_key="k")
        cls.app.config["PORT"] = PORT
        cls.browser = cls.app.test_client()
        cls.browser.get("/?key=k", base_url=BASE)

    @classmethod
    def tearDownClass(cls):
        cls._keep.cleanup()

    def setUp(self):
        before = os.environ.get("TZ")
        self.addCleanup(lambda: (os.environ.__setitem__("TZ", before) if before is not None else os.environ.pop("TZ", None),
                                 time.tzset()))

    def at(self, zone: str, day: date, clock: str):
        """Make this computer's clock say `clock` on `day` in `zone`; returns the page's own idea of the day."""
        from zoneinfo import ZoneInfo
        os.environ["TZ"] = zone
        time.tzset()
        hour, minute, second = (int(n) for n in clock.split(":"))
        instant = datetime(day.year, day.month, day.day, hour, minute, second, tzinfo=ZoneInfo(zone)).timestamp()
        patcher = mock.patch("time.time", return_value=instant)
        patcher.start()
        self.addCleanup(patcher.stop)
        return date.today()

    def lines(self) -> dict[str, str]:
        text = self.browser.get("/attention", base_url=BASE).get_data(as_text=True)
        found = {}
        for match in re.finditer(r"Example tin (\d{4}-\d{2}-\d{2})[^<]*</a>: (expires today|expires [^(<]*\(in \d+ days?\)|expired [^(<]*\(\d+ days? ago\))", text):
            found[match.group(1)] = match.group(2)
        return found, text

    def expect(self, today: date, zone: str, clock: str):
        found, text = self.lines()
        for day in self.window:
            gap = (day - today).days
            if not -3 <= gap <= 3:
                continue
            line = found.get(day.isoformat(), "")
            with self.subTest(zone=zone, clock=clock, today=today, expires=day):
                words = "expires today" if gap == 0 else (f"(in {gap} day" if gap > 0 else f"({-gap} day")
                self.assertIn(words, line, f"{day}: {line!r}")
        soon = sum(1 for d in self.window if 0 <= (d - today).days <= 7)
        passed = sum(1 for d in self.window if (d - today).days < 0)
        self.assertIn(f"{soon} visit{'' if soon == 1 else 's'} to go back to soon", text, (zone, clock, today))
        self.assertIn(f"{passed} visits&#39; Go back by days have passed" if passed != 1 else "1 visit&#39;s Go back by day has passed", text)

    def test_the_day_turns_at_the_computers_midnight_in_every_zone_and_on_the_days_a_clock_changes(self):
        for zone, changes in DAYS.items():
            for text in changes:
                day = date.fromisoformat(text)
                for clock in ("00:00:30", "05:30:00", "12:00:00", "23:59:30"):
                    with self.subTest(zone=zone, day=day, clock=clock):
                        today = self.at(zone, day, clock)
                        self.assertEqual(today, day, "the computer's own day")
                        self.expect(today, zone, clock)
                        mock.patch.stopall()

    def test_one_minute_apart_across_midnight_is_one_day_apart_on_every_page(self):
        for zone in ("Pacific/Auckland", "America/Los_Angeles", "Australia/Lord_Howe"):
            eve = self.at(zone, date(2027, 3, 14), "23:59:30")
            before = self.lines()[0]
            mock.patch.stopall()
            morning = self.at(zone, date(2027, 3, 15), "00:00:30")
            after = self.lines()[0]
            mock.patch.stopall()
            self.assertEqual((morning - eve).days, 1)
            self.assertIn("expires today", after["2027-03-15"])
            self.assertIn("(in 1 day)", before["2027-03-15"])
            self.assertIn("(1 day ago)", after["2027-03-14"])

    def test_a_date_is_a_calendar_day_not_a_moment_so_a_change_of_zone_never_moves_what_was_saved(self):
        for zone in ("Pacific/Auckland", "America/Los_Angeles"):
            self.at(zone, date(2027, 3, 10), "12:00:00")
            with closing(sqlite3.connect(self.data / "dashboard.db")) as conn:
                saved = conn.execute("SELECT expires FROM stock__items WHERE name = 'Example tin 2027-03-14'").fetchone()[0]
            self.assertEqual(saved, "2027-03-14")
            mock.patch.stopall()


if __name__ == "__main__":
    unittest.main()
