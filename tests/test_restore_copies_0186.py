"""Tests for the backup list and a copy's preview (decision 0186): the household's dates, newest first, read-only, private counts, refusals, no helper and no path."""
import json
import shutil
import sqlite3
from contextlib import closing
from datetime import date, datetime

from support import TempDirTestCase
from dashboard.core import backups, db, helpers, settings
from dashboard.web.app import create_app
from test_module_medicine_doses import AMOUNT, SECRET, DoseTestCase
from test_restore import BASE, PORT, RestoreTestCase, fingerprint

FIRST = "daily-2026-06-01.db"
LATER = "daily-2026-06-08.db"


def made_at(path, moment: datetime) -> None:
    """Give a copy a known 'made' time (kept inside it, decision 0327), so the words on the page can be checked."""
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("UPDATE core__settings SET value = ? WHERE key = ?", (json.dumps(moment.astimezone().isoformat()), db.MADE_AT))
        conn.commit()


class BackupCopiesCase(RestoreTestCase):
    """The made-up Smith household: one daily copy from 1 June, a later one from 8 June in both places."""

    def setUp(self):
        super().setUp()
        self.extra = self.tmp / "computer-copy"
        conn = db.connect(self.data / "dashboard.db")
        try:
            settings.put(conn, "backups.second_copy", True)  # the examples switch it off
            self.folder = backups.second_folder(conn, self.extra)
        finally:
            conn.close()
        backups.daily(self.data, self.extra, today=date(2026, 6, 8))
        made_at(self.backup, datetime(2026, 6, 1, 14, 35))
        for folder in (self.data / "backups", self.folder):
            made_at(folder / LATER, datetime(2026, 6, 8, 9, 5))
        app = create_app("shutdown-token", lambda: None, self.report, data_dir=self.data, session_key="session-key",
                         extra_backup_dir=self.extra)
        app.config["PORT"] = PORT
        self.client = app.test_client()
        self.client.get("/?key=session-key", base_url=BASE)

    def page(self, path, status=200):
        response = self.client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, status, path)
        return response.get_data(as_text=True)

    def tampered_copy(self, name: str, sql: str) -> None:
        target = self.data / "backups" / name
        shutil.copyfile(self.backup, target)
        conn = sqlite3.connect(target)
        try:
            conn.execute(sql)
            conn.commit()
        finally:
            conn.close()


class ListTests(BackupCopiesCase):
    def test_newest_first_in_the_households_date_order_with_size_and_check_in_words(self):
        text = self.page("/settings/backups")
        rows = text[text.index('id="backups"'):].split("<tr>")[2:]
        self.assertEqual(len(rows), 3)
        self.assertIn("8 June 2026 at 9:05 am", rows[0])
        self.assertIn("8 June 2026 at 9:05 am", rows[1])
        self.assertIn("1 June 2026 at 2:35 pm", rows[2])
        self.assertEqual(sorted(["Data folder" in rows[0], "Data folder" in rows[1]]), [False, True])
        self.assertIn("This computer", rows[0] + rows[1])
        for row in rows:
            self.assertIn("Check passed", row)
            self.assertRegex(row, r"<td>\d+(\.\d)? (KB|MB)</td>")
            self.assertIn("Daily", row)

    def test_a_month_first_household_reads_the_month_first(self):
        conn = db.connect(self.data / "dashboard.db")
        try:
            settings.put(conn, "household.country", "United States")
        finally:
            conn.close()
        text = self.page("/settings/backups")
        self.assertIn("June 1, 2026 at 2:35 pm", text)
        self.assertIn("Backup made June 1, 2026 at 2:35 pm", self.page(f"/settings/backups/data/{FIRST}"))


class PreviewTests(BackupCopiesCase):
    def test_counts_in_this_copy_beside_now(self):
        text = self.page(f"/settings/backups/data/{FIRST}")
        self.assertIn("Check passed.", text)
        table = text[text.index('id="compare"'):text.index("</table>", text.index('id="compare"'))]
        self.assertIn("In this backup", table)
        row = next(r for r in table.split("<tr>") if "(People)" in r and "People" in r.split("<span")[0])
        self.assertIn(f"<td>{self.people_then}</td>", row)
        self.assertIn(f"<td>{self.people_then + 1} <span class=\"muted\">(different)</span></td>", row)

    def test_looking_at_copies_never_changes_them(self):
        files = [self.backup, self.data / "backups" / LATER, self.folder / LATER]
        before = {p: (fingerprint(p), p.stat().st_mtime_ns) for p in files}
        siblings = {p.name for f in (self.data / "backups", self.folder) for p in f.iterdir()}
        self.page("/settings/backups")
        for path in (f"/settings/backups/data/{FIRST}", f"/settings/backups/data/{LATER}",
                     f"/settings/backups/computer/{LATER}"):
            self.page(path)
        for path, (digest, mtime) in before.items():
            self.assertEqual(fingerprint(path), digest, path.name)
            self.assertEqual(path.stat().st_mtime_ns, mtime, path.name)
        after = {p.name for f in (self.data / "backups", self.folder) for p in f.iterdir()}
        self.assertEqual(after, siblings)  # no -journal, -wal or -shm file was left beside a copy

    def test_a_damaged_copy_says_so_and_shows_nothing_of_it(self):
        (self.data / "backups" / "daily-2026-06-09.db").write_bytes(self.backup.read_bytes()[:5000])
        self.assertIn("Cannot use this copy", self.page("/settings/backups"))
        text = self.page("/settings/backups/data/daily-2026-06-09.db")
        self.assertIn("This copy is damaged, so it cannot be used. Try another copy.", text)
        self.assertNotIn('id="compare"', text)
        self.assertNotIn("Restore this backup", text)

    def test_a_copy_from_a_newer_version_says_so_and_shows_nothing_of_it(self):
        self.tampered_copy("daily-2026-06-10.db", "INSERT INTO core__migrations VALUES "
                                                  "('core', 999, 'later', 'x', '2027-01-01')")
        text = self.page("/settings/backups/data/daily-2026-06-10.db")
        self.assertIn("This copy was made by a newer version of Dashboard Plus. Update Dashboard Plus first", text)
        self.assertNotIn('id="compare"', text)
        self.assertNotIn("Restore this backup", text)


class PrivacyTests(BackupCopiesCase):
    def test_no_folder_path_or_folder_name_is_on_either_page(self):
        for path in ("/settings/backups", f"/settings/backups/data/{FIRST}", f"/settings/backups/computer/{LATER}"):
            text = self.page(path)
            for hidden in (str(self.tmp), self.tmp.name, self.folder.name, "computer-copy", str(self.data)):
                self.assertNotIn(hidden, text, path)

    def test_a_helper_key_opens_neither_page(self):
        conn = db.connect(self.data / "dashboard.db")
        try:
            _, key = helpers.issue(conn, self.data, "Backup reader", "read", ["people"])
        finally:
            conn.close()
        stranger = self.client.application.test_client()  # a helper has a key, never the household's page cookie
        for path in ("/settings/backups", f"/settings/backups/data/{FIRST}", "/api/v1/settings/backups",
                     f"/api/v1/backups/data/{FIRST}"):
            response = stranger.get(path, base_url=BASE, headers={"Authorization": f"Bearer {key}"})
            self.assertNotEqual(response.status_code, 200, path)
            text = response.get_data(as_text=True)
            self.assertNotIn(FIRST, text, path)
            self.assertNotIn("Check passed", text, path)


class PrivateListTests(DoseTestCase):
    def test_a_private_list_shows_how_many_in_the_copy_and_never_what(self):
        self.dose(at="2026-11-19T08:00:00", amount=AMOUNT, unit="drop")
        self.dose(at="2026-11-19T18:30:00")
        backups.daily(self.data, today=date(2026, 11, 19))
        self.dose(at="2026-11-20T08:00:00")
        client = self.client()
        listing = self.page("/settings/backups", client)
        self.assertIn("Check passed", listing)
        text = self.page("/settings/backups/data/daily-2026-11-19.db", client)
        table = text[text.index('id="compare"'):]
        row = next(r for r in table.split("<tr>") if "Medicine doses" in r)
        self.assertIn("<td>2</td>", row)
        self.assertIn("<td>3 <span class=\"muted\">(different)</span></td>", row)
        for private in (SECRET, AMOUNT, "7.25 drops", "Rosa Garcia", "Maria Garcia"):
            self.assertNotIn(private, text)
