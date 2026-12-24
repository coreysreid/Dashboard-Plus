"""Tests for encrypted records (decision 0376): the keys and the file, nothing plain on the drive while it is on, wrong keys and changed files refused, a new password, backups and restore both ways, the Emergency Kit, locking, and a program stopped at any moment. Every key is a throwaway."""
import http.client
import io
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import urllib.parse
from contextlib import closing
from datetime import date
from unittest import mock

from support import ROOT, TempDirTestCase
from test_users_password_0367 import BASE, GOOD, OTHER, THIRD, PasswordTestCase
from dashboard import server
from dashboard.core import backups, db, encryption, encryption_store as store_, records, restore, settings, startup
from dashboard.web.app import create_app, write_report

MARKER = "Marigold Zephyr Lantern"  # invented, and looked for in every raw file
SECRET = bytes(range(16))


class FastKeys:
    """PBKDF2 made cheap for speed; the number of rounds is kept in each file, so nothing else changes."""

    def setUp(self):
        patcher = mock.patch.object(encryption, "ROUNDS", 1000)
        patcher.start()
        self.addCleanup(patcher.stop)
        super().setUp()


class KeysAndFilesTest(FastKeys, TempDirTestCase):
    def test_the_real_cost_is_1passwords_published_number(self):
        mock.patch.stopall()
        self.assertIn("ROUNDS = 650_000", (ROOT / "src/dashboard/core/encryption.py").read_text(encoding="utf-8"))

    def test_a_secret_key_is_128_random_bits_and_survives_being_copied_by_hand(self):
        secret = encryption.new_secret()
        self.assertEqual(len(secret), 16)
        self.assertNotEqual(secret, encryption.new_secret())
        for value in (secret, SECRET, bytes(16), b"\xff" * 16):
            shown = encryption.show_secret(value)
            self.assertRegex(shown, r"^DP1(-[0-9A-HJKMNP-TV-Z]{5}){6}$")
            for typed in (shown, shown.lower(), shown.replace("-", " "), shown[4:], shown.replace("0", "O").replace("1", "l")):
                self.assertEqual(encryption.read_secret(typed), value, typed)

    def test_a_slip_in_the_secret_key_is_told_apart_from_a_wrong_one(self):
        shown = encryption.show_secret(SECRET)
        for at in range(4, len(shown)):
            if shown[at] == "-":
                continue
            slip = shown[:at] + ("7" if shown[at] != "7" else "8") + shown[at + 1:]
            with self.assertRaises(encryption.EncryptionError) as caught:
                encryption.read_secret(slip)
            self.assertIn("mistyped", str(caught.exception))
        for odd in (None, 7, "", "DP1", shown + "A", "é" * 30):
            with self.assertRaises(encryption.EncryptionError):
                encryption.read_secret(odd)

    def test_both_the_password_and_the_secret_key_are_needed(self):
        lock, key = encryption.make_lock(GOOD, SECRET)
        self.assertEqual(encryption.open_lock(lock, f"  {GOOD} ", SECRET), key)
        for password, secret in ((OTHER, SECRET), ("", SECRET), (GOOD, encryption.new_secret()), (GOOD, bytes(16))):
            with self.assertRaises(encryption.WrongKeys):
                encryption.open_lock(lock, password, secret)

    def test_the_library_gives_what_the_standard_says(self):
        """The key is plain PBKDF2-HMAC-SHA256, worked out again here with Python's own, and the data AES-256-GCM."""
        import hashlib
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        lock, key = encryption.make_lock(GOOD, SECRET)
        by_hand = hashlib.pbkdf2_hmac("sha256", SECRET + GOOD.encode(), bytes.fromhex(lock.salt), lock.rounds, 32)
        self.assertEqual(AESGCM(by_hand).decrypt(bytes.fromhex(lock.wrap_nonce), bytes.fromhex(lock.wrapped),
                                                 encryption._wrap_words(lock.id)), key)
        self.assertEqual((len(key), len(bytes.fromhex(lock.salt))), (32, 16))

    def test_a_file_round_trip_and_a_fresh_nonce_each_time(self):
        lock, key = encryption.make_lock(GOOD, SECRET)
        one, two = (encryption.seal(lock, key, MARKER.encode() * 50) for _ in range(2))
        self.assertNotEqual(one, two)
        self.assertNotEqual(encryption.parse_head(one).nonce, encryption.parse_head(two).nonce)
        self.assertNotIn(MARKER.encode(), one)
        self.assertEqual(encryption.unseal(one, key), MARKER.encode() * 50)

    def test_any_changed_byte_stops_a_file_from_opening(self):
        lock, key = encryption.make_lock(GOOD, SECRET)
        data = encryption.seal(lock, key, b"records", "2026-06-01T10:00:00+00:00")
        for at in range(len(data)):
            changed = data[:at] + bytes([data[at] ^ 1]) + data[at + 1:]
            with self.assertRaises(encryption.EncryptionError, msg=at):
                encryption.unseal(changed, key)
        for short in (data[:-1], data[:40], data[:10], b"", data + b"x"):
            with self.assertRaises(encryption.Damaged):
                encryption.unseal(short, key)

    def test_a_hostile_head_is_refused_before_any_work(self):
        lock, key = encryption.make_lock(GOOD, SECRET)
        data = encryption.seal(lock, key, b"records")
        head = encryption.parse_head(data)
        found = json.loads(head.raw[len(encryption.MAGIC) + 4:])
        for change in ({"rounds": 10 ** 12}, {"rounds": 0}, {"rounds": True}, {"id": "../../x"}, {"salt": "zz"}, {"nonce": ""}):
            text = json.dumps({**found, **change}).encode()
            with self.assertRaises(encryption.EncryptionError, msg=change):
                encryption.parse_head(encryption.MAGIC + len(text).to_bytes(4, "big") + text + data[len(head.raw):])

    def test_where_a_remembered_key_is_kept(self):
        folder = self.tmp / "account" / "keys"
        self.assertIsNone(encryption.remembered(folder, "ab12"))
        self.assertIsNone(encryption.remembered(None, "ab12"))
        encryption.remember(folder, "ab12", SECRET)
        self.assertEqual(encryption.remembered(folder, "ab12"), SECRET)
        if os.name == "posix":
            self.assertEqual([p.stat().st_mode & 0o777 for p in (folder, *folder.iterdir())], [0o700, 0o600])
        encryption.forget(folder, "ab12")
        self.assertIsNone(encryption.remembered(folder, "ab12"))
        for platform in ("linux", "darwin"):
            self.assertNotIn("backups", str(encryption.default_keys_dir(platform, self.tmp)))


class EncryptedTestCase(FastKeys, PasswordTestCase):
    """The invented Garcia household, with one easily found name in its records, and encryption off to begin with."""

    def setUp(self):
        super().setUp()
        self.addCleanup(self.close_store)
        self.file = self.data / "dashboard.db"
        self.extra, self.keys = self.tmp / "second", self.tmp / "keys"
        self.app.config.update(EXTRA_BACKUP_DIR=self.extra, KEYS_DIR=self.keys)
        records.Records(self.conn, self.registry).create("people__people", {"name": MARKER})
        self.conn.close()

    def close_store(self):
        store_.close(self.data)

    def turn_on(self, password=GOOD):
        made = store_.make_keys(password)
        self.secret = made.secret
        return store_.turn_on(self.data, made)

    def names(self):
        with closing(db.connect(self.file)) as conn:
            return [r["name"] for r in conn.execute("SELECT name FROM people__people WHERE deleted_at IS NULL ORDER BY id")]

    def add(self, name):
        with closing(db.connect(self.file)) as conn:
            return records.Records(conn, self.registry).create("people__people", {"name": name})

    def raw_files(self, *folders):
        return {p: p.read_bytes() for folder in folders or (self.data, self.extra, self.keys) if folder.exists()
                for p in folder.rglob("*") if p.is_file()}

    def holding(self, text, *folders):
        """The files in which these words can be read by anyone."""
        wanted = [text.encode(), text.encode("utf-16-le")]
        return sorted(str(p.relative_to(self.tmp)) for p, data in self.raw_files(*folders).items()
                      if any(w in data for w in wanted))

    def reopen(self, password=GOOD, secret=None):
        store_.close(self.data)
        return store_.unlock(self.data, password, secret or self.secret)


class RecordsOnTheDriveTest(EncryptedTestCase):
    def test_nothing_plain_is_on_the_drive_while_it_is_on(self):
        backups.daily(self.data, self.extra)
        self.assertIn("data/dashboard.db".replace("/", os.sep), self.holding(MARKER))
        self.assertGreaterEqual(len(self.holding(MARKER)), 3, "the data file and two backups")
        store = self.turn_on()
        places = [self.data / "backups", *self.extra.iterdir()]
        self.assertEqual(store_.encrypt_copies(store, places), (2, 0))
        self.add(f"{MARKER} the second")
        with closing(db.connect(self.file)) as conn:  # enough to sort and to rewrite outside the cache
            conn.execute("PRAGMA cache_size=10")
            with db.transaction(conn):
                conn.executemany("INSERT INTO people__people (created_at, updated_at, name) VALUES ('2026', '2026', ?)",
                                 [(f"{MARKER} {n} {'x' * 200}",) for n in range(2000)])
            conn.execute("SELECT name FROM people__people ORDER BY name || 'z'").fetchall()
            conn.execute("VACUUM")
        backups.on_close(self.data, self.extra)
        startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.holding(MARKER), [])
        self.assertEqual(self.holding("SQLite format 3"), [])
        self.assertEqual(self.holding("core__passwords"), [])

    def test_records_come_back_after_closing_and_opening(self):
        self.turn_on()
        self.add("Second person")
        self.reopen()
        self.assertEqual(self.names(), [MARKER, "Second person"])
        self.assertEqual(store_.history(self.connect())[0]["action"], "encryption_on")

    def test_locked_records_open_for_nobody_and_a_new_empty_file_is_never_made(self):
        self.turn_on()
        before = self.file.read_bytes()
        self.assertTrue(store_.lock(self.data))
        self.assertTrue(store_.is_locked(self.data))
        for attempt in (lambda: db.connect(self.file), lambda: startup.prepare(self.data, self.tmp / "modules"),
                        lambda: backups.on_close(self.data)):
            with self.assertRaises(db.LockedError):
                attempt()
        self.assertEqual(self.file.read_bytes(), before)

    def test_wrong_password_or_wrong_secret_key(self):
        self.turn_on()
        store_.lock(self.data)
        before = self.file.read_bytes()
        for password, secret in ((OTHER, self.secret), (GOOD, encryption.new_secret())):
            with self.assertRaises(encryption.WrongKeys):
                store_.unlock(self.data, password, secret)
        self.assertTrue(store_.is_locked(self.data))
        self.assertEqual(self.file.read_bytes(), before)
        store_.unlock(self.data, GOOD, self.secret)
        self.assertEqual(self.names(), [MARKER])

    def test_a_changed_file_is_refused_and_left_as_it_is(self):
        self.turn_on()
        store_.close(self.data)
        whole = self.file.read_bytes()
        for changed in (whole[:-100] + b"\x00" * 100, whole[:-1], whole[:len(whole) // 2]):
            self.file.write_bytes(changed)
            with self.assertRaises(encryption.Damaged):
                store_.unlock(self.data, GOOD, self.secret)
            self.assertEqual(self.file.read_bytes(), changed)
        self.file.write_bytes(whole)
        store_.unlock(self.data, GOOD, self.secret)

    def test_every_way_of_saving_reaches_the_file(self):
        self.turn_on()
        with closing(db.connect(self.file)) as conn:
            for step in (lambda: conn.execute("INSERT INTO core__settings VALUES ('a', '1', 'x')"),
                         lambda: conn.executemany("INSERT INTO core__settings VALUES (?, '1', 'x')", [("b",), ("c",)]),
                         lambda: conn.executescript("INSERT INTO core__settings VALUES ('d', '1', 'x');"),
                         lambda: settings.put(conn, "e", 1),
                         lambda: conn.execute("CREATE TABLE core__f (id INTEGER)"),
                         lambda: conn.execute("PRAGMA user_version=77"),
                         lambda: conn.execute("WITH w AS (SELECT 1) INSERT INTO core__f SELECT * FROM w")):
                before = self.file.read_bytes()
                step()
                self.assertNotEqual(self.file.read_bytes(), before)
            before = self.file.read_bytes()
            conn.execute("SELECT * FROM core__settings").fetchall()
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM core__settings")
            self.assertEqual(self.file.read_bytes(), before, "an unfinished change is not written")
            conn.execute("ROLLBACK")
        self.assertEqual(self.file.read_bytes(), before)

    def test_many_pages_at_once_lose_nothing(self):
        self.turn_on()
        failed = []

        def page(number):
            try:
                for turn in range(8):
                    self.add(f"Person {number} {turn}")
                    self.names()
            except Exception as error:  # noqa: BLE001 - shown below
                failed.append(error)
        threads = [threading.Thread(target=page, args=(n,)) for n in range(5)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(failed, [])
        self.reopen()
        self.assertEqual(len(self.names()), 41)

    def test_a_change_that_cannot_be_written_says_so_and_is_tried_again(self):
        self.turn_on()
        before = self.file.read_bytes()
        with mock.patch.object(encryption.os, "replace", side_effect=OSError("no space")):
            with self.assertRaises(store_.NotSaved) as caught:
                self.add("Not on the drive yet")
            with self.assertRaises(store_.NotSaved):
                store_.lock(self.data)
        self.assertIn("could not be saved to the drive", str(caught.exception))
        self.assertEqual(self.file.read_bytes(), before)
        self.assertFalse(store_.is_locked(self.data), "it stays open so the change is not lost")
        self.names()  # the next page that closes tries again
        self.reopen()
        self.assertIn("Not on the drive yet", self.names())

    def test_a_file_changed_by_something_else_is_not_written_over(self):
        self.turn_on()
        other = encryption.seal(*encryption.make_lock(OTHER, SECRET), b"another copy's records")
        self.file.write_bytes(other)
        with self.assertRaises(store_.NotSaved) as caught:
            self.add("Here")
        self.assertIn("changed by something else", str(caught.exception))
        self.assertEqual(self.file.read_bytes(), other)

    def test_a_new_password_keeps_the_records_and_the_secret_key(self):
        store = self.turn_on()
        backups.daily(self.data)
        store.new_password(OTHER)
        self.assertEqual(store_.encrypt_copies(store, [self.data / "backups"]), (1, 0))
        for file in (self.file, next((self.data / "backups").glob("daily-*.db"))):
            lock = encryption.read_head(file).lock
            encryption.open_lock(lock, OTHER, self.secret)
            with self.assertRaises(encryption.WrongKeys):
                encryption.open_lock(lock, GOOD, self.secret)
        self.reopen(OTHER)
        self.assertEqual(self.names(), [MARKER])
        store_.close(self.data)
        with self.assertRaises(encryption.WrongKeys):
            store_.unlock(self.data, GOOD, self.secret)
        store_.unlock(self.data, OTHER, self.secret)

    def test_a_new_password_that_cannot_be_written_leaves_the_old_one(self):
        store = self.turn_on()
        with mock.patch.object(encryption.os, "replace", side_effect=OSError):
            with self.assertRaises(store_.NotSaved):
                store.new_password(OTHER)
        self.add("After")
        self.reopen(GOOD)
        self.assertEqual(self.names(), [MARKER, "After"])

    def test_off_gives_back_ordinary_files(self):
        store = self.turn_on()
        backups.daily(self.data)
        self.add("While on")
        with self.assertRaises(encryption.WrongKeys):
            store_.turn_off(self.data, OTHER)
        self.assertTrue(store_.is_on(self.data))
        store_.turn_off(self.data, GOOD)
        self.assertEqual(store_.decrypt_copies(store, [self.data / "backups"]), (1, 0))
        self.assertFalse(store_.is_on(self.data))
        self.assertIsNone(db.store_for(self.file))
        self.assertEqual(self.names(), [MARKER, "While on"])
        with closing(sqlite3.connect(self.file)) as conn:
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        copy = next((self.data / "backups").glob("daily-*.db"))
        with closing(sqlite3.connect(copy)) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM people__people").fetchone()[0], 1)
        startup.prepare(self.data, self.tmp / "modules")

    def test_the_times_of_backups_survive_being_encrypted(self):
        backups.daily(self.data)
        copy = next((self.data / "backups").glob("daily-*.db"))
        before = backups.made(copy)
        store_.encrypt_copies(self.turn_on(), [self.data / "backups"])
        self.assertEqual(backups.made(copy), before)


class StoppedAtAnyMomentTest(EncryptedTestCase):
    """The program killed, or the stick pulled, around the one moment files change places."""

    def test_a_half_written_file_is_thrown_away(self):
        self.turn_on()
        store_.close(self.data)
        fresh = self.data / "dashboard.db.new"
        fresh.write_bytes(self.file.read_bytes()[:300])
        store_.settle(self.data)
        self.reopen()
        self.assertEqual(self.names(), [MARKER])
        self.assertFalse(fresh.exists())

    def test_the_new_file_is_used_when_the_old_one_is_gone_or_damaged(self):
        self.turn_on()
        store_.close(self.data)
        whole, fresh = self.file.read_bytes(), self.data / "dashboard.db.new"
        for left in (None, whole[:200], whole[:-9]):
            fresh.write_bytes(whole)
            self.file.unlink() if left is None else self.file.write_bytes(left)
            store_.settle(self.data)
            self.assertTrue(store_.is_locked(self.data))
            self.reopen()
            self.assertEqual(self.names(), [MARKER])
            self.assertFalse(fresh.exists())
            store_.close(self.data)
            self.assertEqual(self.file.read_bytes(), whole)
        self.assertEqual(len(list(self.data.glob("dashboard-damaged-*.db"))), 2, "nothing is ever deleted")

    def test_turning_on_cut_short_leaves_the_ordinary_file(self):
        before = self.file.read_bytes()
        with mock.patch.object(encryption.os, "replace", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.turn_on()
        self.assertEqual(self.file.read_bytes(), before)
        self.assertIsNone(db.store_for(self.file))
        self.assertTrue((self.data / "dashboard.db.new").exists())
        store_.settle(self.data)
        self.assertFalse((self.data / "dashboard.db.new").exists())
        self.assertEqual(self.names(), [MARKER])

    def test_turning_off_cut_short_never_loses_the_records(self):
        self.turn_on()
        with mock.patch.object(encryption.os, "replace", side_effect=OSError):
            with self.assertRaises(encryption.EncryptionError):
                store_.turn_off(self.data, GOOD)
        self.assertEqual(self.holding(MARKER, self.data), [], "the plain copy that was begun is gone")
        self.assertEqual(store_.history(self.connect())[0]["action"], "encryption_on")
        records_ = db.store_for(self.file).contents()
        store_.close(self.data)
        fresh = self.data / "dashboard.db.new"
        fresh.write_bytes(records_)  # stopped before the last step: the encrypted file still counts
        store_.settle(self.data)
        self.reopen()
        self.assertFalse(fresh.exists(), "no plain copy is left lying about")
        store_.close(self.data)
        fresh.write_bytes(records_)
        self.file.unlink()  # stopped in the middle of it
        store_.settle(self.data)
        self.assertFalse(store_.is_on(self.data))
        self.assertEqual(self.names(), [MARKER])

    def test_what_was_saved_is_there_after_the_program_is_killed(self):
        made = store_.make_keys(GOOD)
        store_.turn_on(self.data, made)
        store_.close(self.data)
        script = ("import os, sys\nfrom pathlib import Path\nfrom dashboard.core import db, encryption, encryption_store, settings\n"
                  "data = Path(sys.argv[1])\n"
                  "encryption_store.unlock(data, sys.argv[2], encryption.read_secret(sys.argv[3]))\n"
                  "conn = db.connect(data / 'dashboard.db')\nsettings.put(conn, 'test.saved', 'yes')\n"
                  "conn.execute('BEGIN IMMEDIATE')\nconn.execute(\"INSERT INTO core__settings VALUES ('test.half', '1', 'x')\")\n"
                  "os._exit(9)\n")
        done = subprocess.run([sys.executable, "-c", script, str(self.data), GOOD, encryption.show_secret(made.secret)],
                              env={**os.environ, "PYTHONPATH": str(ROOT / "src")}, timeout=120)
        self.assertEqual(done.returncode, 9)
        store_.unlock(self.data, GOOD, made.secret)
        conn = self.connect()
        self.assertEqual(settings.get(conn, "test.saved"), "yes")
        self.assertIsNone(settings.get(conn, "test.half"))

    def test_an_update_is_written_whole_or_not_at_all(self):
        store = self.turn_on()
        before = self.file.read_bytes()
        with self.assertRaises(RuntimeError):
            with store.one_step(), closing(db.connect(self.file)) as conn:
                settings.put(conn, "a", 1)
                self.assertEqual(self.file.read_bytes(), before)
                raise RuntimeError
        self.assertEqual(self.file.read_bytes(), before)
        store_.close(self.data)


class BackupAndRestoreTest(EncryptedTestCase):
    def copy(self, kind="daily"):
        name = sorted(p.name for p in (self.data / "backups").glob(f"{kind}-*.db"))[0]
        return restore.get({"data": self.data / "backups"}, "data", name)

    def tracks(self):
        return restore.known_tracks(self.report.loaded)

    def test_an_encrypted_backup_goes_back_and_undo_works(self):
        self.turn_on()
        backups.daily(self.data)
        self.add("Later")
        copy = restore.check(self.copy(), self.tracks(), full=True)
        self.assertEqual((copy.state, copy.encrypted, copy.made_from), ("ready", True, "inside"))
        with closing(db.connect(self.file)) as conn:
            settings.put(conn, "test.later", 1)
        restore.restore(self.data, copy, self.report.loaded, copy.stamp)
        self.assertEqual(self.names(), [MARKER])
        self.assertEqual(self.holding(MARKER), [])
        self.assertEqual(list(self.data.glob("restore-staging-*")), [])
        self.assertEqual(len(db.open_stores()), 1, "the prepared copy is gone from memory")
        self.reopen()
        self.assertEqual(self.names(), [MARKER])
        restore.undo(self.data, self.report.loaded)
        self.reopen()
        self.assertEqual(self.names(), [MARKER, "Later"])
        self.assertEqual(self.holding(MARKER), [])

    def test_a_plain_backup_is_encrypted_as_it_goes_back(self):
        backups.daily(self.data)
        self.turn_on()
        self.add("Later")
        copy = restore.check(self.copy(), self.tracks(), full=True)
        self.assertEqual((copy.state, copy.encrypted), ("ready", False))
        restore.restore(self.data, copy, self.report.loaded)
        self.assertEqual(self.names(), [MARKER])
        self.assertEqual([os.path.basename(p) for p in self.holding(MARKER)], [copy.name], "only the backup itself is still plain")
        self.reopen()
        self.assertEqual(self.names(), [MARKER])

    def test_a_restore_that_cannot_be_written_changes_nothing(self):
        self.turn_on()
        backups.daily(self.data)
        self.add("Later")
        real = os.replace

        def refuse(source, target):
            if str(target).endswith("dashboard.db"):
                raise OSError("no space")
            real(source, target)
        with mock.patch.object(encryption.os, "replace", side_effect=refuse):
            with self.assertRaises(restore.RestoreError) as caught:
                restore.restore(self.data, self.copy(), self.report.loaded)
        self.assertIn("Nothing was changed.", str(caught.exception))
        self.assertEqual(self.names(), [MARKER, "Later"])
        self.assertEqual(len(db.open_stores()), 1)

    def test_a_damaged_encrypted_backup_is_refused(self):
        self.turn_on()
        backups.daily(self.data)
        copy = self.copy()
        data = copy.path.read_bytes()
        copy.path.write_bytes(data[:-5] + b"abcde")
        self.assertEqual(restore.check(self.copy(), self.tracks()).state, "damaged")

    def test_a_backup_from_before_encryption_with_other_keys_opens_only_with_them(self):
        store = self.turn_on()
        backups.daily(self.data)
        store_.turn_off(self.data, GOOD)  # its encrypted backup is left as it was here
        secret = encryption.show_secret(self.secret)
        copy = self.copy()
        self.assertEqual(restore.check(copy, self.tracks()).state, "locked")
        self.assertFalse(copy.usable)
        with self.assertRaises(restore.RestoreError):
            restore.restore(self.data, copy, self.report.loaded)
        page = f"/settings/backups/data/{copy.name}"
        self.assertIn("Secret Key on its Emergency Kit", self.get(page))
        for password, typed in ((OTHER, secret), (GOOD, encryption.show_secret(SECRET)), (GOOD, "DP1")):
            self.assertEqual(self.post(page + "/open", password=password, secret=typed).status_code, 422)
        self.assertEqual(self.post(page + "/open", password=GOOD, secret=secret).status_code, 302)
        body = self.get(page)
        self.assertIn("My records here are not encrypted", body)
        self.add("Later")
        seen = re.search(r'name="seen" value="([^"]+)"', body)[1]
        self.assertEqual(self.post(page + "/restore", seen=seen).status_code, 409)
        self.assertEqual(self.post(page + "/restore", seen=seen, encryption_seen="yes").status_code, 302)
        self.assertEqual(self.names(), [MARKER])
        self.assertEqual(store.lock.id, encryption.read_head(copy.path).lock.id, "the backup itself is only read")

    def test_the_page_asks_before_a_plain_backup_joins_encrypted_records(self):
        backups.daily(self.data)
        self.turn_on()
        page = f"/settings/backups/data/{self.copy().name}"
        body = self.get(page)
        self.assertIn("This backup is not encrypted. Encrypt its records", body)
        seen = re.search(r'name="seen" value="([^"]+)"', body)[1]
        answer = self.post(page + "/restore", seen=seen)
        self.assertEqual(answer.status_code, 409)
        self.assertIn("Tick the box about encryption first", answer.get_data(as_text=True))
        self.assertEqual(self.post(page + "/restore", seen=seen, encryption_seen="yes").status_code, 302)
        self.assertEqual(self.names(), [MARKER])
        self.assertTrue(db.is_encrypted(self.file))


class PagesTest(EncryptedTestCase):
    def begin(self, **more):
        return self.post("/settings/encryption/start", password=GOOD, again=GOOD, understand="yes", **more)

    def kit(self, response):
        return re.search(r"data-secret-key>(DP1[-0-9A-Z]+)<", response.get_data(as_text=True))[1]

    def on(self, **more):
        self.shown = self.kit(self.begin())
        return self.post("/settings/encryption/on", last=self.shown[-5:].lower(), kept="yes", **more)

    def test_it_is_off_until_somebody_turns_it_on(self):
        self.assertFalse(store_.is_on(self.data))
        self.assertIn('href="/settings/encryption"', self.get("/settings"))
        body = self.get("/settings/encryption")
        self.assertIn("This is off.", body)
        self.assertIn("If you lose the password and the Secret Key, your records are gone.", body)

    def test_the_kit_comes_first_and_is_checked_against_the_paper(self):
        self.assertEqual(self.post("/settings/encryption/start", password=GOOD, again=GOOD).status_code, 422)
        self.assertEqual(self.post("/settings/encryption/start", password="short", again="short", understand="yes").status_code, 422)
        self.assertEqual(self.post("/settings/encryption/on", last="AAAAA", kept="yes").status_code, 422)
        response = self.begin()
        body, shown = response.get_data(as_text=True), self.kit(response)
        self.assertEqual((response.status_code, response.headers["Cache-Control"]), (201, "no-store"))
        self.assertIn("data-print", body)
        self.assertIn("lost for good", body)
        self.assertIn("write-here", body)
        self.assertNotIn(GOOD, body, "the kit never has the password")
        self.assertFalse(store_.is_on(self.data), "nothing is encrypted before the paper is checked")
        for typed in ({"last": "AAAAA", "kept": "yes"}, {"last": shown[-5:]}, {}):
            self.assertEqual(self.post("/settings/encryption/on", **typed).status_code, 422)
            self.assertFalse(store_.is_on(self.data))
        self.assertEqual(self.post("/settings/encryption/on", last=shown[-5:], kept="yes").status_code, 302)
        self.assertTrue(db.is_encrypted(self.file))
        self.assertEqual(self.names(), [MARKER])
        self.assertFalse(self.keys.exists(), "remembered only when ticked")
        self.assertIn("This is on.", self.get("/settings/encryption"))
        store_.close(self.data)
        store_.unlock(self.data, GOOD, encryption.read_secret(shown))

    def test_a_kit_can_be_dropped_and_does_not_wait_for_ever(self):
        shown = self.kit(self.begin())
        self.post("/settings/encryption/stop")
        self.assertEqual(self.post("/settings/encryption/on", last=shown[-5:], kept="yes").status_code, 422)
        shown = self.kit(self.begin())
        with mock.patch("dashboard.web.encryption_page.KIT_MINUTES", -1):
            self.assertIn("thrown away", self.post("/settings/encryption/on", last=shown[-5:], kept="yes").get_data(as_text=True))
        self.assertFalse(store_.is_on(self.data))

    def test_earlier_backups_are_encrypted_with_it_and_a_later_plain_one_is_pointed_out(self):
        backups.daily(self.data, self.extra)
        plain = next((self.data / "backups").glob("daily-*.db")).read_bytes()
        self.assertNotIn("failed", self.on().headers["Location"])
        self.assertEqual(self.holding(MARKER), [])
        (self.data / "backups" / "daily-2026-05-01.db").write_bytes(plain)
        self.assertIn("1 backup is not encrypted.", self.get("/settings/encryption"))
        self.post("/settings/encryption/copies")
        self.assertEqual(self.holding(MARKER), [])
        self.assertNotIn("not encrypted.</strong>", self.get("/settings/encryption"))

    def test_no_key_or_password_is_kept_or_logged(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        logging.getLogger().addHandler(handler)
        self.addCleanup(logging.getLogger().removeHandler, handler)
        self.on(remember="yes")
        self.post("/settings/encryption/kit", current=GOOD)
        self.post("/settings/encryption/password", current=GOOD, password=OTHER, again=OTHER)
        self.post("/settings/encryption/password", current=THIRD, password=OTHER, again=OTHER)
        backups.on_close(self.data, self.extra)
        write_report(self.data)
        store, history = db.store_for(self.file), "".join(json.dumps([list(r) for r in self.connect().execute(f"SELECT * FROM {t}")])
                                                          for t in ("core__audit", "core__settings", "core__password_log"))
        plain = self.shown.replace("-", "")
        for secret in (self.shown, plain, plain[3:], store._secret.hex(), store._key.hex(), GOOD, OTHER):
            for text in (history, stream.getvalue(), store.contents().decode("latin-1")):
                self.assertNotIn(secret, text)
            self.assertEqual(self.holding(secret, self.data, self.extra), [])
        for raw in (store._secret, store._key):
            self.assertFalse([p for p, data in self.raw_files(self.data, self.extra).items() if raw in data])
        self.assertEqual(len(self.holding(self.shown, self.keys)), 1, "only the file the household asked for has it")
        self.assertNotIn(self.shown, self.get("/settings/encryption"))
        what = [h["action"] for h in store_.history(self.connect())]
        self.assertEqual(what, ["encryption_password", "encryption_kit", "encryption_on"])

    def test_the_password_is_asked_for_each_change(self):
        self.on()
        for action in ("kit", "off", "password", "remember"):
            answer = self.post(f"/settings/encryption/{action}", current=OTHER, password=THIRD, again=THIRD)
            self.assertEqual(answer.status_code, 422, action)
            self.assertIn("not the password your records are encrypted with", answer.get_data(as_text=True))
        self.assertEqual(self.kit(self.post("/settings/encryption/kit", current=GOOD)), self.shown)
        self.assertEqual(self.post("/settings/encryption/remember", current=GOOD).status_code, 302)
        self.assertEqual(encryption.show_secret(encryption.remembered(self.keys, db.store_for(self.file).lock.id)), self.shown)
        self.post("/settings/encryption/remember", answer="forget")
        self.assertEqual(list(self.keys.iterdir()), [])
        self.assertEqual(self.post("/settings/encryption/off", current=GOOD).status_code, 302)
        self.assertFalse(store_.is_on(self.data))
        self.assertIn(MARKER, self.get("/t/people__people"))

    def test_an_owner_with_a_password_says_yes_first(self):
        from dashboard.core import users_password as passwords
        passwords.set_first(self.connect(), self.rosa, THIRD, THIRD)
        self.assertEqual(self.begin().status_code, 422)
        self.assertEqual(self.begin(by=self.rosa, owner_password=OTHER).status_code, 422)
        self.assertEqual(self.begin(by=self.leo, owner_password=THIRD).status_code, 422)
        self.assertEqual(self.begin(by=self.rosa, owner_password=THIRD).status_code, 201)

    def test_a_page_whose_change_did_not_reach_the_drive_says_so(self):
        self.on()
        with mock.patch.object(encryption.os, "replace", side_effect=OSError):
            answer = self.post("/t/people__people/new", name="Not yet")
        self.assertEqual(answer.status_code, 507)
        self.assertIn("could not be saved to the drive", answer.get_data(as_text=True))


class LockedProgramTest(FastKeys, TempDirTestCase):
    """The whole program over HTTP, started on encrypted records."""

    def setUp(self):
        super().setUp()
        self.data, self.keys = self.tmp / "data", self.tmp / "keys"
        shutil.copytree(ROOT / "modules" / "people", self.tmp / "modules" / "people")
        report = startup.prepare(self.data, self.tmp / "modules")
        with closing(db.connect(self.data / "dashboard.db")) as conn:
            settings.put(conn, "setup.done", True)
            records.Records(conn, records.build_registry(report.loaded)).create("people__people", {"name": MARKER})
        made = store_.make_keys(GOOD)
        self.secret = encryption.show_secret(made.secret)
        store_.turn_on(self.data, made)
        store_.close(self.data)
        self.addCleanup(store_.close, self.data)
        self.start()

    def start(self):
        self.fronts = []
        real = server.Front

        def noted(*args, **kwargs):
            self.fronts.append(real(*args, **kwargs))
            return self.fronts[-1]
        ready = threading.Event()
        with mock.patch.object(server, "Front", noted), mock.patch("builtins.print"):
            self.thread = threading.Thread(target=server.serve, daemon=True, kwargs=dict(
                data_dir=self.data, open_browser=False, ready=ready, modules_dir=self.tmp / "modules", keys_dir=self.keys))
            self.thread.start()
            self.assertTrue(ready.wait(90))
        self.addCleanup(self.stop)
        self.state, self.cookie = server.read_state(self.data), None
        self.cookie = self.ask(f"/?key={self.state.session}")[0].getheader("Set-Cookie").split(";")[0]

    def stop(self):
        if self.thread.is_alive():
            with mock.patch("builtins.print"):
                server.close_running(self.data)
                self.thread.join(60)
        self.assertFalse(self.thread.is_alive())

    def ask(self, path, form=None, **headers):
        connection = http.client.HTTPConnection("127.0.0.1", self.state.port, timeout=60)
        if self.cookie:
            headers["Cookie"] = self.cookie
        if form is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        connection.request("GET" if form is None else "POST", path, None if form is None else urllib.parse.urlencode(form), headers)
        response = connection.getresponse()
        body = response.read().decode("utf-8", "replace")
        connection.close()
        return response, body

    def token(self, path="/unlock"):
        return re.search(r'name="_csrf" value="([^"]+)"', self.ask(path)[1])[1]

    def open(self, password=GOOD, secret=None, **more):
        return self.ask("/unlock", {"_csrf": self.token(), "password": password,
                                    "secret": self.secret if secret is None else secret, **more})

    def test_locked_until_the_password_and_then_the_ordinary_program(self):
        for path in ("/", "/settings", "/t/people__people", "/help", "/settings/backups"):
            response, body = self.ask(path)
            self.assertEqual((response.status, response.getheader("Location")), (302, "/unlock"), path)
        response, body = self.ask("/unlock")
        self.assertEqual(response.status, 200)
        self.assertNotIn(MARKER, body)
        self.assertIn("script-src 'self'", response.getheader("Content-Security-Policy"))
        self.assertEqual(self.ask("/api/v1/me")[0].status, 503)
        self.assertEqual(self.ask("/api/ping")[0].status, 200)
        for password, secret, words in ((OTHER, None, "did not open the records"), (GOOD, "DP1-AAAAA", "mistyped"),
                                        (GOOD, encryption.show_secret(SECRET), "did not open the records")):
            response, body = self.open(password, secret)
            self.assertEqual(response.status, 422)
            self.assertIn(words, body)
            self.assertNotIn(password, body)
        self.assertEqual(self.open()[0].status, 302)
        self.assertIn(MARKER, self.ask("/t/people__people")[1])
        self.assertEqual(self.ask("/unlock")[0].getheader("Location"), "/")
        self.assertFalse(self.keys.exists())
        self.stop()
        self.assertFalse(any(MARKER.encode() in p.read_bytes() for p in self.data.rglob("*") if p.is_file()))
        self.assertTrue(list((self.data / "backups").glob("close-*.db")))

    def test_only_this_browser_and_this_page_can_try(self):
        self.assertEqual(self.ask("/unlock", {"password": GOOD, "secret": self.secret})[0].status, 400)
        token = self.token()
        self.assertEqual(self.ask("/unlock", {"_csrf": token}, Origin="http://elsewhere.example")[0].status, 403)
        self.assertEqual(self.ask("/unlock", Host="elsewhere.example")[0].status, 403)
        self.cookie = None
        response, body = self.ask("/unlock")
        self.assertEqual(response.status, 403)
        self.assertNotIn("_csrf", body)
        self.assertEqual(self.ask("/api/shutdown", {"token": "wrong"})[0].status, 403)

    def test_remembered_and_locked_again_by_hand_or_by_itself(self):
        self.assertEqual(self.open(remember="yes")[0].status, 302)
        page = {"_csrf": self.token("/settings/encryption")}
        self.ask("/settings/encryption/idle", {**page, "minutes": "10"})
        response, _ = self.ask("/settings/encryption/lock", page)
        self.assertEqual(response.getheader("Location"), "/unlock")
        self.assertTrue(store_.is_locked(self.data))
        self.assertEqual(self.ask("/t/people__people")[0].status, 302)
        self.assertEqual(self.ask("/t/people__people/new", {**page, "name": "Late"})[0].status, 409)
        body = self.ask("/unlock")[1]
        self.assertIn("It is remembered on this computer", body)
        self.assertNotIn(self.secret, body)
        self.assertEqual(self.open(OTHER, "")[0].status, 422)
        self.assertEqual(self.open(secret="")[0].status, 302)
        front = self.fronts[0]
        self.assertFalse(front.lock_if_unused())
        front.used -= 11 * 60
        self.ask("/api/ping")
        self.assertTrue(front.lock_if_unused(), "a program asking is not a person using it")
        self.assertTrue(store_.is_locked(self.data))
        self.stop()
        self.assertTrue(store_.is_locked(self.data))

    def test_a_damaged_file_says_what_to_do(self):
        file = self.data / "dashboard.db"
        file.write_bytes(file.read_bytes()[:-3])
        response, body = self.open()
        self.assertEqual(response.status, 422)
        self.assertIn("copy the newest file from the backups folder", body)

    def test_a_backup_put_in_place_by_hand_opens(self):
        self.open()
        copy = None
        for _ in range(200):  # the day's backup is made just after opening
            copy = next((self.data / "backups").glob("daily-*.db"), None)
            if copy:
                break
            threading.Event().wait(.05)
        self.stop()
        shutil.copy(copy, self.data / "dashboard.db")
        store_.unlock(self.data, GOOD, encryption.read_secret(self.secret))
        with closing(db.connect(self.data / "dashboard.db")) as conn:
            self.assertEqual(conn.execute("SELECT name FROM people__people").fetchone()[0], MARKER)
