"""Tests for a vehicle's services marked on its odometer chart (decision 0289): one step through the service, only that vehicle's, and never which service or its notes."""
import re
import shutil

from support import ROOT, TempDirTestCase
from dashboard.core import chart_notes, db, modules, records, settings, startup
from dashboard.web.app import create_app

PORT = 5172
BASE = f"http://127.0.0.1:{PORT}"
SERVICE, NOTES = "Timing belt replaced", "Workshop kept the old belt"


class ThroughTests(TempDirTestCase):
    TABLES = '''[tables.cars]
title = "Cars"
columns.name = { type = "text", required = true }

[tables.jobs]
title = "Jobs"
columns.car = { type = "link", to = "cars", required = true, on_delete = "cascade" }
columns.owner = { type = "link", to = "cars", on_delete = "clear" }
columns.name = { type = "text", required = true }

[tables.done]
title = "Done"
columns.job = { type = "link", to = "jobs", required = true, on_delete = "cascade" }
columns.day = { type = "date", required = true }
'''

    def load(self, extra: str):
        return modules.load_module(self.make_module(tables=self.TABLES + extra, labels=None))

    def test_one_step_through_a_required_link_is_kept(self):
        module = self.load('chart_event = { per = "job.car", when = "day", words = "Job done" }\n')
        self.assertEqual(module.tables["done"].chart_event, {"per": "job.car", "when": "day", "words": "Job done"})

    def test_a_step_through_a_link_that_may_be_blank_or_is_not_a_link_is_refused(self):
        for per in ("job.owner", "job.name", "job.nothing", "day.car"):
            with self.subTest(per=per), self.assertRaises(modules.ModuleError) as caught:
                self.load(f'chart_event = {{ per = "{per}", when = "day", words = "Job done" }}\n')
            self.assertIn('one step through a required link to a list of this module, like "service.vehicle"',
                          str(caught.exception))


class VehicleChartTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        for name in ("people", "stock", "vehicles", "vehicle_running"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.car = self.store.create("vehicles__vehicles", {"name": "Hatchback"})
        self.van = self.store.create("vehicles__vehicles", {"name": "Van"})
        for day, distance in (("2026-09-01T09:00", 41000), ("2026-10-01T09:00", 42100), ("2026-11-01T09:00", 43050)):
            self.store.create("vehicle_running__readings", {"vehicle": self.car, "read_at": day, "distance": distance,
                                                            "unit": "km"})
        service = self.store.create("vehicles__services", {"vehicle": self.car, "name": SERVICE})
        self.done = self.store.create("vehicles__services_done", {"service": service, "done_on": "2026-10-15",
                                                                  "notes": NOTES})
        other = self.store.create("vehicles__services", {"vehicle": self.van, "name": "Tyres"})
        self.store.create("vehicles__services_done", {"service": other, "done_on": "2026-10-20"})

    def test_only_this_vehicles_services_are_read(self):
        found = chart_notes.events(self.conn, self.registry, "vehicles__vehicles", self.car)
        self.assertEqual([(n.table, n.text, n.start.isoformat()) for n in found],
                         [("vehicles__services_done", "Service or check done", "2026-10-15")])
        self.assertEqual([n.start.isoformat() for n in chart_notes.events(self.conn, self.registry,
                                                                          "vehicles__vehicles", self.van)],
                         ["2026-10-20"])
        self.store.delete("vehicles__services_done", self.done)
        self.assertEqual(chart_notes.events(self.conn, self.registry, "vehicles__vehicles", self.car), [])

    def test_the_odometer_chart_marks_the_service_without_saying_which(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        response = client.get(f"/charts/vehicle_running__readings?subject={self.car}&range=all", base_url=BASE)
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn('aria-label="Service or check done 1, 15/10/26"', page)
        self.assertIn("Also on these dates", page)
        self.assertIn(f'href="/t/vehicles__services_done/{self.done}"', page)
        words = re.sub(r"<[^>]+>", " ", page[page.index("<main"):])
        for private in (SERVICE, NOTES, "20/10/26"):
            self.assertNotIn(private, words)
