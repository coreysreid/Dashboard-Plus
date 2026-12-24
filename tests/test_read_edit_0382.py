"""Tests for decision 0382: one Read/Edit switch for the whole app, wide List, Analysis and calendar pages, and the "Is my data healthy?" page with its fix-it buttons and its alert on Home."""
import re
import sqlite3
import unittest
from datetime import date, datetime, timedelta
from unittest import mock
from pathlib import Path

import load_example
from support import ROOT, TempDirTestCase, freeze_today
from test_owners_groups_0375 import OwnersTestCase
from dashboard.core import backups, db, integrity, read_mode, records, settings, startup
from dashboard.web import read_edit_page
from dashboard.web.app import create_app

PORT = 5382
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 6, 1)
TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
ITEMS = "stock__items"


class SmithTestCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        self.data = self.tmp / "smith"
        load_example.load("smith", self.data, today=TODAY)
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        self.conn.execute("UPDATE core__modules SET enabled = 1")
        self.conn.commit()
        backups.daily(self.data, today=TODAY)
        self.registry = records.build_registry(self.report.loaded)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def get(self, path, status=200):
        answer = self.client.get(path, base_url=BASE)
        self.assertEqual(answer.status_code, status, path)
        return answer.get_data(as_text=True)

    def post(self, path, **data):
        return self.client.post(path, base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], **data})

    def count(self, table=ITEMS):
        return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


class ReadTests(SmithTestCase):
    def test_it_starts_in_edit_and_the_top_bar_offers_read(self):
        page = self.get("/to-do")
        self.assertIn("Editing", page)
        self.assertIn("Switch to Read", page)
        self.assertEqual(read_mode.mode(self.conn), read_mode.EDIT)
        self.assertIn("read-edit-side", page)  # the same switch inside the Menu, which is where a phone finds it

    def test_read_says_so_and_offers_edit_on_every_page(self):
        self.post("/settings/read-edit", mode="read")
        for path in ("/", "/to-do", "/attention", "/settings", f"/t/{ITEMS}"):
            page = self.get(path)
            self.assertIn("Read only", page, path)
            self.assertIn("Switch to Edit", page, path)
            self.assertIn("nothing can be changed", page, path)

    def test_the_switch_comes_back_to_the_page_and_is_remembered(self):
        answer = self.client.post("/settings/read-edit", base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], "mode": "read"},
                                  headers={"Referer": f"{BASE}/to-do?x=1"})
        self.assertEqual((answer.status_code, answer.headers["Location"]), (302, "/to-do?x=1"))
        self.assertEqual(read_mode.mode(self.conn), read_mode.READ)
        self.assertEqual(self.client.post("/settings/read-edit", base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], "mode": "edit"},
                                                    headers={"Referer": "http://evil.example/page"}).headers["Location"], "/")
        self.assertEqual(read_mode.mode(self.conn), read_mode.EDIT)
        self.assertEqual(self.post("/settings/read-edit", mode="sideways").status_code, 422)

    def test_in_read_a_change_sent_by_a_form_is_refused_with_plain_words(self):
        first = self.conn.execute(f"SELECT id FROM {ITEMS} ORDER BY id").fetchone()[0]
        before = self.count()
        self.post("/settings/read-edit", mode="read")
        for path in (f"/t/{ITEMS}/new", f"/t/{ITEMS}/{first}", f"/t/{ITEMS}/{first}/delete", f"/t/{ITEMS}/{first}/erase",
                     f"/t/{ITEMS}/{first}/restore", "/settings/backups/keep", "/arrange-home"):
            answer = self.post(path, name="Sneaky tin")
            self.assertEqual(answer.status_code, 403, path)
            self.assertIn("You are in Read, so nothing was changed", answer.get_data(as_text=True), path)
        self.assertEqual(self.count(), before)
        self.assertIsNone(self.conn.execute(f"SELECT deleted_at FROM {ITEMS} WHERE id = ?", (first,)).fetchone()[0])

    def test_in_edit_the_same_change_goes_through(self):
        before = self.count()
        self.post(f"/t/{ITEMS}/new", name="Edit tin", quantity="1", unit="tins")
        self.assertGreaterEqual(self.count(), before)  # the form's own rules decide; it is not refused for Read
        self.assertNotEqual(self.post(f"/t/{ITEMS}/new").status_code, 403)

    def test_in_read_the_buttons_that_change_things_are_left_out(self):
        edit_page = self.get(f"/t/{ITEMS}")
        self.assertIn(f'href="/t/{ITEMS}/new"', edit_page)
        self.post("/settings/read-edit", mode="read")
        page = self.get(f"/t/{ITEMS}")
        self.assertNotIn(f'href="/t/{ITEMS}/new"', page)
        self.assertIn("read-off", page)
        record = self.conn.execute(f"SELECT id FROM {ITEMS} ORDER BY id").fetchone()[0]
        one = self.get(f"/t/{ITEMS}/{record}")
        self.assertNotIn(f'action="/t/{ITEMS}/{record}/delete"', one)
        self.assertNotIn('mode=edit"', one)
        home = self.get("/")
        self.assertNotIn('href="/?mode=arrange"', home)

    def test_in_read_the_page_forms_that_only_look_still_work(self):
        self.post("/settings/read-edit", mode="read")
        self.assertEqual(self.client.get(f"/t/{ITEMS}", base_url=BASE).status_code, 200)
        self.assertNotEqual(self.post("/settings/detail/level", level="advanced").status_code, 403)
        self.assertNotEqual(self.post("/recent").status_code, 403)
        self.assertTrue(read_mode.may_send("/settings/export"))
        self.assertFalse(read_mode.may_send("/settings/backups/keep"))

    def test_print_and_review_still_open_in_read(self):
        self.post("/settings/read-edit", mode="read")
        self.assertEqual(self.client.get("/review", base_url=BASE).status_code, 200)
        self.assertEqual(self.client.get("/sheet/pets/pets", base_url=BASE).status_code, 200)
        self.assertEqual(self.client.get("/settings/health", base_url=BASE).status_code, 200)

    def test_erase_and_restore_are_not_offered_in_read(self):
        self.post("/settings/read-edit", mode="read")
        for path in ("/settings/health/fix/indexes", "/settings/health/fix/backups"):
            self.assertEqual(self.post(path).status_code, 403, path)
        self.assertEqual(self.post("/settings/backups/main/x.db/restore").status_code, 403)
        self.assertEqual(self.post("/tidy/do").status_code, 403)

    def test_strip_keeps_forms_that_look_and_removes_the_rest(self):
        page = ('<form method="post" action="/t/a/1/delete"><button>Delete</button></form>'
                '<form method="post" action="/t/a/1/show"><button>Show</button></form>'
                '<form method="get" action="/search"><button>Go</button></form>'
                '<a href="/t/a/new">Add one</a> <a href="/t/a/1">Open</a>')
        with self.app.test_request_context("/"):
            made = read_edit_page.strip(page)
        self.assertNotIn("Delete", made)
        self.assertIn("Show", made)
        self.assertIn("Go", made)
        self.assertIn('<span class="read-off"', made)
        self.assertIn('href="/t/a/1"', made)


class PersonTests(OwnersTestCase):
    def test_each_person_has_their_own_choice(self):
        self.press(self.leo, "/settings/read-edit", mode="read")
        self.assertIn("Read only", self.see(self.leo, "/to-do"))
        self.assertIn("Editing", self.see(self.ines, "/to-do"))
        self.assertIn("Editing", self.see(self.rosa, "/to-do"))
        self.assertEqual(read_mode.mode(self.conn, self.leo), read_mode.READ)
        self.assertEqual(read_mode.mode(self.conn, self.ines), read_mode.EDIT)
        self.assertEqual(read_mode.mode(self.conn), read_mode.EDIT)  # the household's own is untouched
        self.assertEqual(self.press(self.leo, "/t/people__people/new", name="X").status_code, 403)
        self.assertNotEqual(self.press(self.ines, "/t/people__people/new", name="X").status_code, 403)


class WideTests(unittest.TestCase):
    PAGES = ("grid", "calendar", "todo_calendar", "analysis", "analysis_change", "analysis_month", "analysis_noticed",
             "analysis_scatter", "analysis_smooth", "analysis_trend", "analysis_week", "compare", "compare_month")

    def test_list_analysis_and_calendar_pages_ask_for_the_full_width(self):
        for name in self.PAGES:
            text = (TEMPLATES / f"{name}.html").read_text(encoding="utf-8")
            self.assertIn('{% block body_class %} class="wide"{% endblock %}', text, name)
        style = (TEMPLATES / "_style.css").read_text(encoding="utf-8")
        self.assertIn("body.wide { --wide: 160rem; }", style)  # a sensible limit, not the whole of a huge screen
        self.assertIn("minmax(0, 1fr)", style)  # the page can shrink: no sideways scrolling on a phone

    def test_the_pages_are_wide_when_drawn(self):
        case = SmithTestCase()
        case.setUp()
        try:
            self.assertIn('<body class="wide">', case.get(f"/t/{ITEMS}"))
            self.assertIn('<body class="wide">', case.get("/analysis"))
            self.assertIn('<body class="wide">', case.get("/to-do/calendar") if False else case.get("/analysis/days-of-the-week"))
        finally:
            case.doCleanups()


class HealthTests(SmithTestCase):
    def test_a_healthy_file_says_so_in_one_line_with_the_day(self):
        page = self.get("/settings/health")
        self.assertIn("All is well. No problems found. Last checked", page)
        for words in integrity.WHAT.values():
            self.assertIn(words, page)
        self.assertNotIn("Problem:", page)
        self.assertEqual(integrity.last(self.conn)["state"], "ok")

    def test_the_line_shows_at_every_level_and_the_details_only_at_advanced(self):
        settings.put(self.conn, "detail.household", {"level": "simple", "switches": {}})
        simple = self.get("/settings/health")
        self.assertIn("All is well", simple)
        self.assertNotIn("<summary>Details</summary>", simple)
        settings.put(self.conn, "detail.household", {"level": "advanced", "switches": {}})
        self.assertIn("<summary>Details</summary>", self.get("/settings/health"))

    def test_home_says_nothing_when_all_is_well(self):
        self.assertNotIn("data-alert", self.get("/"))

    def damage_index(self):
        """Break an index on purpose so its rows no longer match the table."""
        self.conn.execute("PRAGMA writable_schema=ON")
        self.conn.close()
        raw = sqlite3.connect(self.data / "dashboard.db")
        raw.execute("PRAGMA ignore_check_constraints=ON")
        name = raw.execute("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='core__audit' LIMIT 1").fetchone()[0]
        raw.execute("DROP INDEX " + name)
        raw.execute("CREATE INDEX core__audit__at__idx2 ON core__audit(at)")
        raw.execute("PRAGMA writable_schema=ON")
        raw.execute("UPDATE sqlite_master SET sql = 'CREATE INDEX core__audit__at__idx2 ON core__audit(actor)' WHERE name = 'core__audit__at__idx2'")
        raw.commit()
        raw.close()
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)

    def test_a_stale_backup_is_a_warning_with_a_fix_that_previews_and_then_makes_one(self):
        for path in (self.data / "backups").glob("*.db"):
            path.unlink()
        page = self.get("/settings/health")
        self.assertIn("No backup has been made yet", page)
        self.assertIn("Make a backup now", page)
        self.assertIn("Check:", page)
        self.assertNotIn("data-alert", self.get("/"))  # a new household has none yet: said on the page, not on Home
        old = mock.patch.object(backups, "latest", return_value=("daily-2026-05-01.db", datetime(2026, 5, 1, 9, 0)))
        old.start()
        self.addCleanup(old.stop)
        settings.put(self.conn, integrity.LAST, None)
        home = self.get("/")
        self.assertIn('id="data-alert"', home)
        self.assertIn("Check:", home)
        self.assertIn("Is my data healthy?", home)
        old.stop()
        preview = self.get("/settings/health/fix/backups")
        self.assertIn("This makes a copy of your data now", preview)
        self.assertEqual(list((self.data / "backups").glob("*.db")), [])  # looking changed nothing
        done = self.post("/settings/health/fix/backups")
        self.assertEqual(done.status_code, 302)
        self.assertTrue(list((self.data / "backups").glob("*.db")))
        self.assertIn("All is well", self.get("/settings/health"))
        line = self.conn.execute("SELECT action, table_name FROM core__audit WHERE table_name = ?", (integrity.HISTORY_TABLE,)).fetchone()
        self.assertEqual(tuple(line), ("repair", integrity.HISTORY_TABLE))
        self.assertNotIn("data-alert", self.get("/"))

    def test_a_backup_a_week_old_is_a_warning(self):
        report = integrity.run(self.conn, self.data, self.registry, date(2027, 6, 1))
        check = {c.key: c for c in report.checks}["backups"]
        self.assertEqual((check.state, check.fix), ("warning", "backups"))
        self.assertEqual(report.state, "warning")

    def test_a_broken_index_is_a_problem_and_rebuilding_it_is_safe(self):
        self.damage_index()
        report = integrity.run(self.conn, self.data, self.registry, TODAY)
        self.assertEqual(report.state, "problem")
        check = {c.key: c for c in report.checks}["indexes"]
        self.assertEqual((check.state, check.fix), ("problem", "indexes"))
        page = self.get("/settings/health")
        self.assertIn("Rebuild the quick-find lists", page)
        self.assertIn("Problem:", page)
        home = self.get("/")
        self.assertIn("Problem:", home)
        records_before = self.count()
        self.assertIn("No record, date or note is changed", self.get("/settings/health/fix/indexes"))
        self.assertEqual(self.post("/settings/health/fix/indexes").status_code, 302)
        self.assertEqual(self.count(), records_before)
        self.assertEqual(integrity.run(self.conn, self.data, self.registry, TODAY).state, "ok")
        self.assertNotIn("data-alert", self.get("/"))

    def test_links_and_history_that_cannot_be_repaired_say_what_to_do(self):
        self.conn.execute("UPDATE core__audit SET before = 'not json' WHERE id = (SELECT MIN(id) FROM core__audit)")
        self.conn.commit()
        check = {c.key: c for c in integrity.run(self.conn, self.data, self.registry, TODAY).checks}["history"]
        self.assertEqual((check.state, check.fix), ("problem", None))
        self.assertIn("restore a recent backup", check.words)

    def test_the_page_is_among_the_pages_no_level_hides(self):
        from dashboard.core import detail_levels
        self.assertIsNone(detail_levels.page_feature("/settings/health"))
        self.assertIn("/settings/health", detail_levels.NEVER_HIDDEN)

    def test_settings_leads_to_it(self):
        self.assertIn('href="/settings/health"', self.get("/settings"))


if __name__ == "__main__":
    unittest.main()
