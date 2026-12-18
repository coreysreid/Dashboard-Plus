"""Tests for entries marked on a record's charts (decision 0288): the declaration's checks, which entries a chart reads, and a pet's vet visits on its weight chart in the module's own words only."""
import re
import shutil
import xml.etree.ElementTree as ET

from support import ROOT, TempDirTestCase
from dashboard.core import analysis, chart_notes, db, modules, records, settings, startup
from dashboard.web.app import create_app

PORT = 5171
BASE = f"http://127.0.0.1:{PORT}"
REASON, VET_NOTES = "Limping on the left paw", "Rest for a week"


class DeclarationTests(TempDirTestCase):
    TABLES = '''[tables.animals]
title = "Animals"
columns.name = { type = "text", required = true }

[tables.visits]
title = "Visits"
columns.animal = { type = "link", to = "animals", required = true, on_delete = "cascade" }
columns.day = { type = "date", required = true }
columns.maybe = { type = "date" }
columns.reason = { type = "text", required = true }
'''

    def load(self, extra: str):
        return modules.load_module(self.make_module(tables=self.TABLES + extra, labels=None))

    def test_a_good_declaration_is_kept_with_its_words_tidied(self):
        module = self.load('chart_event = { per = "animal", when = "day", words = "Vet  visit" }\n')
        self.assertEqual(module.tables["visits"].chart_event, {"per": "animal", "when": "day", "words": "Vet visit"})

    def test_mistakes_are_explained(self):
        with self.assertRaises(modules.ModuleError) as caught:
            self.load('chart_event = { per = "reason", when = "maybe", words = "", colour = "red" }\n')
        text = str(caught.exception)
        self.assertIn("'per' must name a required link column", text)
        self.assertIn("'when' must name a required date column that is not private", text)
        self.assertIn("'words' must be a few words of 30 letters or fewer", text)
        self.assertIn("colour", text)


class PetChartTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        for name in ("people", "pets", "stock"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.rex = self.store.create("pets__pets", {"name": "Rex", "species": "dog"})
        for day, weight in (("2026-09-01", "20.4"), ("2026-10-01", "20.9"), ("2026-11-01", "21.3")):
            self.store.create("pets__weigh_ins", {"pet": self.rex, "day": day, "weight": weight, "unit": "kg"})
        self.visit = self.store.create("pets__vet_visits", {"pet": self.rex, "day": "2026-10-12", "reason": REASON,
                                                            "cost": "85.00", "notes": VET_NOTES})

    def page(self, path: str) -> str:
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        response = client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)

    def test_vet_visits_are_read_by_range_and_never_as_notes(self):
        found = chart_notes.events(self.conn, self.registry, "pets__pets", self.rex)
        self.assertEqual([(n.text, n.start.isoformat(), n.event) for n in found], [("Vet visit", "2026-10-12", True)])
        self.assertEqual(chart_notes.events(self.conn, self.registry, "pets__pets", self.rex, start="2026-10-13"), [])
        self.assertEqual(chart_notes.notes(self.conn, self.registry, "pets__pets", self.rex), [])
        self.store.delete("pets__vet_visits", self.visit)
        self.assertEqual(chart_notes.events(self.conn, self.registry, "pets__pets", self.rex), [])

    def test_the_weight_chart_marks_the_visit_and_lists_it_without_why_or_what_it_cost(self):
        page = self.page(f"/charts/pets__weigh_ins?subject={self.rex}&range=all")
        chart_id = f"chart-pets__weigh_ins-{self.rex}"
        start = page.index('<svg class="chart-svg"')
        svg = ET.fromstring(page[start:page.index("</svg>", start) + 6])
        labels = [a.get("aria-label") for a in svg.iter("{http://www.w3.org/2000/svg}a")
                  if "chart-note-mark" in (a.get("class") or "")]
        self.assertEqual(labels, ["Vet visit 1, 12/10/26"])
        self.assertIn('stroke-dasharray="1 3"', page)
        self.assertIn(f'<h3 id="{chart_id}-events">Also on these dates</h3>', page)
        self.assertIn(f'id="{chart_id}-note-1"', page)
        self.assertIn(f'href="/t/pets__vet_visits/{self.visit}"', page)
        self.assertIn("1 other entry is marked with a number and a dotted line", page)
        self.assertNotIn("Your notes on this chart", page)
        for private in (REASON, VET_NOTES, "85"):
            self.assertNotIn(private, re.sub(r"<[^>]+>", " ", page[page.index("<main"):]))

    def test_notes_come_first_and_the_visit_is_numbered_after_them(self):
        self.store.create("pets__chart_notes", {"pet": self.rex, "from_day": "2026-09-20", "note": "New dry food"})
        page = self.page(f"/charts/pets__weigh_ins?subject={self.rex}&range=all")
        notes = page[page.index("Your notes on this chart"):page.index("Also on these dates")]
        self.assertIn('value="1"', notes)
        self.assertIn("New dry food", notes)
        self.assertRegex(page[page.index("Also on these dates"):], r'value="2"><span class="muted">12/10/26:</span> '
                                                                    r'Vet visit')

    def test_analysis_never_reads_a_vet_visit(self):
        measure = analysis.find(self.registry, "dots.pets__weigh_ins")
        self.assertIsNotNone(measure)
        self.assertNotIn("pets__vet_visits", {m.key.split(".")[1] for m in analysis.measures(self.registry)})
