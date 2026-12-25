"""Tests for sync between two real programs (decision 0390): two copies of Dashboard Plus, each its own process, data folder and port, joined over the real encrypted door with the one-use code and driven through their pages only."""
import http.client
import json
import os
import random
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock
from urllib.parse import quote, urlencode

from support import ROOT
from test_sync_0381 import SyncTestCase
from test_tls_0377 import free_port
from dashboard.core import db, sync_exchange as exchange, sync_merge as merging, tls, tls_devices

WORDS = "correct horse battery staple"  # everybody's password here; every household in this file is invented
# What the child runs: the program as it is, except that a test computer has no home network, so this computer's own
# address stands in for one, and passwords are checked quickly. `clock` moves that computer's clock, in days.
CHILD = """
import sys
from datetime import timedelta
from dashboard.core import tls, users_password
from dashboard.core import tls_devices
clock, stop_at, tls_devices.FIRST_PORT = float(sys.argv.pop(1)), sys.argv.pop(1), int(sys.argv.pop(1))
tls.home_addresses = lambda: ["127.0.0.1"]
users_password.SCRYPT_N, users_password.SCRYPT_P = 16, 1
real = tls.now
tls.now = lambda: real() + timedelta(days=clock)
if stop_at:
    import os
    from dashboard.core import sync_exchange, sync_merge
    if stop_at == "saving":  # the power goes in the middle of saving what came in
        save = sync_merge.write_choices
        sync_merge.write_choices = lambda *a, **k: os._exit(9)
    else:  # or just after the main computer answered this question
        ask = sync_exchange._ask
        def _ask(address, port, certificate, path, *more):
            answer = ask(address, port, certificate, path, *more)
            return os._exit(9) if path.endswith(stop_at) else answer
        sync_exchange._ask = _ask
from dashboard.__main__ import main
sys.exit(main(sys.argv[1:]))
"""


class Forms(HTMLParser):
    """The forms of a page, as [{action, fields: [(name, value)]}], with what the page filled in already."""

    def __init__(self, page):
        super().__init__()
        self.found, self._select = [], None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self.found.append({"action": a.get("action", ""), "method": a.get("method", "get"), "fields": []})
        elif not self.found:
            return
        elif tag == "input" and a.get("name") and (a.get("type") not in ("checkbox", "radio", "submit") or "checked" in a):
            self.found[-1]["fields"].append((a["name"], a.get("value") or ""))
        elif tag == "textarea" and a.get("name"):
            self.found[-1]["fields"].append((a["name"], ""))
        elif tag == "select":
            self._select = a.get("name")
        elif tag == "option" and self._select and "selected" in a:
            self.found[-1]["fields"].append((self._select, a.get("value") or ""))

    def handle_endtag(self, tag):
        if tag == "select":
            self._select = None


class Computer:
    """One computer: a folder with its own records, the program running on it, and one browser."""

    first_port = 8443

    def __init__(self, folder: Path, modules: Path):
        self.data, self.modules, self.program, self.cookies = folder / "data", modules, None, {}
        folder.mkdir(parents=True)
        self.output = folder / "output.txt"

    def command(self, clock, stop_at):
        return [sys.executable, "-c", CHILD, str(clock), stop_at, str(self.first_port)]

    def start(self, clock=0, stop_at=""):
        with open(self.output, "ab") as output:
            self.program = subprocess.Popen(
                [*self.command(clock, stop_at), "--data", str(self.data), "--modules", str(self.modules), "--no-browser",
                 "--no-extra-backup"], stdout=output, stderr=output,
                env={**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"})
        state, end = self.data / "run" / "dashboard.json", time.monotonic() + 60
        while time.monotonic() < end and self.program.poll() is None:
            try:
                found = json.loads(state.read_text(encoding="utf-8"))
                if found["pid"] == self.program.pid:
                    self.port, self.session = found["port"], found["session"]
                    self.cookies = {}
                    self.get(f"/?key={self.session}")
                    return self
            except (OSError, ValueError):
                pass
            time.sleep(.05)
        raise AssertionError("The program did not start: " + self.output.read_text(encoding="utf-8"))

    def kill(self):
        """The plug is pulled: nothing is closed or saved on the way."""
        if self.program is not None and self.program.poll() is None:
            self.program.kill()
        if self.program is not None:
            self.program.wait(20)

    def close(self):
        """Save and exit, as the button does it."""
        self.press("/close", "/api/shutdown")
        self.program.wait(30)

    # ----- the browser -----

    def connection(self):
        return http.client.HTTPConnection("127.0.0.1", self.port, timeout=130)

    def ask(self, method, path, fields=()):
        """One request and what it leads to: (status of the last page, its text)."""
        for _ in range(6):
            connection = self.connection()
            body = urlencode(list(fields)) if method == "POST" else None
            headers = {"Cookie": "; ".join(f"{k}={v}" for k, v in self.cookies.items())}
            if body is not None:
                headers |= {"Content-Type": "application/x-www-form-urlencoded", "Origin": f"http://127.0.0.1:{self.port}"}
            try:
                connection.request(method, path, body, headers)
                reply = connection.getresponse()
                page = reply.read().decode("utf-8", "replace")
            finally:
                connection.close()
            for line in reply.headers.get_all("Set-Cookie") or []:
                name, _, value = line.split(";", 1)[0].partition("=")
                self.cookies[name] = value
            if reply.status not in (302, 303):
                return reply.status, page
            method, path, fields = "GET", reply.headers["Location"], ()
        raise AssertionError(f"{path} leads round and round")

    def get(self, path):
        status, page = self.ask("GET", path)
        if status != 200:
            raise AssertionError(f"{path}: {status} {words(page)[:500]}")
        return page

    def press(self, page_path, action, page=None, expect=200, **typed):
        """Fill in the form that goes to `action` on a page, as it is shown there, and send it."""
        page = page if page is not None else self.get(page_path)
        form = next((f for f in Forms(page).found if f["action"] == action), None)
        if form is None:
            raise AssertionError(f"{page_path} has no form to {action}: {words(page)[:1500]}")
        fields = [f for f in form["fields"] if f[0] not in typed]
        fields += [(name, one) for name, given in typed.items() for one in (given if isinstance(given, list) else [given])]
        status, answer = self.ask("POST", action or page_path, fields)
        if status != expect:
            raise AssertionError(f"{action}: {status} {words(answer)[:1500]}")
        return answer

    # ----- what a household does -----

    def set_up(self, *names, me, modules=("people", "stock", "pets")):
        """The first-run questions, the people who use it, their passwords, and Sign-in on: each on its own page."""
        self.press("/setup", "", self.get("/setup").replace('action="/settings/read-edit"', ""), modules=list(modules),
                   country="Australia", **{f"name_{n}": name for n, name in enumerate(names, 1)})
        self.set_up_people(*names, me=me)

    def set_up_people(self, *names, me):
        for number, name in enumerate(names):
            if number:
                self.press("/settings/who-uses", "/settings/who-uses/add", name=name)
            else:
                page = self.get("/settings/who-uses")
                self.press("", re.search(r'action="(/settings/who-uses/[^"/]+/rename)"', page).group(1), page, name=name)
        self.uid = {}
        for name in names:
            uid = self.read("SELECT uid FROM core__users WHERE name = ?", name)[0]["uid"]
            self.uid[name] = uid
            self.press("/settings/password", f"/settings/password/{uid}/set", password=WORDS, again=WORDS, expect=201)
        self.press("/settings/sign-in", "/settings/sign-in/on", by=self.uid[names[0]], password=WORDS)
        self.sign_in(me)

    def sign_in(self, name):
        self.me = name
        self.ask("GET", "/sign-out")
        self.press("/sign-in", "/sign-in", person=self.uid[name], password=WORDS)

    def share_everything(self, keep=()):
        """Answer the share-or-keep question of every list, one after another, on its page."""
        for _ in range(200):
            page = self.get("/settings/sharing")
            asked = sorted(set(re.findall(r'name="answer" value="([a-z_]+):local"', page)))
            if not asked:
                return
            token = re.search(r'name="_csrf" value="([^"]+)"', page).group(1)
            choice = "local" if asked[0] in keep else "shared"
            status, answer = self.ask("POST", "/settings/sharing/answer", [("_csrf", token), ("answer", f"{asked[0]}:{choice}")])
            if 'action="/settings/sharing/confirm"' in answer:
                form = next(f for f in Forms(answer).found if f["action"] == "/settings/sharing/confirm")
                status, answer = self.ask("POST", form["action"], [f for f in form["fields"] if f[0] != "confirm"] + [("confirm", "yes")])
            if status != 200:
                raise AssertionError(words(answer)[:800])
        raise AssertionError("Some lists are still not answered")

    def add(self, table, **typed):
        self.press(f"/t/{table}/new", f"/t/{table}/new", **typed)
        return self.read(f"SELECT MAX(id) AS id FROM {table}")[0]["id"]

    def change(self, table, record_id, **typed):
        self.press(f"/t/{table}/{record_id}?mode=edit", f"/t/{table}/{record_id}", **typed)

    def delete(self, table, record_id):
        token = re.search(r'name="_csrf" value="([^"]+)"', self.get(f"/t/{table}/{record_id}")).group(1)
        status, page = self.ask("POST", f"/t/{table}/{record_id}/delete", [("_csrf", token), ("confirm", "yes")])
        if status != 200:
            raise AssertionError(words(page)[:800])

    def pair_with(self, main, person, name="Study laptop"):
        """Join the main computer with its one-use code, the way the two Sync pages say it."""
        code = main.code(person, name)
        address = re.search(r"address ([0-9.]+:[0-9]+)", code["words"]).group(1)
        return words(self.press("/settings/sync", "/settings/sync/join", address=address, code=code["code"], agree="yes", password=WORDS))

    def code(self, person, name="Study laptop"):
        page = self.press("/settings/sync", "/settings/sync/code", name=name, person=self.uid[person], agree="yes",
                          password=WORDS, expect=201)
        return {"code": re.search(r"<code>([A-Z2-9]{4}(?:-[A-Z2-9]{4}){5})</code>", page).group(1), "words": words(page)}

    def sync(self, expect=200):
        return words(self.press("/settings/sync", "/settings/sync/now", expect=expect))

    # ----- looking at the records from outside -----

    def read(self, sql, *values):
        conn = sqlite3.connect(f"file:{quote(str(self.data / 'dashboard.db').replace(os.sep, '/'))}?mode=ro", uri=True, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            return conn.execute(sql, values).fetchall()
        finally:
            conn.close()

    def rows(self, table, column="name"):
        return sorted(r[0] for r in self.read(f"SELECT {column} FROM {table} WHERE deleted_at IS NULL"))

    def one(self, table, name):
        return dict(self.read(f"SELECT * FROM {table} WHERE name = ? ORDER BY id", name)[0])


def words(page) -> str:
    """What a person reads in a page's own part."""
    main = page.split("<main", 1)[-1].split("</main>", 1)[0]
    return re.sub(r"\s+", " ", re.sub(r"<(style|script)\b.*?</\1>|<[^>]+>", " ", main, flags=re.S)).strip()


ROSA, LEO = "Rosa Garcia", "Leo Garcia"
PAIR = {}  # two computers joined and synced once, made by the first test that needs them and copied by each


def setUpModule():
    PAIR["folder"] = tempfile.TemporaryDirectory()


def tearDownModule():
    PAIR["folder"].cleanup()
    PAIR.clear()


def make_pair() -> None:
    """The whole way there, as a household goes: the first-run questions, two people, Sign-in, Other devices at home,
    Sync, every list answered, the one-use code and the first sync. The study laptop is Leo's."""
    base = Path(PAIR["folder"].name)
    modules, Computer.first_port = base / "modules", free_port()
    for name in ("people", "stock", "pets", "wins"):
        shutil.copytree(ROOT / "modules" / name, modules / name)
    desk, laptop = Computer(base / "desk", modules), Computer(base / "laptop", modules)
    try:
        desk.start().set_up(ROSA, LEO, me=ROSA, modules=["people", "stock", "pets", "wins"])
        laptop.start().set_up(LEO, ROSA, me=LEO, modules=["people", "stock", "pets", "wins"])
        desk.share_everything()
        laptop.share_everything()
        desk.press("/settings/devices", "/settings/devices/on", by=desk.uid[ROSA], password=WORDS)
        for computer in (desk, laptop):
            computer.press("/settings/sync", "/settings/sync/on", password=WORDS)
        desk.add("stock__places", name="Pantry shelf")
        desk.add("stock__items", name="Rice", category="Pantry", quantity="10", unit="kg")
        laptop.add("pets__pets", name="Biscuit", species="dog", breed="Kelpie")
        PAIR["joined"] = laptop.pair_with(desk, LEO)
        PAIR["first"] = laptop.sync()
        PAIR.update(uid=(desk.uid, laptop.uid), modules=modules, base=base)
        for computer in (desk, laptop):
            computer.close()
    finally:
        for computer in (desk, laptop):
            computer.kill()


class TwoProgramsTests(unittest.TestCase):
    def setUp(self):
        if "uid" not in PAIR:
            make_pair()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for number, name in enumerate(("desk", "laptop")):
            computer = Computer(Path(folder.name) / name, PAIR["modules"])
            shutil.copytree(PAIR["base"] / name / "data", computer.data)
            computer.uid, computer.name = PAIR["uid"][number], name
            setattr(self, name, computer)
            self.addCleanup(computer.kill)

    def open(self, *computers, **how):
        for computer in computers or (self.desk, self.laptop):
            computer.start(**how).sign_in(ROSA if computer is self.desk else LEO)

    def both(self, look):
        return [look(self.desk), look(self.laptop)]

    def breeds(self):
        return self.both(lambda c: c.one("pets__pets", "Biscuit")["breed"])

    def breed(self, computer, breed):
        computer.change("pets__pets", computer.one("pets__pets", "Biscuit")["id"], breed=breed)

    def choose(self, computer, which, title):
        """Press a choice on Review, for the row with this title."""
        page = computer.get("/review")
        row = next(r for r in page.split("data-sync-choice")[1:] if title in r)
        action = re.search(rf'action="(/review/computers/[0-9]+/{which})"', row).group(1)
        return words(computer.press("/review", action, page))

    def test_joined_with_the_code_and_everyday_changes_choices_and_stock(self):
        self.assertIn("Connected. Press Sync now", PAIR["joined"])
        self.assertIn("The last sync finished.", PAIR["first"])
        self.open()
        desk, laptop = self.desk, self.laptop
        self.assertEqual(self.both(lambda c: (c.rows("stock__items"), c.rows("pets__pets"), c.rows("stock__places"))),
                         [(["Rice"], ["Biscuit"], ["Pantry shelf"])] * 2)
        # What nobody argues about: deleted on either one, and stock used on both.
        pepper = desk.add("pets__pets", name="Pepper", species="dog")
        desk.add("pets__pets", name="Olive", species="cat")
        desk.add("pets__pets", name="Quince", species="cat")
        laptop.sync()
        desk.delete("pets__pets", pepper)
        laptop.delete("pets__pets", laptop.one("pets__pets", "Olive")["id"])
        for computer, amount in ((desk, "2"), (laptop, "3")):
            computer.add("stock__movements", item=computer.one("stock__items", "Rice")["id"], reason="used", amount=amount,
                         lot=computer.read("SELECT id FROM stock__lots")[0]["id"], happened_on="2026-12-01")
        # And what somebody has to choose: one detail changed on both, one record deleted on one and changed on the other.
        self.breed(desk, "Border collie")
        self.breed(laptop, "Mixed")
        desk.delete("pets__pets", desk.one("pets__pets", "Quince")["id"])
        laptop.change("pets__pets", laptop.one("pets__pets", "Quince")["id"], breed="Burmese")
        self.assertIn("2 need a choice on Review", laptop.sync())
        self.assertEqual(self.both(lambda c: (c.one("stock__items", "Rice")["quantity"], c.rows("stock__movements", "amount"))),
                         [(5, [2, 3])] * 2)
        self.assertEqual(self.both(lambda c: c.rows("pets__pets")), [["Biscuit"], ["Biscuit", "Quince"]])
        for computer, mine, theirs in ((desk, "Border collie", "Mixed"), (laptop, "Mixed", "Border collie")):
            review = words(computer.get("/review"))
            self.assertIn("Needs a choice · 2", review)
            self.assertRegex(review, f"Breed is different on the two computers. .*This computer has {mine} .* has {theirs} "
                                     ".*Keep this computer.*Keep the other computer")
        self.assertRegex(words(desk.get("/review")), "This computer: deleted .*: still there")
        self.choose(laptop, "mine", "Biscuit")
        self.assertIn("What you chose on Review goes with the next sync.", words(laptop.get("/settings/sync")))
        self.choose(desk, "theirs", "Quince")
        self.assertNotIn("choice on Review", laptop.sync())
        self.assertEqual(self.breeds(), ["Mixed", "Mixed"])
        self.assertEqual(self.both(lambda c: c.rows("pets__pets")), [["Biscuit", "Quince"]] * 2)
        self.assertEqual(self.both(lambda c: c.read("SELECT COUNT(*) FROM core__sync_choices")[0][0]), [0, 0])

    def test_the_plug_pulled_at_any_moment_loses_and_doubles_nothing(self):
        self.open(self.desk)
        for moment in ("exchange", "saving", "confirm"):
            with self.subTest(moment=moment):
                self.open(self.laptop, stop_at=moment)
                self.desk.add("pets__pets", name=f"Desk {moment}", species="dog")
                self.laptop.add("pets__pets", name=f"Laptop {moment}", species="cat")
                self.breed(self.laptop, moment)
                with self.assertRaises((OSError, http.client.HTTPException)):
                    self.laptop.sync()
                self.assertEqual(self.laptop.program.wait(20), 9)
                self.open(self.laptop)
                self.assertIn("was stopped before it finished", words(self.laptop.get("/settings/sync")))
                told = words(self.desk.get("/settings/sync"))
                (self.assertNotIn if moment == "confirm" else self.assertIn)("was stopped before it finished", told)
                self.breed(self.laptop, f"after {moment}")  # changed again before the next try: still the newer one
                self.assertIn("The last sync finished.", self.laptop.sync())
                desk, laptop = self.both(lambda c: c.rows("pets__pets"))
                self.assertEqual(desk, laptop)
                self.assertEqual(len(desk), len(set(desk)))
                self.assertIn(f"Desk {moment}", desk)
                self.assertIn(f"Laptop {moment}", desk)
                self.assertEqual(self.breeds(), [f"after {moment}"] * 2)
                self.laptop.kill()

    def test_a_main_computer_that_is_off_or_has_the_wrong_date_is_said_plainly(self):
        self.open(self.laptop)
        self.laptop.add("pets__pets", name="Pepper", species="dog")
        off = self.laptop.sync(expect=409)
        self.assertIn("Could not reach", off)
        self.assertIn("Nothing is lost", off)
        self.open(self.desk, clock=-400)
        wrong = self.laptop.sync(expect=409)
        self.assertIn("The date or time looks wrong", wrong)
        self.assertNotIn("join again", wrong)
        self.assertEqual(self.desk.rows("pets__pets"), ["Biscuit"])
        self.desk.kill()
        self.open(self.desk, clock=.5)  # half a day out is nobody's problem
        self.assertIn("The last sync finished.", self.laptop.sync())
        self.assertEqual(self.desk.rows("pets__pets"), ["Biscuit", "Pepper"])

    def test_a_backup_or_a_whole_folder_put_back_asks_instead_of_winning(self):
        for way in ("backup", "folder"):
            with self.subTest(way=way):
                self.laptop.kill()
                kept = self.laptop.data.with_name(f"kept-{way}")
                shutil.copytree(self.laptop.data, kept)
                self.open(*([self.laptop] if self.desk.program else []))
                before = self.laptop.one("pets__pets", "Biscuit")["breed"]
                self.breed(self.laptop, f"New {way}")
                self.laptop.sync()
                if way == "backup":
                    page = self.laptop.get("/settings/backups")
                    copy = re.findall(r'href="(/settings/backups/data/close-[^"]+)"', page)[-1]
                    self.assertIn("Backup restored", words(self.laptop.press(copy, copy + "/restore")))
                    self.laptop.sign_in(LEO)
                else:  # by hand, the way no program can see
                    self.laptop.close()
                    shutil.rmtree(self.laptop.data)
                    shutil.copytree(kept, self.laptop.data)
                    self.open(self.laptop)
                self.assertIn("1 needs a choice on Review", self.laptop.sync())
                self.assertEqual(self.breeds(), [f"New {way}", before])
                self.choose(self.laptop, "theirs", "Biscuit")
                self.laptop.sync()
                self.assertEqual(self.breeds(), [f"New {way}"] * 2)

    def test_another_persons_list_and_a_groups_list_never_reach_the_laptop(self):
        self.open()
        for table, name, owner in (("pets__pets", "Secret parrot", "person"), ("wins__wins", "Secret medal", "group")):
            if owner == "group":
                self.desk.press("/settings/groups", "/settings/groups", name="Secret club")
            page = self.desk.get(f"/settings/lists/{table}")
            whose = f"person:{self.desk.uid[ROSA]}" if owner == "person" else re.search(r'"(group:[0-9a-f-]{36})"', page).group(1)
            self.desk.press("", f"/settings/lists/{table}", page, owner=whose, password=WORDS)
            fields = {"name": name, "species": "bird"} if table == "pets__pets" else {"kind": "other", "what": name, "happened_on": "2026-12-01"}
            self.desk.add(table, **fields)
        self.desk.add("stock__places", name="Garage")
        self.laptop.sync()
        self.assertEqual(self.laptop.rows("stock__places"), ["Garage", "Pantry shelf"])
        self.laptop.close()
        for path in self.laptop.data.rglob("*"):
            if path.is_file():
                self.assertNotIn(b"Secret", path.read_bytes(), path)

    def test_encrypted_on_both_or_nothing_is_sent(self):
        self.open()
        self.encrypt(self.desk, ROSA)
        self.assertIn("Encrypt both, or neither", self.laptop.sync(expect=409))
        self.encrypt(self.laptop, LEO)
        self.desk.press("/t/pets__pets/new", "/t/pets__pets/new", name="Zebedee", species="dog")
        self.assertIn("The last sync finished.", self.laptop.sync())
        self.assertIn("Zebedee", self.laptop.get("/t/pets__pets"))
        for computer in (self.desk, self.laptop):
            for path in computer.data.rglob("*"):
                self.assertFalse(path.is_file() and b"Zebedee" in path.read_bytes(), path)
        self.desk.kill()
        self.desk.start()  # its records are locked again, so its door is shut
        self.assertIn("open and not locked there", self.laptop.sync(expect=409))

    def encrypt(self, computer, me):
        kit = computer.press("/settings/encryption", "/settings/encryption/start", understand="yes", password=WORDS, again=WORDS,
                             by=computer.uid[me], owner_password=WORDS, expect=201)
        secret = re.search(r">\s*((?:[A-Z0-9]+-)+[A-Z0-9]+)\s*<", kit).group(1).replace("-", "")
        computer.press("", "/settings/encryption/on", kit, last=secret[-5:], kept="yes")


class WhatCanGoWrongTests(SyncTestCase):
    """In one process, where a drive can be made full and a limit small."""

    PARTS = ("people", "pets")

    def stopped(self, why):
        with self.assertRaises(exchange.SyncStopped) as caught:
            self.sync()
        self.assertEqual(caught.exception.why, why)
        return words(self.laptop.get("/settings/sync"))

    def test_more_than_one_sync_can_carry_changes_nothing_on_either_computer(self):
        self.connected()
        for home, name in ((self.desk, "Pepper"), (self.laptop, "Olive")):
            home.store.create("pets__pets", {"name": name, "species": "dog"})
        for home in (self.desk, self.laptop):  # too much to send, or too much to answer
            with self.subTest(large=home is self.desk and "answer" or "question"):
                notes = "".join(random.Random(1).choices("abcdefghijklmnopqrstuvwxyz0123456789", k=9000))
                home.store.create("pets__pets", {"name": "Long notes", "species": "dog", "notes": notes})
                with mock.patch.object(exchange, "MOST_SENT", 5000):
                    self.assertIn("16 MB packed", self.stopped("large"))
                self.assertNotIn("Olive", self.desk.names("pets__pets"))
                self.assertNotIn("Pepper", self.laptop.names("pets__pets"))
                home.store.delete("pets__pets", home.one("pets__pets", "Long notes")["id"])
        self.assertEqual(self.sync()["waiting"], 0)

    def test_a_full_drive_on_either_computer_is_said_and_the_next_sync_goes_on(self):
        self.connected()
        self.desk.store.create("pets__pets", {"name": "Pepper", "species": "dog"})
        full = mock.patch.object(merging, "write_choices", side_effect=sqlite3.OperationalError("database or disk is full"))
        with full:
            self.assertIn("could not save the sync", self.stopped("saving_there"))
        real, calls = merging.write_choices, []

        def second_only(*args):
            calls.append(args)
            if len(calls) == 2:
                raise OSError(28, "no space")
            return real(*args)
        with mock.patch.object(merging, "write_choices", second_only):
            self.assertIn("This computer could not save the sync", self.stopped("saving_here"))
        self.assertEqual(self.laptop.names("pets__pets"), [])
        self.sync()
        self.assertEqual(self.laptop.names("pets__pets"), ["Pepper"])

    def test_a_main_computer_that_takes_too_long_is_not_called_unreachable(self):
        self.connected()
        real = exchange.answer

        def slow(*args):
            time.sleep(1)
            return real(*args)
        with mock.patch.object(exchange, "SECONDS", .3), mock.patch.object(exchange, "answer", slow):
            self.assertIn("did not finish answering in time", self.stopped("slow"))
        time.sleep(1)


class FileTests(unittest.TestCase):
    """What Windows and a Mac do differently, as far as it can be tried anywhere."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)

    def test_a_file_held_for_a_moment_is_tried_again(self):
        real, tries = os.replace, []

        def held(fresh, path):
            tries.append(path)
            if len(tries) < 3:
                raise PermissionError(13, "in use")  # what Windows says while a virus scanner reads it
            real(fresh, path)
        with mock.patch.object(db.os, "replace", held), mock.patch.object(db.time, "sleep"):
            tls.write_private(self.tmp / "tls" / "computers.json", b"{}")
        self.assertEqual((self.tmp / "tls" / "computers.json").read_bytes(), b"{}")
        self.assertEqual([p.name for p in (self.tmp / "tls").iterdir()], ["computers.json"])

    def test_half_written_keys_from_long_ago_are_cleared_away(self):
        old, new = (self.tmp / f"computers.json.{n}.new" for n in ("0a0a0a0a", "0b0b0b0b"))
        for path in (old, new):
            path.write_bytes(b"half")
        os.utime(old, (1, 1))
        tls.write_private(self.tmp / "computers.json", b"{}")
        self.assertEqual((old.exists(), new.exists()), (False, True))

    def test_a_mac_that_is_given_another_name_is_still_the_same_computer(self):
        with mock.patch.object(tls_devices.sys, "platform", "darwin"):
            with mock.patch.object(tls_devices, "_mac_number", lambda: "ab" * 16):
                marks = set()
                for name in ("rosas-mac.local", "rosas-mac-2.local"):
                    with mock.patch.object(tls_devices.socket, "gethostname", lambda name=name: name):
                        marks.add(tls_devices.this_computer())
                self.assertEqual(len(marks), 1)
            with mock.patch.object(tls_devices, "_mac_number", lambda: ""):
                self.assertNotIn(tls_devices.this_computer(), marks)


if __name__ == "__main__":
    unittest.main()
