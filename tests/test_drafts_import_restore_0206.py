"""Tests for decision 0206: Lane B's spreadsheet import and restore drafts as regression checks: a name repeated in one file or already waiting on Review is held back like one already in the list, and a backup restored onto a new computer before setup, beside a damaged copy, brings the household back with Undo."""
import hashlib
import shutil
from datetime import date

from support import TempDirTestCase
import test_csv_import as csv_tests
from dashboard.core import backups, db, helpers, restore, settings, startup
from dashboard.web.app import create_app
import load_example

PORT = 5150
BASE = f"http://127.0.0.1:{PORT}"


def fingerprint(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ImportRepeatTests(csv_tests.CsvImportTests):
    """CSV import ACCEPTANCE 8 ("two identical input rows are flagged") and 11 (the same file imported twice).
    Its set-up and steps are test_csv_import's; that file's own tests are not run a second time here."""

    def staged_rows(self):
        return [r[0] for r in self.conn.execute("SELECT source_row FROM core__proposals ORDER BY id")]

    def test_a_name_repeated_in_one_file_is_held_back_unless_added_anyway(self):
        _response, page = self.check("name,quantity\nFlour,1\n flour ,2\nSugar,1\nFLOUR,3\n")
        words = csv_tests.plain(page)
        self.assertIn("4 rows ready", words)
        self.assertIn("Row 3: Already in this file on row 2: Flour — adding this makes a second one.", words)
        self.assertIn("Row 5: Already in this file on row 2: Flour — adding this makes a second one.", words)
        self.assertNotIn("Row 2: Already", words)
        self.assertIn("Send 2 rows to Review", words)
        self.go(page)
        self.assertEqual(self.staged_rows(), [2, 4], "the first Flour and Sugar only")
        self.conn.execute("DELETE FROM core__proposals")
        self.conn.execute("DELETE FROM core__helper_batches")
        _response, page = self.check("name,quantity\nFlour,1\nflour,2\n", {"add_3": "1"})
        self.go(page, add_3="1")
        self.assertEqual(self.staged_rows(), [2, 3], "Add anyway sends the repeat as well")

    def test_the_same_name_under_another_place_is_not_a_repeat(self):
        _response, page = self.check("name,inside\nBottom shelf,Garage\nBottom shelf,Kitchen › Pantry\n",
                                     table="stock__places")
        self.assertNotIn("Already in this file", csv_tests.plain(page))
        self.assertIn("Send 2 rows to Review", csv_tests.plain(page))

    def test_the_same_file_twice_is_held_back_while_the_first_waits_on_review(self):
        text = "name,quantity\nSugar,1\nSalt,2\n"
        _response, page = self.check(text)
        self.go(page)
        self.assertEqual(self.count("core__proposals"), 2)
        _response, page = self.check(text)
        words = csv_tests.plain(page)
        self.assertIn("Row 2: Already waiting on Review: Sugar — adding this makes a second one.", words)
        self.assertIn("Row 3: Already waiting on Review: Salt — adding this makes a second one.", words)
        response = self.go(page)
        self.assertIn("No rows are chosen to send", csv_tests.plain(response.get_data(as_text=True)))
        self.assertEqual(self.count("core__proposals"), 2, "nothing is staged twice")
        # Once the first rows are rejected, the names are free again; once accepted, they are in the list.
        self.conn.execute("UPDATE core__proposals SET status = 'rejected'")
        _response, page = self.check(text)
        self.assertNotIn("Already", csv_tests.plain(page))


for _name in [n for n in dir(csv_tests.CsvImportTests) if n.startswith("test")]:
    setattr(ImportRepeatTests, _name, None)  # the loader skips a name that is not a method


class NewComputerRestoreTests(TempDirTestCase):
    """Restore NEW_COMPUTER_DRILL.md and ACCEPTANCE 3 to 5: a backup carried to a new computer that has not been set
    up, restored from the backups page, beside a damaged copy that offers no restore."""

    def setUp(self):
        super().setUp()
        old = self.tmp / "old-computer"
        load_example.load("smith", old, today=date(2026, 6, 1))
        startup.prepare(old)
        conn = db.connect(old / "dashboard.db")
        try:
            self.people_then = conn.execute("SELECT COUNT(*) FROM people__people WHERE deleted_at IS NULL").fetchone()[0]
            self.details_then = conn.execute("SELECT COUNT(*) FROM people__important_info").fetchone()[0]
            _helper, self.old_key = helpers.issue(conn, old, "Receipt helper", "read", ["people"])
        finally:
            conn.close()
        backups.daily(old, today=date(2026, 6, 1))
        self.carried = old / "backups" / "daily-2026-06-01.db"
        self.new = self.tmp / "new-computer"
        report = startup.prepare(self.new)
        (self.new / "backups").mkdir(exist_ok=True)
        shutil.copyfile(self.carried, self.new / "backups" / self.carried.name)
        self.carried_print = fingerprint(self.new / "backups" / self.carried.name)
        self.app = create_app("shutdown-token", lambda: None, report, data_dir=self.new, session_key="session-key")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=session-key", base_url=BASE)

    def get(self, path):
        return self.client.get(path, base_url=BASE)

    def post(self, path, data=None):
        return self.client.post(path, data=dict(data or {}, _csrf=self.app.config["CSRF_TOKEN"]), base_url=BASE)

    def count(self, sql):
        conn = db.connect(self.new / "dashboard.db")
        try:
            return conn.execute(sql).fetchone()[0]
        finally:
            conn.close()

    def test_a_carried_backup_is_restored_before_setup_and_undo_returns_to_the_empty_start(self):
        conn = db.connect(self.new / "dashboard.db")
        try:
            self.assertFalse(settings.get(conn, "setup.done", False), "the new computer has not been set up")
        finally:
            conn.close()
        self.assertEqual(self.get("/").headers.get("Location"), "/setup", "Home asks the setup questions first")
        listed = self.get("/settings/backups")
        self.assertEqual(listed.status_code, 200, "the backups page opens before setup")
        self.assertIn(f"/settings/backups/data/{self.carried.name}", listed.get_data(as_text=True))
        preview = self.get(f"/settings/backups/data/{self.carried.name}").get_data(as_text=True)
        self.assertIn("Check passed", preview)
        self.assertIn(f"<td>{self.people_then}</td>", preview)
        seen = restore.get({"data": self.new / "backups"}, "data", self.carried.name).stamp
        done = self.post(f"/settings/backups/data/{self.carried.name}/restore", {"seen": seen})
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.count("SELECT COUNT(*) FROM people__people WHERE deleted_at IS NULL"), self.people_then)
        self.assertEqual(self.count("SELECT COUNT(*) FROM people__important_info"), self.details_then,
                         "private details are in a backup")
        self.assertEqual(self.get("/").status_code, 200, "Home opens: the setup questions are not asked again")
        # Helper keys never travel in a backup: the old computer's key opens nothing here.
        me = self.client.get("/api/v1/me", base_url=BASE, headers={"Authorization": f"Bearer {self.old_key}"})
        self.assertEqual(me.status_code, 401)
        self.assertEqual(fingerprint(self.new / "backups" / self.carried.name), self.carried_print,
                         "the carried backup file is never changed")
        undone = self.post("/settings/backups/undo")
        self.assertEqual(undone.status_code, 200)
        self.assertEqual(self.count("SELECT COUNT(*) FROM people__people"), 0)

    def test_a_damaged_copy_beside_it_offers_no_restore_and_the_good_one_still_does(self):
        damaged = self.new / "backups" / "daily-2026-06-02.db"
        damaged.write_bytes(self.carried.read_bytes()[:5000])
        listed = self.get("/settings/backups").get_data(as_text=True)
        self.assertIn(damaged.name, listed)
        self.assertIn(self.carried.name, listed)
        text = self.get(f"/settings/backups/data/{damaged.name}").get_data(as_text=True)
        self.assertIn("Cannot restore this copy", text)
        self.assertNotIn("Restore this backup", text)
        refused = self.post(f"/settings/backups/data/{damaged.name}/restore", {"seen": "anything"})
        self.assertGreaterEqual(refused.status_code, 400)
        self.assertEqual(self.count("SELECT COUNT(*) FROM people__people"), 0, "nothing was changed")
        self.assertIsNone(restore.journal(self.new))
        good = self.get(f"/settings/backups/data/{self.carried.name}").get_data(as_text=True)
        self.assertIn("Restore this backup", good)
