"""Tests for the last first-version (M1) checks (decision 0213): backups, no stack traces, 127.0.0.1 only, journeys."""
import re
import shutil
import sqlite3
import threading
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from support import EXAMPLE_HOUSEHOLDS, ROOT, TempDirTestCase, freeze_today
from dashboard import server
from dashboard.core import db, modules, records, startup
from dashboard.web.app import create_app
import load_example
from test_kept_reads_0199 import page_paths
from test_server import request, sign_in

PORT = 5213
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date.today()
# Pages that close the program or answer helpers or downloads, not screens a person reads.
NOT_SCREENS = ("/close", "/api/", "/static/", "/start", "/report", "/settings/export/")


class RealServerTests(TempDirTestCase):
    """Start the real program on a folder, add a record, close it safely, the way a person does."""

    def test_backups_at_start_and_after_a_safe_close_and_only_127_0_0_1(self):
        data, second = self.tmp / "data", self.tmp / "second-copy"
        made = []
        real = server.create_server

        def keep(app, **kwargs):
            made.append(real(app, **kwargs))
            return made[-1]

        ready = threading.Event()
        with mock.patch.object(server, "create_server", keep):
            thread = threading.Thread(target=server.serve, args=(data, False, ready),
                                      kwargs={"extra_backup_dir": second}, daemon=True)
            thread.start()
            self.assertTrue(ready.wait(60), "the program did not start")
        try:
            # 127.0.0.1 only: the one listening socket is bound to this computer's own address, never 0.0.0.0.
            self.assertEqual(len(made), 1)
            self.assertEqual(made[0].socket.getsockname()[0], "127.0.0.1")
            state = server.read_state(data)
            self.assertEqual(request(state.port, path="/setup", cookie=sign_in(state))[0], 200)
            # The first day's backup is made when the program starts, in the data folder and the second folder.
            daily = f"daily-{date.today().isoformat()}.db"  # the frozen day of this test (support.freeze_today)
            self.assertTrue((data / "backups" / daily).exists())
            self.assertEqual(len(list(second.glob(f"*/{daily}"))), 1)
            found, _ = modules.discover(ROOT / "modules")
            conn = db.connect(data / "dashboard.db")
            try:
                records.Records(conn, records.build_registry(found)).create("stock__places", {"name": "Under the stairs"})
            finally:
                conn.close()
        finally:
            self.assertTrue(server.close_running(data))
            thread.join(15)
        self.assertFalse(thread.is_alive())
        # After a safe close: a close backup in both folders, holding what was added.
        for folder in (data / "backups", *second.glob("*")):
            closes = list(folder.glob("close-*.db"))
            self.assertEqual(len(closes), 1, folder)
            copy = sqlite3.connect(closes[0])
            try:
                names = [r[0] for r in copy.execute("SELECT name FROM stock__places WHERE deleted_at IS NULL")]
            finally:
                copy.close()
            self.assertEqual(names, ["Under the stairs"])


class NoStackTraceTests(TempDirTestCase):
    def test_an_unexpected_problem_shows_a_plain_page_and_save_a_report_writes_a_file(self):
        data = self.tmp / "data"
        report = startup.prepare(data, ROOT / "modules")
        app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
        app.config["PORT"] = PORT

        def broken():
            raise RuntimeError("made-up fault for this test")

        app.add_url_rule("/made-up-fault", "made_up_fault", broken)
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        with self.assertLogs("dashboard", "ERROR"):
            response = client.get("/made-up-fault", base_url=BASE)
        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 500)
        self.assertIn("Your data is safe", page)
        for trace in ("Traceback", "RuntimeError", "made-up fault", 'File "'):
            self.assertNotIn(trace, page)
        self.assertIn('action="/report"', page)
        saved = client.post("/report", data={"_csrf": app.config["CSRF_TOKEN"]}, base_url=BASE)
        self.assertIn("Report saved", saved.get_data(as_text=True))
        self.assertEqual(len(list((data / "reports").glob("report-*.txt"))), 1)

    def test_no_screen_of_any_example_household_shows_a_stack_trace(self):
        opened = 0
        for household in EXAMPLE_HOUSEHOLDS:
            with self.subTest(household=household):
                data = self.tmp / household
                load_example.load(household, data)
                report = startup.prepare(data, ROOT / "modules")
                app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
                app.config["PORT"] = PORT
                registry = records.build_registry(report.loaded)
                conn = db.connect(data / "dashboard.db")
                try:
                    start = page_paths(conn, registry) + [f"/t/{name}/new" for name in sorted(registry)]
                finally:
                    conn.close()
                client = app.test_client()
                client.get("/?key=k", base_url=BASE)
                seen, waiting = set(), list(dict.fromkeys(start))
                while waiting:
                    path = waiting.pop(0)
                    if path in seen or path.startswith(NOT_SCREENS):
                        continue
                    seen.add(path)
                    response = client.get(path, base_url=BASE)
                    if response.status_code in (301, 302, 303, 404):
                        continue
                    page = response.get_data(as_text=True)
                    self.assertLess(response.status_code, 500, f"{household}: {path}")
                    self.assertNotIn("Traceback", page, f"{household}: {path}")
                    opened += 1
                    if path in start and response.mimetype == "text/html":
                        # One step further: every page a starting page links to (its menu, records and forms).
                        waiting += [link for link in re.findall(r'href="(/[^"#]*)"', page.replace("&amp;", "&"))
                                    if link not in seen]
        self.assertGreater(opened, 500)


class JourneyTests(TempDirTestCase):
    """J1 to J5 in docs/JOURNEYS.md, for the parts found missing on 17 December 2026 (decision 0213)."""

    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        data = self.tmp / "data"
        report = startup.prepare(data, ROOT / "modules")
        self.app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        wizard = self.post("/setup", {"name_1": "User One", "name_2": "User Two", "name_3": "User Three",
                                      "home_type": "house", "storeys": "2", "country": "Australia",
                                      "region": "Queensland", "modules": ["people", "stock"], "second_copy": "yes"})
        self.assertEqual(wizard.status_code, 302)
        self.post("/t/stock__places/new", {"name": "Laundry cupboard", "then": "done"})
        self.post("/t/stock__items/new", {"name": "Bottled water", "category": "water", "drinking": "yes",
                                          "quantity": "20", "unit": "litres", "minimum": "10", "place": "1",
                                          "expires": (TODAY + timedelta(days=8)).isoformat(), "then": "done"})
        self.post("/t/stock__items/new", {"name": "Rice", "category": "pantry", "quantity": "1", "unit": "kg",
                                          "minimum": "2", "then": "done"})

    def post(self, path, values):
        return self.client.post(path, data=dict(values, _csrf=self.app.config["CSRF_TOKEN"]), base_url=BASE)

    def text(self, path):
        page = self.client.get(path, base_url=BASE).get_data(as_text=True)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))

    def test_j2_stock_in_and_add_another_names_what_was_saved_not_its_unit(self):
        form = self.client.get("/t/stock__movements/new", base_url=BASE).get_data(as_text=True)
        # Enter presses the form's first button, so Enter saves and opens the form for the next item.
        self.assertRegex(form, r'<button type="submit"[^>]*value="another">Save and add another')
        self.assertLess(form.index('value="another"'), form.index('value="done"'))
        saved = self.post("/t/stock__movements/new", {"item": "2", "reason": "bought", "amount": "2",
                                                      "then": "another"})
        self.assertIn("saved=Rice:+Bought+or+added,+2+kg", saved.headers["Location"])

    def test_j2_use_by_shows_last_time_for_the_item_and_never_fills_it_in(self):
        form = self.client.get("/t/stock__movements/new?item=1", base_url=BASE).get_data(as_text=True)
        shown = (TODAY + timedelta(days=8)).strftime("%d/%m/%y")
        self.assertIn(f"Last time: {shown}.", form)
        self.assertNotRegex(form, r'name="expires"[^>]*value="\d')
        # Rice has no use-by date yet, so nothing is shown for it.
        rice = self.client.get("/t/stock__movements/new?item=2", base_url=BASE).get_data(as_text=True)
        self.assertRegex(rice, r"data-last-time [^>]*hidden>")

    def test_j3_water_card_says_for_how_many_people_and_where_it_is_kept(self):
        home = self.text("/")
        self.assertIn("of drinking water for 3 people", home)
        self.assertIn("Kept at Laundry cupboard.", home)

    def test_j5_home_shows_what_runs_out_soon(self):
        self.assertIn("Bottled water, 20 litres at Laundry cupboard", self.text("/"))


class ModuleRuleTests(TempDirTestCase):
    """The two new module-file keys refuse what they cannot use."""

    def problems_after(self, file: str, old: str, new: str) -> list[str]:
        folder = self.tmp / "modules" / "stock"
        shutil.copytree(ROOT / "modules" / "stock", folder)
        text = (folder / file).read_text(encoding="utf-8")
        self.assertIn(old, text)
        (folder / file).write_text(text.replace(old, new), encoding="utf-8")
        return [p for found in modules.discover(self.tmp / "modules")[1].values() for p in found]

    def test_last_time_must_name_a_link_to_choose_from(self):
        problems = self.problems_after("labels.toml", 'last_time = "item"', 'last_time = "reason"')
        self.assertTrue(any("last_time" in p for p in problems), problems)

    def test_kept_at_must_name_a_link_column(self):
        problems = self.problems_after("tables.toml", 'kept_at = "place"', 'kept_at = "name"')
        self.assertTrue(any("kept_at" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
