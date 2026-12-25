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
        db.set_store(cls.who["data"] / "dashboard.db", None)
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
