"""Tests for one password per person (decision 0367): kept only as a slow salted hash that no page, export, helper, log or old backup can give away; wrong tries wait; a recovery code, an owner's reset and a reset file; and nothing changes for a household with none."""
import io
import logging
import re
import shutil
import sqlite3
import zipfile
from datetime import timedelta
from unittest import mock

from support import ROOT, TempDirTestCase
from dashboard.core import db, export, helpers, records, restore, settings, startup, users, users_password as passwords
from dashboard.web.app import create_app, write_report

PORT = 5367
BASE = f"http://127.0.0.1:{PORT}"
GOOD, OTHER, THIRD = "copper lantern river bench", "violet anchor maple crumb", "tidy walrus paper ladder"


class PasswordTestCase(TempDirTestCase):
    """The invented Garcia household: Rosa, an owner, and Leo, a member. Hashes are made cheap for speed."""
    MODULES = ("people", "stock")

    def setUp(self):
        super().setUp()
        for name, value in (("SCRYPT_N", 16), ("SCRYPT_P", 1)):
            patcher = mock.patch.object(passwords, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.registry = records.build_registry(self.report.loaded)
        self.conn = self.connect()
        settings.put(self.conn, "household.country", "Australia")
        settings.put(self.conn, "setup.done", True)
        self.rosa = users.ensure_owner(self.conn)["uid"]
        users.rename(self.conn, self.rosa, "Rosa Garcia")
        self.leo = users.add(self.conn, "Leo Garcia")["uid"]
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def connect(self):
        conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(conn.close)
        return conn

    def get(self, path):
        return self.client.get(path, base_url=BASE).get_data(as_text=True)

    def post(self, path, **data):
        return self.client.post(path, base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], **data})

    def refused(self, words, call, *args, **kwargs):
        with self.assertRaises(passwords.PasswordError) as caught:
            call(*args, **kwargs)
        self.assertIn(words, str(caught.exception))

    def later(self, **time):
        """Move the clock the waits read by."""
        moment = passwords.now() + timedelta(**time)
        patcher = mock.patch.object(passwords, "now", lambda: moment)
        patcher.start()
        self.addCleanup(patcher.stop)

    def actions(self):
        return [line["action"] for line in passwords.history(self.connect())][::-1]


class KeptTests(PasswordTestCase):
    def test_only_a_slow_salted_hash_is_kept(self):
        code = passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        passwords.set_first(self.conn, self.leo, GOOD, GOOD)  # the same words for two people
        rows = [dict(r) for r in self.conn.execute(f"SELECT * FROM {passwords.TABLE}")]
        self.assertNotEqual(rows[0]["password_hash"], rows[1]["password_hash"])  # each has its own salt
        for row in rows:
            self.assertRegex(row["password_hash"], r"^scrypt\$\d+\$\d+\$\d+\$[0-9a-f]{32}\$[0-9a-f]{64}$")
        with self.assertRaises(sqlite3.IntegrityError):  # the table itself refuses anything that is not a hash
            self.conn.execute(f"UPDATE {passwords.TABLE} SET password_hash = ?", (GOOD,))
        self.conn.execute("PRAGMA wal_checkpoint")
        for path in self.data.rglob("*"):
            if path.is_file():
                held = path.read_bytes()
                for secret in (GOOD, code, code.replace("-", "")):
                    self.assertNotIn(secret.encode(), held, path.name)

    def test_the_real_cost_is_a_slow_one(self):
        mock.patch.stopall()
        self.assertGreaterEqual(passwords.SCRYPT_N * passwords.SCRYPT_R * passwords.SCRYPT_P, 2 ** 15 * 8 * 3)
        stored = passwords.hash_secret(GOOD)
        self.assertTrue(stored.startswith("scrypt$32768$8$3$"))
        self.assertTrue(passwords.matches(GOOD, stored))
        self.assertFalse(passwords.matches(OTHER, stored))

    def test_a_hash_that_cannot_be_read_lets_nobody_in(self):
        for stored in (None, "", "scrypt$", "plain$1$1$1$00$" + "0" * 64, "scrypt$16$8$1$00$", GOOD,
                       "scrypt$1073741824$8$1$00$" + "0" * 64):
            self.assertFalse(passwords.matches(GOOD, stored), stored)

    def test_no_log_report_export_connection_or_page_holds_it(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        logging.getLogger().addHandler(handler)
        self.addCleanup(logging.getLogger().removeHandler, handler)
        page = self.post(f"/settings/password/{self.rosa}/set", password=GOOD, again=GOOD)
        self.assertEqual(page.status_code, 201)
        code = re.search(r"data-recovery-code>([A-Z0-9-]+)<", page.get_data(as_text=True)).group(1)
        self.assertNotIn(GOOD, page.get_data(as_text=True))
        for answer in (self.post(f"/settings/password/{self.rosa}/change", current=GOOD, password="short", again="short"),
                       self.post(f"/settings/password/{self.rosa}/remove", current=OTHER),
                       self.post(f"/settings/password/{self.rosa}/forgotten", code=code, password=THIRD, again=OTHER)):
            self.assertEqual(answer.status_code, 422)
            for typed in (GOOD, OTHER, THIRD, code, 'value="short"'):
                self.assertNotIn(typed, answer.get_data(as_text=True))
        stored = [r[0] for r in self.conn.execute(f"SELECT password_hash FROM {passwords.TABLE}")] + ["scrypt$"]
        helper, key = helpers.issue(self.conn, self.data, "Pantry program", "suggest", ["stock", "people"])
        head = {"Authorization": f"Bearer {key}"}
        answers = [self.client.get(f"/api/v1/{path}", base_url=BASE, headers=head).get_data(as_text=True)
                   for path in ("me", "guide", "tables", "attention", "openapi.json", f"tables/{passwords.TABLE}/records")]
        with zipfile.ZipFile(io.BytesIO(export.build(self.conn, self.registry, "0"))) as archive:
            answers += [archive.read(name).decode("utf-8", "replace") for name in archive.namelist()] + archive.namelist()
        answers += [self.get(p) for p in ("/settings/password", "/settings/who-uses", "/settings", "/settings/restore",
                                          "/settings/export", "/settings/connections")]
        (self.data / "logs").mkdir(exist_ok=True)
        answers += [write_report(self.data).read_text(encoding="utf-8"), stream.getvalue()]
        answers += [str(tuple(r)) for r in self.conn.execute("SELECT * FROM core__audit")]
        answers += [str(tuple(r)) for r in self.conn.execute(f"SELECT * FROM {passwords.LOG}")]
        answers += [str(tuple(r)) for r in self.conn.execute("SELECT * FROM core__sync_changes")]
        for text in answers:
            for secret in (GOOD, OTHER, THIRD, code, *stored):
                self.assertNotIn(secret, text)

    def test_a_connection_cannot_reach_the_page(self):
        _helper, key = helpers.issue(self.conn, self.data, "Pantry program", "suggest", ["stock"])
        stranger = self.app.test_client()
        head = {"Authorization": f"Bearer {key}"}
        self.assertEqual(stranger.get("/settings/password", base_url=BASE, headers=head).status_code, 302)
        answer = stranger.post(f"/settings/password/{self.rosa}/set", base_url=BASE, headers=head,
                               data={"password": GOOD, "again": GOOD})
        self.assertEqual(answer.status_code, 302)
        self.assertEqual(self.client.post(f"/settings/password/{self.rosa}/set", base_url=BASE,
                                          data={"password": GOOD, "again": GOOD}).status_code, 400)  # no page token
        self.assertFalse(passwords.any_set(self.conn))


class RuleTests(PasswordTestCase):
    def test_a_household_that_sets_none_is_asked_nothing(self):
        self.assertFalse(passwords.any_set(self.conn))
        for path in ("/", "/settings", "/settings/who-uses", "/settings/connections"):
            answer = self.client.get(path, base_url=BASE)
            self.assertEqual(answer.status_code, 200)
            self.assertNotIn('type="password"', answer.get_data(as_text=True))
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {passwords.TABLE}").fetchone()[0], 0)

    def test_the_program_still_opens_without_one_being_typed(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        fresh = self.app.test_client()
        self.assertEqual(fresh.get("/?key=k", base_url=BASE).status_code, 302)
        self.assertEqual(fresh.get("/", base_url=BASE).status_code, 200)

    def test_what_a_password_must_be(self):
        for wrong, words in (("short words", "at least 12"), ("a" * 201, "up to 200"), ("aaaaaaaaaaaaaa", "too easy"),
                             ("password12345", "too easy"), ("Password Password", "too easy"), ("123456789012", "too easy"),
                             ("rosagarcia2020", "too easy"), ("abcdefghijklmn", "too easy"), (None, "at least 12")):
            self.refused(words, passwords.set_first, self.conn, self.rosa, wrong, wrong)
        self.refused("not the same", passwords.set_first, self.conn, self.rosa, GOOD, OTHER)
        self.assertFalse(passwords.any_set(self.conn))
        passwords.set_first(self.conn, self.rosa, f"  {GOOD} ", GOOD)  # a space at an end is not part of it
        self.assertEqual(passwords.check(self.conn, self.rosa, GOOD + " ")["name"], "Rosa Garcia")

    def test_the_same_letters_typed_another_way_are_the_same_password(self):
        passwords.set_first(self.conn, self.rosa, "caf\u00e9 lantern river", "cafe\u0301 lantern river")
        passwords.check(self.conn, self.rosa, "cafe\u0301 lantern river")

    def test_change_and_remove_ask_for_the_password_now(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        self.refused("already has a password", passwords.set_first, self.conn, self.rosa, OTHER, OTHER)
        self.refused("not right", passwords.change, self.conn, self.rosa, OTHER, THIRD, THIRD)
        self.refused("not right", passwords.remove, self.conn, self.rosa, "")
        self.refused("not right", passwords.new_recovery_code, self.conn, self.rosa, OTHER)
        self.assertIsNone(passwords.change(self.conn, self.rosa, GOOD, OTHER, OTHER))  # the recovery code stays
        self.refused("not right", passwords.check, self.conn, self.rosa, GOOD)
        passwords.remove(self.conn, self.rosa, OTHER)
        self.assertFalse(passwords.any_set(self.conn))
        self.refused("has no password", passwords.check, self.conn, self.rosa, OTHER)
        self.assertEqual(self.actions(), ["set", "changed", "removed"])

    def test_wrong_tries_wait_longer_each_time_and_are_counted_across_every_way_in(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        for _ in range(4):
            self.refused("not right", passwords.check, self.conn, self.rosa, OTHER)
        self.refused("wait 30 seconds", passwords.use_code, self.conn, self.rosa, "WRONG", THIRD, THIRD)
        self.refused("Too many wrong tries", passwords.check, self.conn, self.rosa, GOOD)  # even the right one
        self.later(seconds=31)
        self.refused("wait 1 minute", passwords.remove, self.conn, self.rosa, OTHER)
        self.later(seconds=61)
        passwords.check(self.connect(), self.rosa, GOOD)
        self.refused("not right", passwords.check, self.conn, self.rosa, OTHER)  # counting starts again
        self.assertEqual([passwords.wait_for(n) for n in (4, 5, 6, 11, 12, 10 ** 6)], [0, 30, 60, 1920, 3600, 3600])

    def test_a_recovery_code_works_once(self):
        code = passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        fresh = passwords.use_code(self.conn, self.rosa, code.lower().replace("-", " "), OTHER, OTHER)
        self.assertNotEqual(fresh, code)
        passwords.check(self.conn, self.rosa, OTHER)
        self.refused("recovery code is not right", passwords.use_code, self.conn, self.rosa, code, THIRD, THIRD)
        newer = passwords.new_recovery_code(self.conn, self.rosa, OTHER)
        self.refused("recovery code is not right", passwords.use_code, self.conn, self.rosa, fresh, THIRD, THIRD)
        passwords.use_code(self.conn, self.rosa, newer, THIRD, THIRD)
        self.refused("not right", passwords.check, self.conn, self.rosa, newer)  # a code is not a password

    def test_only_an_owner_with_their_own_password_can_reset_another_and_it_must_be_changed(self):
        passwords.set_first(self.conn, self.leo, GOOD, GOOD)
        self.refused("Only an owner", passwords.give_first, self.conn, self.rosa, "", self.leo, OTHER, OTHER)
        self.refused("Only an owner", passwords.give_first, self.conn, self.leo, GOOD, self.rosa, OTHER, OTHER)
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        self.refused("not right", passwords.give_first, self.conn, self.rosa, OTHER, self.leo, OTHER, OTHER)
        self.refused("your own password", passwords.give_first, self.conn, self.rosa, GOOD, self.rosa, OTHER, OTHER)
        self.assertTrue(passwords.give_first(self.conn, self.rosa, GOOD, self.leo, OTHER, OTHER))
        self.refused("changes it first", passwords.check, self.conn, self.leo, OTHER)
        self.refused("no recovery code", passwords.use_code, self.conn, self.leo, "X", THIRD, THIRD)
        self.assertTrue(passwords.change(self.conn, self.leo, OTHER, THIRD, THIRD))  # and now has a code of their own
        passwords.check(self.conn, self.leo, THIRD)
        page = self.get("/settings/password")
        self.assertIn("Rosa Garcia reset Leo Garcia&#39;s password", page)  # Leo can see who did it

    def test_a_second_owner_cannot_be_given_a_password_by_just_anyone(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        self.conn.execute(f"UPDATE {users.TABLE} SET role = 'owner' WHERE uid = ?", (self.leo,))
        self.refused("only they can give", passwords.set_first, self.conn, self.leo, OTHER, OTHER)
        self.assertEqual([p["name"] for p in passwords.approvers(self.conn)], ["Rosa Garcia"])
        passwords.give_first(self.conn, self.rosa, GOOD, self.leo, OTHER, OTHER)
        self.assertEqual([p["name"] for p in passwords.approvers(self.conn)], ["Rosa Garcia"])  # not until changed
        passwords.change(self.conn, self.leo, OTHER, THIRD, THIRD)
        self.assertEqual(len(passwords.approvers(self.conn)), 2)

    def test_a_person_turned_off_has_no_say(self):
        passwords.set_first(self.conn, self.leo, GOOD, GOOD)
        users.turn_off(self.conn, self.leo)
        self.assertFalse(passwords.any_set(self.conn))
        for call in (lambda: passwords.check(self.conn, self.leo, GOOD), lambda: passwords.check(self.conn, "x", GOOD),
                     lambda: passwords.set_first(self.conn, None, GOOD, GOOD)):
            self.refused("not on in Who uses", call)

    def test_the_reset_file_clears_every_password_once(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        (self.data / passwords.RESET_FILE).write_text("", encoding="utf-8")
        with self.assertLogs("dashboard.passwords", level="WARNING"):
            startup.prepare(self.data, self.tmp / "modules")
        self.assertFalse(passwords.any_set(self.conn))
        self.assertFalse((self.data / passwords.RESET_FILE).exists())
        self.assertEqual(self.actions(), ["set", "reset_file"])


class PageTests(PasswordTestCase):
    def test_the_page_from_first_password_to_none(self):
        self.assertIn('href="/settings/password"', self.get("/settings"))
        page = self.get("/settings/password")
        self.assertIn("Nobody has one yet, and you do not need one", page)
        self.assertIn("It does not lock the program", page)
        self.assertEqual(self.post(f"/settings/password/{self.rosa}/set", password=GOOD, again=GOOD).status_code, 201)
        page = self.get("/settings/password")
        self.assertIn("Password set on", page)
        self.assertNotIn("data-recovery-code", page)
        answer = self.post(f"/settings/password/{self.rosa}/change", current=GOOD, password=OTHER, again=OTHER)
        self.assertIn("done=changed", answer.headers["Location"])
        self.assertEqual(self.post(f"/settings/password/{self.rosa}/code", current=OTHER).status_code, 201)
        answer = self.post(f"/settings/password/{self.leo}/give", by=self.rosa, by_password=OTHER, password=THIRD,
                           again=THIRD)
        self.assertIn("done=given", answer.headers["Location"])
        self.assertIn("An owner gave Leo Garcia this password", self.get("/settings/password"))
        answer = self.post(f"/settings/password/{self.rosa}/remove", current=OTHER)
        self.assertIn("done=removed", answer.headers["Location"])
        self.assertIn("Rosa Garcia removed their password", self.get("/settings/password"))

    def test_nobody_in_the_list_yet(self):
        self.conn.execute(f"DELETE FROM {users.TABLE}")
        self.assertIn("Finish setting up first", self.get("/settings/password"))
        self.assertEqual(self.post("/settings/password/nobody/set", password=GOOD, again=GOOD).status_code, 422)


class RestoreTests(PasswordTestCase):
    def back_up(self, day):
        return db.backup_to(self.conn, self.data / "backups" / f"daily-2026-01-{day:02d}.db").name

    def restore(self, name):
        found = restore.get({"data": self.data / "backups"}, "data", name)
        return restore.restore(self.data, found, self.report.loaded)

    def test_a_restore_keeps_todays_password_and_never_an_old_one(self):
        before_any = self.back_up(1)
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        with_first = self.back_up(2)
        passwords.change(self.conn, self.rosa, GOOD, OTHER, OTHER)
        self.conn.close()
        for name in (with_first, before_any):  # an old password does not come back; today's is not taken away
            self.restore(name)
            conn = self.connect()
            passwords.check(conn, self.rosa, OTHER)
            self.refused("not right", passwords.check, conn, self.rosa, GOOD)
            self.assertEqual([line["action"] for line in passwords.history(conn)], ["changed", "set"])
            conn.close()
        restore.undo(self.data, self.report.loaded)
        passwords.check(self.connect(), self.rosa, OTHER)

    def test_a_restore_does_not_bring_back_a_password_that_was_removed(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        name = self.back_up(1)
        passwords.remove(self.conn, self.rosa, GOOD)
        self.conn.close()
        self.restore(name)
        self.assertFalse(passwords.any_set(self.connect()))
