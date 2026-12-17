"""Tests for notes on charts (decision 0214): the declaration's checks, which notes a chart reads, the drawing, the list under the chart and the Add a note link."""
import xml.etree.ElementTree as ET
from datetime import date

from support import ROOT, TempDirTestCase
from dashboard.core import chart_notes, db, modules, records, startup
from dashboard.web import charts
from dashboard.web.app import create_app
import load_example

TODAY = date(2026, 11, 21)
PORT = 5143
BASE = f"http://127.0.0.1:{PORT}"
SVG = "{http://www.w3.org/2000/svg}"


def svg_of(page: str, chart_id: str) -> ET.Element:
    start = page.index(f'<svg class="chart-svg" id="{chart_id}"') if f'id="{chart_id}"' in page else page.index(
        '<svg class="chart-svg"')
    return ET.fromstring(page[start:page.index("</svg>", start) + 6])


class DeclarationTests(TempDirTestCase):
    TABLES = '''[tables.animals]
title = "Animals"
columns.name = { type = "text", required = true }

[tables.notes]
title = "Notes"
columns.animal = { type = "link", to = "animals", required = true, on_delete = "cascade" }
columns.from_day = { type = "date", required = true }
columns.to_day = { type = "date" }
columns.note = { type = "text", required = true }
'''

    def load(self, extra: str):
        return modules.load_module(self.make_module(tables=self.TABLES + extra, labels=None))

    def test_a_good_declaration_is_kept(self):
        module = self.load('suggestions = false\n'
                           'chart_note = { per = "animal", from = "from_day", to = "to_day", note = "note" }\n')
        self.assertEqual(module.tables["notes"].chart_note,
                         {"per": "animal", "from": "from_day", "to": "to_day", "note": "note", "leave_out": None})

    def test_to_is_optional(self):
        module = self.load('suggestions = false\nchart_note = { per = "animal", from = "from_day", note = "note" }\n')
        self.assertIsNone(module.tables["notes"].chart_note["to"])

    def test_wrong_columns_helpers_and_unknown_keys_are_explained(self):
        with self.assertRaises(modules.ModuleError) as caught:
            self.load('chart_note = { per = "note", from = "to_day", to = "from_day", note = "animal", '
                      'colour = "red" }\n')
        text = str(caught.exception)
        for words in ("'per' must name a required link column", "'from' must name a required date column",
                      "'to' must name another date column that is not required", "'note' must name a required "
                      "one-line text column", "suggestions = false", "colour"):
            self.assertIn(words, text)

    def test_a_private_table_cannot_hold_notes(self):
        with self.assertRaises(modules.ModuleError) as caught:
            self.load('private = true\nsuggestions = false\n'
                      'chart_note = { per = "animal", from = "from_day", note = "note" }\n')
        self.assertIn("a private table can't hold notes drawn on charts", str(caught.exception))

    def test_shipped_modules_declare_notes_for_pets_and_vehicles(self):
        for name, per in (("pets", "pet"), ("vehicle_running", "vehicle")):
            module = modules.load_module(ROOT / "modules" / name)
            self.assertEqual(module.tables["chart_notes"].chart_note["per"], per)
            self.assertFalse(module.tables["chart_notes"].suggestions)


class DrawingTests(TempDirTestCase):
    def dots(self):
        return [charts.Dot(date(2026, 11, 1), 4.1, "01/11/26: 4.1 kg", "#d-row-1"),
                charts.Dot(date(2026, 11, 20), 3.8, "20/11/26: 3.8 kg", "#d-row-2")]

    def test_one_day_is_a_dashed_line_and_several_days_a_band_each_numbered_and_labelled(self):
        notes = [charts.NoteMark(1, date(2026, 11, 5), date(2026, 11, 5), "Note 1, 05/11/26: New <food>", "#d-note-1"),
                 charts.NoteMark(2, date(2026, 11, 10), date(2026, 11, 14), "Note 2, 10/11/26 to 14/11/26: Away",
                                 "#d-note-2")]
        svg = ET.fromstring(str(charts.dot_chart("d", "Luna", "Dots", self.dots(), "Date", "kg", str, notes=notes)))
        self.assertEqual(len(svg.findall(f"{SVG}a")), 2, "the readings stay the chart's own marks")
        layer = svg.find(f"{SVG}g[@class='chart-notes-layer']")
        links = layer.findall(f"{SVG}a")
        self.assertEqual([a.get("href") for a in links], ["#d-note-1", "#d-note-2"])
        self.assertEqual(links[0].get("aria-label"), "Note 1, 05/11/26: New <food>")  # escaped, read back as words
        self.assertEqual(links[0].find(f"{SVG}line").get("stroke-dasharray"), "4 3")
        self.assertIsNotNone(links[1].find(f"{SVG}rect[@class='chart-note-band']"))
        self.assertEqual([a.find(f"{SVG}text").text for a in links], ["1", "2"])
        children = list(svg)
        self.assertLess(children.index(layer), children.index(svg.findall(f"{SVG}a")[0]), "notes sit under dots")

    def test_a_note_outside_the_readings_widens_the_dates_and_is_never_cut_off(self):
        note = charts.NoteMark(1, date(2026, 10, 1), date(2026, 10, 1), "Note 1", "#d-note-1")
        svg = ET.fromstring(str(charts.dot_chart("d", "t", "d", self.dots(), "Date", "kg", lambda d: d.isoformat(),
                                                 notes=[note])))
        self.assertIn("2026-10-01", [t.text for t in svg.iter(f"{SVG}text")])
        line = svg.find(f".//{SVG}line[@class='chart-note']")
        self.assertGreaterEqual(float(line.get("x1")), 46)

    def test_close_numbers_move_down_a_row(self):
        notes = [charts.NoteMark(n, date(2026, 11, 7), date(2026, 11, 7), f"Note {n}", f"#d-note-{n}")
                 for n in (1, 2)]
        svg = ET.fromstring(str(charts.dot_chart("d", "t", "d", self.dots(), "Date", "kg", str, notes=notes)))
        rows = {c.get("cy") for c in svg.iter(f"{SVG}circle") if c.get("class") == "chart-note-number"}
        self.assertEqual(len(rows), 2)

    def test_no_notes_draws_no_layer(self):
        self.assertNotIn("chart-notes-layer", str(charts.dot_chart("d", "t", "d", self.dots(), "Date", "kg", str)))


class PageTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        load_example.load("smith", self.data, today=TODAY)
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        self.client = app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def get(self, path: str) -> str:
        response = self.client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)

    def pet(self, name):
        return self.conn.execute("SELECT id FROM pets__pets WHERE name = ?", (name,)).fetchone()[0]

    def test_notes_are_read_by_range_accepted_and_undeleted_only(self):
        rex = self.pet("Rex")
        found = chart_notes.notes(self.conn, self.registry, "pets__pets", rex)
        self.assertEqual([(n.text, (n.end - n.start).days) for n in found], [("Stayed at the kennel", 7)])
        self.assertEqual(chart_notes.notes(self.conn, self.registry, "pets__pets", rex, start="2026-10-20"), [])
        self.assertEqual(len(chart_notes.notes(self.conn, self.registry, "pets__pets", rex, start="2026-10-19",
                                               end="2026-10-19")), 1, "a range touching the dates is drawn")
        self.store.delete("pets__chart_notes", found[0].id)
        self.assertEqual(chart_notes.notes(self.conn, self.registry, "pets__pets", rex), [])

    def test_a_last_day_before_the_first_is_one_day(self):
        whiskers = self.pet("Whiskers")
        self.conn.execute("INSERT INTO pets__chart_notes (created_at, updated_at, pet, from_day, to_day, note) "
                          "VALUES ('x', 'x', ?, '2026-11-10', '2026-11-01', 'Odd')", (whiskers,))
        odd = [n for n in chart_notes.notes(self.conn, self.registry, "pets__pets", whiskers) if n.text == "Odd"]
        self.assertTrue(odd[0].one_day)

    def test_pet_page_draws_lists_and_links_its_notes(self):
        whiskers = self.pet("Whiskers")
        page = self.get(f"/t/pets__pets/{whiskers}")
        chart_id = f"chart-pets__weigh_ins-{whiskers}"
        self.assertIn(f'<h3 id="{chart_id}-notes">Your notes on this chart</h3>', page)
        self.assertIn(f'id="{chart_id}-note-1"', page)
        self.assertIn("Started the new dry food", page)
        self.assertIn("A note says what you wrote down, not why a reading changed.", page)
        self.assertIn(f'href="/t/pets__chart_notes/new?pet={whiskers}">Add a note to this chart</a>', page)
        svg = svg_of(page, chart_id)
        layer = svg.find(f"{SVG}g[@class='chart-notes-layer']")
        self.assertEqual(layer.find(f"{SVG}a").get("href"), f"#{chart_id}-note-1")
        self.assertIn("1 note", svg.find(f"{SVG}desc").text)
        for word in ("because", "caused", "due to"):
            self.assertNotIn(word, page.split("Your notes on this chart")[1].split("</section>")[0])

    def test_a_new_note_appears_and_a_deleted_one_goes(self):
        whiskers = self.pet("Whiskers")
        made = self.store.create("pets__chart_notes", {"pet": whiskers, "from_day": "2026-11-15", "note": "Moved house"})
        page = self.get(f"/t/pets__pets/{whiskers}")
        self.assertIn("Moved house", page)
        self.assertIn(f'id="chart-pets__weigh_ins-{whiskers}-note-2"', page)
        self.store.delete("pets__chart_notes", made)
        self.assertNotIn("Moved house", self.get(f"/t/pets__pets/{whiskers}"))

    def test_the_form_opens_with_the_pet_chosen(self):
        whiskers = self.pet("Whiskers")
        page = self.get(f"/t/pets__chart_notes/new?pet={whiskers}")
        self.assertIn('name="note"', page)
        self.assertIn('name="to_day"', page)

    def test_a_chart_with_no_notes_says_nothing_about_notes_but_offers_one(self):
        cats = self.store.create("pets__pets", {"name": "Tiny"})
        self.store.create("pets__weigh_ins", {"pet": cats, "day": "2026-11-20", "weight": 2.0})
        page = self.get(f"/t/pets__pets/{cats}")
        self.assertNotIn("Your notes on this chart", page)
        self.assertIn(f"/t/pets__chart_notes/new?pet={cats}", page)
