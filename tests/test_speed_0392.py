"""Tests for the 2.0 speed gate (decision 0392): the large household with sign-in, a group, lists with owners, shares, unlocked encryption, Standard or Advanced and Read keeps every page under its question ceiling, and a request does each piece of work once."""
import re
import shutil
import sqlite3
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from support import ROOT, TempDirTestCase, freeze_today
import load_example
import time_pages
from test_speed_large_household_0202 import TODAY, large_household
from dashboard.core import (db, detail_levels, encryption, encryption_store as store_, read_mode, records, settings,
                            startup, users, users_owners as owning, users_password as passwords,
                            users_shares as sharing, users_sign_in as sign_in)

PORT = 5392
BASE = f"http://127.0.0.1:{PORT}"
GOOD, OTHER, THIRD = "copper lantern river bench", "violet anchor maple crumb", "tidy walrus paper ladder"
SECONDS = 4.0  # a loose backstop, as in the other speed gates
MODULES = ("people", "pets", "stock", "documents", "home_layout")


def build(root: Path) -> dict:
    """The large household, then: Rosa (owner), Leo and Ines on, sign-in on, a group, Pets only Rosa's, Documents the
    group's, a share of Pets to Leo, encryption on and unlocked. Every key is a throwaway, every name invented."""
    data = root / "data"
    modules = root / "modules"
    for name in MODULES:
        shutil.copytree(ROOT / "modules" / name, modules / name)
    report = startup.prepare(data, modules)
    conn = db.connect(data / "dashboard.db")
    conn.execute("PRAGMA synchronous=OFF")
    registry = records.build_registry(report.loaded)
    household = large_household()
    household["setup"]["modules"] = list(MODULES)
    load_example.apply_setup(conn, registry, [m.name for m in report.loaded], household["setup"])
    load_example.load_records(conn, registry, household, TODAY)
    settings.put(conn, "household.country", "Australia")
    settings.put(conn, "setup.done", True)
    rosa = (users.ensure_owner(conn) or [u for u in users.listing(conn) if u["role"] == "owner"][0])["uid"]
    users.rename(conn, rosa, "Rosa Garcia")
    leo = users.add(conn, "Leo Garcia")["uid"]
    ines = users.add(conn, "Ines Garcia")["uid"]
    for uid, word in ((rosa, GOOD), (leo, OTHER), (ines, THIRD)):
        passwords.set_first(conn, uid, word, word)
    sign_in.turn_on(conn, data, rosa, GOOD)
    boss = owning.Viewer(rosa)
    group = owning.create_group(conn, boss, "Example Troop")["uid"]
    owning.add_member(conn, registry, boss, group, leo, GOOD)
    owning.set_owner(conn, registry, boss, "pets__pets", (owning.PERSON, rosa), GOOD)
    owning.set_owner(conn, registry, boss, "documents__documents", (owning.GROUP, group), GOOD)
    sharing.set_share(conn, registry, boss, "pets__pets", (owning.PERSON, leo), ["name"], GOOD)
    for uid in (rosa, leo):
        read_mode.choose(conn, uid, read_mode.READ)
    detail_levels.choose_level(conn, rosa, "advanced")
    detail_levels.choose_level(conn, leo, "standard")
    conn.commit()
    conn.close()
    made = store_.make_keys(GOOD)
    store_.turn_on(data, made)
    return {"rosa": rosa, "leo": leo, "ines": ines, "group": group, "data": data, "modules": modules}


class SignedInHousehold(TempDirTestCase):
    """Built once for the class; the pages are only read."""
    LEVEL_PATCHES = ()

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._patches = [mock.patch.object(encryption, "ROUNDS", 1000), mock.patch.object(passwords, "SCRYPT_N", 16),
                        mock.patch.object(passwords, "SCRYPT_P", 1)]
        for patch in cls._patches:
            patch.start()
        cls._keep = tempfile.TemporaryDirectory()
        cls.root = Path(cls._keep.name)
        cls.who = build(cls.root)
        real = db.connect
        try:
            cls.app, cls.client, cls.bucket = time_pages.client_for(cls.who["data"], cls.who["modules"])
            cls.browsers = {}
            for name in ("rosa", "leo"):
                browser = cls.app.test_client()
                browser.get("/?key=k", base_url=time_pages.BASE)
                answer = browser.post("/sign-in", base_url=time_pages.BASE, data={
                    "_csrf": cls.app.config["CSRF_TOKEN"], "person": cls.who[name], "password": GOOD if name == "rosa" else OTHER})
                assert answer.status_code == 302, answer.status_code
                cls.browsers[name] = browser
        finally:
            cls.counting, db.connect = staticmethod(db.connect), real

    @classmethod
    def tearDownClass(cls):
        path = cls.who["data"] / "dashboard.db"
        store = db.store_for(path)
        db.set_store(path, None)
        if store is not None:
            store.close()  # its memory copy of the records is a database connection too
        for patch in cls._patches:
            patch.stop()
        cls._keep.cleanup()
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        patcher = mock.patch.object(db, "connect", self.counting)
        patcher.start()
        self.addCleanup(patcher.stop)

    def open(self, who, path):
        self.bucket.clear()
        started = time.perf_counter()
        response = self.browsers[who].get(path, base_url=time_pages.BASE)
        seconds = time.perf_counter() - started
        return response, len(self.bucket), seconds

    # ----- the gate ------------------------------------------------------------------------------------------
    PAGES = [  # (label, path, ceiling for Rosa, ceiling for Leo): measured (decision 0392) plus 2
        ("Home", "/", 112, 97),  # and one for late orders, on this and the next (decision 0410)
        ("Needs attention", "/attention", 47, 60),
        ("Settings tiles", "/settings", 19, 37),
        ("Shared with me", "/shared-with-me", 41, 66),
        ("Review", "/review", 21, 39),
        ("Data health", "/settings/health", 67, 73),
        ("Analysis", "/analysis", 17, 34),
        ("Noticed in your records", "/analysis/noticed", 26, 41),
        ("Stock list", "/t/stock__items", 23, 41),  # three for the counts on the Stock views above it (0412)
        ("Stock list, last rows", "/t/stock__items/rows?offset=1950", 18, 36),
        ("Batches", "/t/stock__lots", 25, 43),
        ("People list", "/t/people__people", 18, 36),
        ("Groups", "/settings/groups", 46, 64),
        ("Sharing", "/settings/sharing", 19, 37),
        ("Encryption", "/settings/encryption", 20, 38),
    ]

    def test_every_page_stays_under_its_query_ceiling_and_opens_in_time_for_both_people(self):
        for label, path, rosa, leo in self.PAGES:
            for who, ceiling in (("rosa", rosa), ("leo", leo)):
                with self.subTest(page=label, who=who):
                    response, asked, seconds = self.open(who, path)
                    self.assertEqual(response.status_code, 200, path)
                    self.assertLessEqual(asked, ceiling, f"{label} for {who}: {asked} database questions")
                    self.assertLess(seconds, SECONDS, f"{label} for {who}: {seconds:.2f} s")

    # ----- the same pages, read ahead and read one by one ------------------------------------------------------
    def test_reading_ahead_shows_exactly_what_reading_one_by_one_showed(self):
        """What a page keeps for one request (0199, 0392) never changes what it shows, for the owner and for a member who
        may not see a list, in Read and with encryption unlocked."""
        stamp = re.compile(r"\d{1,2}(:|%3A)\d\d( ?[ap]m)?")
        paths = [path for _, path, _, _ in self.PAGES]
        for who in ("rosa", "leo"):
            ahead = {p: stamp.sub("TIME", self.open(who, p)[0].get_data(as_text=True)) for p in paths}
            with mock.patch.object(db, "keep_reads", lambda conn: None):
                for path in paths:
                    self.assertEqual(stamp.sub("TIME", self.open(who, path)[0].get_data(as_text=True)), ahead[path],
                                     f"{who} {path}")

    def test_a_member_never_sees_what_is_the_owners(self):
        self.assertIn("Example Pet 01", self.open("rosa", "/t/pets__pets")[0].get_data(as_text=True))
        self.assertEqual(self.open("leo", "/t/pets__pets")[0].status_code, 404)
        self.assertNotIn("Example Pet 01", self.open("leo", "/")[0].get_data(as_text=True))

    # ----- one piece of work once ------------------------------------------------------------------------------
    def test_a_second_visit_to_home_writes_nothing_to_the_encrypted_file(self):
        """Home keeps today's figures; the same figures twice must not seal and write the whole file again."""
        path = self.who["data"] / "dashboard.db"
        self.open("rosa", "/")
        first = encryption.read_head(path).nonce
        self.open("rosa", "/")
        self.open("leo", "/")
        self.assertEqual(encryption.read_head(path).nonce, first)

    def test_home_sorts_a_long_list_into_its_subjects_once(self):
        """2,000 Stock items are each asked about by Noticed in your records: that must not search every row for each."""
        self.open("rosa", "/")
        _, asked, seconds = self.open("rosa", "/")
        self.assertLess(seconds, 1.5)
        self.assertLessEqual(asked, 111)


class KeptFiguresTests(TempDirTestCase):
    def test_a_figure_kept_again_unchanged_is_not_written_again(self):
        from dashboard.core import outcomes
        report = startup.prepare(self.tmp / "data", self.tmp / "no-modules")
        conn = db.connect(self.tmp / "data" / "dashboard.db")
        self.addCleanup(conn.close)
        supply = mock.Mock(table="stock__items", days=4.5, target_days=3.0, household=None)
        day = date(2026, 11, 20)
        outcomes.keep_cover(conn, [supply], day)
        after_first = conn.total_changes
        outcomes.keep_cover(conn, [supply], day)
        self.assertEqual(conn.total_changes, after_first)
        supply.days = 4.0  # a new figure is still kept
        outcomes.keep_cover(conn, [supply], day)
        self.assertGreater(conn.total_changes, after_first)
        self.assertEqual(conn.execute("SELECT days FROM core__cover_kept").fetchone()[0], 4.0)
        outcomes.keep_looked_at(conn, {"stock": {"fit": 5, "looked_at": 3}}, day)
        kept = conn.total_changes
        outcomes.keep_looked_at(conn, {"stock": {"fit": 5, "looked_at": 3}}, day)
        self.assertEqual(conn.total_changes, kept)


class FilesTests(TempDirTestCase):
    def test_a_swap_is_tried_again_where_windows_holds_the_old_file(self):
        (self.tmp / "a").write_text("new", encoding="utf-8")
        (self.tmp / "b").write_text("old", encoding="utf-8")
        real, calls = db.os.replace, []

        def busy(source, target):
            calls.append(1)
            if len(calls) < 3:
                raise PermissionError("held by a scanner")
            return real(source, target)
        with mock.patch.object(db.os, "replace", busy), mock.patch.object(db.time, "sleep") as slept:
            db.replace_file(self.tmp / "a", self.tmp / "b")
        self.assertEqual((self.tmp / "b").read_text(encoding="utf-8"), "new")
        self.assertEqual((len(calls), slept.call_count), (3, 2))

    def test_a_swap_that_never_works_says_so(self):
        with mock.patch.object(db.os, "replace", side_effect=PermissionError("held")), mock.patch.object(db.time, "sleep"):
            with self.assertRaises(PermissionError):
                db.replace_file(self.tmp / "a", self.tmp / "b")

    def test_one_file_is_one_file_however_its_name_is_spelled_on_windows_and_mac(self):
        folder = self.tmp / "Garcia Fami\u0301lia"  # an accent written as two characters, as a Mac may hand it back
        same = self.tmp / "Garcia Fam\u00edlia"
        for system in ("win32", "darwin"):
            with mock.patch.object(db.sys, "platform", system):
                self.assertEqual(db._file_key(folder / "Dashboard.db"), db._file_key(same / "dashboard.db"), system)
        # On a Linux drive two spellings are two files. normcase is also set back to "leave it as it is", because on a real
        # Windows computer it would lower the letters whatever platform the test says.
        with mock.patch.object(db.sys, "platform", "linux"), mock.patch.object(db.os.path, "normcase", lambda text: text):
            self.assertNotEqual(db._file_key(same / "A.db"), db._file_key(same / "a.db"))

    def test_the_lock_file_and_data_file_open_in_a_folder_with_non_ascii_letters(self):
        folder = self.tmp / "Fam\u00edlia \u2013 \u6bcd"
        with db.connect(folder / "dashboard.db") as conn:
            conn.execute("CREATE TABLE t (x)")
        conn.close()
        from dashboard import launching
        with launching.only_one(folder) as got:
            self.assertTrue(got)
