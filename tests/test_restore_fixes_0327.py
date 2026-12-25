"""Tests for decision 0327: a way to a restore from setup, renamed copies listed, the time read from inside a copy, "0 (different)" kept, and a Mac's second copies moved safely to Application Support."""
import hashlib
import json
import os
import shutil
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import PurePosixPath
from unittest import mock

from support import TempDirTestCase
from dashboard.core import backups, db, restore, settings, startup
from dashboard.web.app import create_app
import load_example

PORT = 5327
BASE = f"http://127.0.0.1:{PORT}"
DAILY = "daily-2026-06-01.db"
MAC_HOME = PurePosixPath("/Users/example")


def prints(folder) -> dict:
    """Every file in a folder: its bytes and its change time."""
    return {p.name: (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
            for p in folder.iterdir() if p.is_file()}


def set_inside(path, moment: datetime | None) -> None:
    """Give a synthetic copy a known time inside, or (None) make it like one from before the time was kept."""
    with closing(sqlite3.connect(path)) as conn:
        if moment is None:
            conn.execute("DELETE FROM core__settings WHERE key = ?", (db.MADE_AT,))
        else:
            conn.execute("UPDATE core__settings SET value = ? WHERE key = ?",
                         (json.dumps(moment.astimezone().isoformat()), db.MADE_AT))
        conn.commit()


class NewComputerCase(TempDirTestCase):
    """A made-up household's daily copy, carried to a new computer that has not been set up."""

    def setUp(self):
        super().setUp()
        old = self.tmp / "old-computer"
        load_example.load("smith", old, today=date(2026, 6, 1))
        startup.prepare(old)
        backups.daily(old, today=date(2026, 6, 1))
        self.carried = old / "backups" / DAILY
        self.data = self.tmp / "new-computer"
        self.report = startup.prepare(self.data)
        self.folder = self.data / "backups"
        self.folder.mkdir(exist_ok=True)
        self.extra = self.tmp / "Application Support" / backups.MAC_FOLDER_NAME
        self.app = create_app("shutdown-token", lambda: None, self.report, data_dir=self.data,
                              session_key="session-key", extra_backup_dir=self.extra)
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=session-key", base_url=BASE)

    def page(self, path, status=200) -> str:
        response = self.client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, status, path)
        return response.get_data(as_text=True)

    def bring(self, name: str):
        shutil.copyfile(self.carried, self.folder / name)
        return self.folder / name

    def find(self, name: str):
        return restore.get({"data": self.folder}, "data", name)


class SetupLinkTests(NewComputerCase):
    def test_setup_offers_a_restore_and_settings_does_not_repeat_it(self):
        words = 'Moving from another computer? <a href="/settings/backups">Restore a backup instead</a>'
        self.assertIn(words, self.page("/setup"))
        self.assertNotIn("Moving from another computer?", self.page("/settings"))
        listing = self.page("/settings/backups")
        self.assertIn("Copy the backup file into the <code>backups</code> folder inside your data folder", listing)


class RenamedCopyTests(NewComputerCase):
    RENAMED = ["daily-2026-06-01 (1).db", "daily-2026-06-01(2).db", "daily-2026-06-01 2.db",
               "daily-2026-06-01 - Copy.db", "daily-2026-06-01 - Copy (2).db", "daily-2026-06-01 copy.db",
               "daily-2026-06-01 copy 3.db", "daily-2026-06-01 (copy).db", "close-20260601-101500 (1).db"]

    def test_renamed_copies_are_listed_beside_the_usual_names_and_open(self):
        for name in [DAILY, *self.RENAMED]:
            self.bring(name)
        found = {c.name: c for c in restore.find({"data": self.folder})}
        self.assertEqual(set(found), {DAILY, *self.RENAMED})
        self.assertFalse(found[DAILY].renamed)
        self.assertTrue(all(found[n].renamed for n in self.RENAMED))
        self.assertEqual(found["daily-2026-06-01 (1).db"].kind, "Daily")
        listing = self.page("/settings/backups")
        self.assertIn("daily-2026-06-01 (1).db (renamed copy)", listing)
        self.assertIn('href="/settings/backups/data/daily-2026-06-01%20%281%29.db"', listing)
        self.assertIn("Restore this backup", self.page("/settings/backups/data/daily-2026-06-01%20%281%29.db"))

    def test_a_renamed_copy_restores_as_any_other_and_is_not_changed(self):
        path = self.bring("daily-2026-06-01 (1).db")
        before = prints(self.folder)[path.name]
        address = "/settings/backups/data/daily-2026-06-01%20%281%29.db/restore"
        self.assertIn(f'action="{address}"', self.page(address.removesuffix("/restore")))
        done = self.client.post(address, base_url=BASE, data={"seen": self.find(path.name).stamp,
                                                              "_csrf": self.app.config["CSRF_TOKEN"]})
        self.assertEqual(done.status_code, 302)
        self.assertEqual(prints(self.folder)[path.name], before)
        with closing(db.connect(self.data / "dashboard.db")) as conn:
            self.assertGreater(conn.execute("SELECT COUNT(*) FROM people__people").fetchone()[0], 0)
            self.assertIsNone(settings.get(conn, db.MADE_AT), "the made time is true of the copy only")

    def test_other_names_stay_out(self):
        for name in ("dashboard.db", "daily-2026-06-01 (x).db", "daily-2026-06-01 notes.db", "daily (1).db",
                     "daily-2026-06-01 (1).db.partial", "other-2026-06-01 (1).db"):
            self.bring(name)
        self.assertEqual(restore.find({"data": self.folder}), [])
        self.assertIsNone(self.find("../daily-2026-06-01 (1).db"))

    def test_a_renamed_copy_is_never_cleared_out_nor_counted(self):
        self.bring("daily-2026-05-01 (1).db")
        for day in range(1, 21):
            self.bring(f"daily-2026-06-{day:02d}.db")
        backups.prune(self.folder)
        names = {p.name for p in self.folder.glob("daily-*.db")}
        self.assertIn("daily-2026-05-01 (1).db", names)
        self.assertEqual(len(names), backups.KEEP["daily"] + 1)


class TimeInsideTests(NewComputerCase):
    def test_a_new_copy_keeps_its_time_inside_and_the_records_in_use_do_not(self):
        started = datetime.now() - timedelta(seconds=1)
        path = backups.daily(self.data, today=date(2026, 6, 2))[0]
        moment, source = backups.made(path)
        self.assertEqual(source, "inside")
        self.assertTrue(started <= moment <= datetime.now() + timedelta(seconds=1), moment)
        with closing(db.connect(self.data / "dashboard.db")) as conn:
            self.assertIsNone(settings.get(conn, db.MADE_AT))

    def test_the_page_shows_the_time_inside_not_the_files_time(self):
        path = self.bring(DAILY)
        set_inside(path, datetime(2026, 6, 1, 14, 35))
        os.utime(path, (datetime(2027, 3, 4, 8, 0).timestamp(),) * 2)  # as a copy between computers does
        before = prints(self.folder)
        listing = self.page("/settings/backups")
        self.assertIn("1 June 2026 at 2:35 pm", listing)
        self.assertNotIn("March 2027", listing)
        self.assertIn("Backup made 1 June 2026 at 2:35 pm", self.page(f"/settings/backups/data/{DAILY}"))
        self.assertEqual(backups.latest(self.data), (DAILY, datetime(2026, 6, 1, 14, 35)))
        self.assertEqual(prints(self.folder), before)

    def test_newest_first_goes_by_the_time_inside(self):
        for name, day, file_day in (("daily-2026-06-03.db", 3, 1), ("daily-2026-06-02.db", 2, 9)):
            set_inside(self.bring(name), datetime(2026, 6, day, 9, 0))
            os.utime(self.folder / name, (datetime(2026, 6, file_day).timestamp(),) * 2)
        self.assertEqual([c.name for c in restore.find({"data": self.folder})],
                         ["daily-2026-06-03.db", "daily-2026-06-02.db"])

    def test_a_copy_from_before_shows_its_last_change_and_says_so(self):
        path = self.bring(DAILY)
        set_inside(path, None)
        with closing(sqlite3.connect(path)) as conn:
            for table, column in (("core__settings", "updated_at"), ("core__migrations", "applied_at")):
                conn.execute(f"UPDATE {table} SET {column} = '2026-05-30T01:00:00+00:00'")
            conn.execute("DELETE FROM core__audit")
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id) VALUES (?, 'person', "
                         "'create', 'people__people', 1)", (datetime(2026, 5, 31, 16, 20).astimezone().isoformat(),))
            conn.commit()
        copy = self.find(DAILY)
        self.assertEqual((copy.made, copy.made_from), (datetime(2026, 5, 31, 16, 20), "change"))
        listing = self.page("/settings/backups")
        self.assertIn('31 May 2026 at 4:20 pm <span class="muted">(last change in it)</span>', listing)
        self.assertIn("made before Dashboard Plus kept the time inside each copy", listing)
        self.assertIn(DAILY, listing)
        self.assertIn("Backup with changes up to 31 May 2026 at 4:20 pm",
                      self.page(f"/settings/backups/data/{DAILY}"))
        # Home's "Last backup" keeps the file's time for such a copy: the last change can be days before it.
        self.assertEqual(backups.latest(self.data)[1], datetime.fromtimestamp(path.stat().st_mtime))

    def test_an_unreadable_copy_falls_back_to_its_file_time(self):
        (self.folder / DAILY).write_bytes(b"not a database at all, " * 50)
        self.assertEqual(self.find(DAILY).made_from, "file")
        self.assertIn("(the file's own time)", self.page("/settings/backups").replace("&#39;", "'"))


class EmptyComputerTests(NewComputerCase):
    def test_an_empty_computer_keeps_the_0_different_column(self):
        self.bring(DAILY)
        text = self.page(f"/settings/backups/data/{DAILY}")
        table = text[text.index('id="compare"'):text.index("</table>", text.index('id="compare"'))]
        self.assertIn('<th scope="col">Now</th>', table)
        row = next(r for r in table.split("<tr>") if r.startswith("<td>People ") or "<td>People <" in r)
        self.assertIn('<td>0 <span class="muted">(different)</span></td>', row)


class SecondFolderPathTests(TempDirTestCase):
    def test_a_mac_uses_application_support_outside_the_data_folder(self):
        new = backups.default_extra_dir("darwin", MAC_HOME)
        self.assertEqual(new, MAC_HOME / "Library" / "Application Support" / "Dashboard Plus Backups")
        self.assertNotIn(MAC_HOME / "Library" / "Application Support" / "Dashboard Plus", new.parents)
        self.assertEqual(backups.earlier_extra_dir(new, "darwin", MAC_HOME),
                         MAC_HOME / ".local" / "share" / "dashboard-plus" / "backups")

    def test_windows_and_linux_are_as_before(self):
        home = PurePosixPath("/home/example")
        linux = backups.default_extra_dir("linux", home)
        self.assertEqual(linux, home / ".local" / "share" / "dashboard-plus" / "backups")
        self.assertIsNone(backups.earlier_extra_dir(linux, "linux", home))
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.tmp)}):
            self.assertEqual(backups.default_extra_dir("win32", home), self.tmp / "Dashboard Plus" / "backups")

    def test_another_second_folder_or_none_has_no_earlier_one(self):
        self.assertIsNone(backups.earlier_extra_dir(PurePosixPath("/Volumes/spare"), "darwin", MAC_HOME))
        self.assertIsNone(backups.earlier_extra_dir(None, "darwin", MAC_HOME))


class MacMoveTests(NewComputerCase):
    """The move itself, with made-up folders standing in for the hidden folder and Application Support."""

    def setUp(self):
        super().setUp()
        self.hidden = self.tmp / "hidden"
        with closing(db.connect(self.data / "dashboard.db")) as conn:
            self.own = backups.second_folder(conn, self.hidden).name
        backups.daily(self.data, self.hidden, today=date(2026, 6, 1))  # as the version before did
        self.old, self.new = self.hidden / self.own, self.extra / self.own
        self.before = prints(self.old)
        self.assertEqual(set(self.before), {DAILY})
        patch = mock.patch.object(backups, "earlier_extra_dir",
                                  side_effect=lambda extra: self.hidden if extra == self.extra else None)
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_first_copy_is_made_in_the_new_folder_then_the_old_ones_leave_the_list(self):
        self.assertIn("This computer", self.page("/settings/backups"))  # the old copy, until the new folder has one
        self.assertNotIn("earlier-copies", self.page("/settings/backups"))
        main = prints(self.folder)[DAILY]
        self.assertEqual(backups.daily(self.data, self.extra, today=date(2026, 6, 1)), [self.new / DAILY])
        self.assertEqual(prints(self.folder)[DAILY], main, "today's copy in the data folder is left alone")
        self.assertEqual(prints(self.old), self.before)
        self.assertEqual(backups.daily(self.data, self.extra, today=date(2026, 6, 1)), [], "once only")
        status = backups.status(self.data)
        self.assertEqual((status["main"]["file"], status["second"]["state"]), (DAILY, "ok"))
        with closing(db.connect(self.data / "dashboard.db")) as conn:
            self.assertEqual(restore.folders(self.data, self.extra, conn)["computer"], self.new)
        text = self.page("/settings/backups")
        self.assertEqual(text.count("<td>This computer</td>"), 1)
        self.assertIn("1 older copy is no longer listed here, but still on this Mac. Nothing was deleted.", text)
        self.assertIn(f"~/.local/share/dashboard-plus/backups/{self.own}", text)
        self.assertNotIn(str(self.tmp), text)

    def test_later_backups_never_clear_out_the_old_folder(self):
        for day in range(2, 22):
            backups.daily(self.data, self.extra, today=date(2026, 6, day))
        self.assertEqual(backups.count_copies(self.new), backups.KEEP["daily"])
        self.assertEqual(prints(self.old), self.before)

    def test_a_new_folder_that_cannot_be_written_is_said_and_everything_keeps_working(self):
        self.extra.parent.mkdir(parents=True)
        self.extra.write_text("in the way", encoding="utf-8")
        with self.assertLogs("dashboard.backups", "WARNING"):
            self.assertEqual(backups.daily(self.data, self.extra, today=date(2026, 6, 1)), [])
        second = backups.status(self.data)["second"]
        self.assertEqual(second["state"], "failed")
        self.assertIn("last_ok", second)
        text = self.page("/settings/backups")
        self.assertIn("has a new folder, but nothing could be put in it: the folder could not be written to", text)
        self.assertIn("<td>This computer</td>", text)
        self.assertIn("the last one failed", self.page("/settings/home"))
        self.assertIn("Restore this backup", self.page(f"/settings/backups/computer/{DAILY}"))
        with self.assertLogs("dashboard.backups", "WARNING"):
            made = backups.daily(self.data, self.extra, today=date(2026, 6, 2))
        self.assertEqual([p.parent for p in made], [self.folder], "the data folder's copy is still made")
        self.extra.unlink()
        backups.daily(self.data, self.extra, today=date(2026, 6, 2))  # tried again, and now it works
        self.assertEqual(backups.status(self.data)["second"]["state"], "ok")
        self.assertEqual(prints(self.old), self.before)

    def test_a_household_with_the_second_copy_off_gets_none(self):
        with closing(db.connect(self.data / "dashboard.db")) as conn:
            settings.put(conn, "backups.second_copy", False)
        self.assertEqual(backups.daily(self.data, self.extra, today=date(2026, 6, 1)), [])
        self.assertFalse(self.extra.exists())
        self.assertIn("<td>This computer</td>", self.page("/settings/backups"))
