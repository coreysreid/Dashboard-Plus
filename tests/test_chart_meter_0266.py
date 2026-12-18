"""Tests for the Days meter on Home (decision 0266): one bar against a dashed aim with both numbers written, a title and description for screen readers, drawn on a supplies card only when days are worked out, and the card's words unchanged."""
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, records, settings, startup
from dashboard.web import charts
from dashboard.web.app import create_app

PORT = 5266
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 11)


class MeterDrawingTests(TempDirTestCase):
    def test_bar_aim_and_both_numbers(self):
        svg = str(charts.meter("meter-x", "Days of water against the aim", "About 7 days; the aim is 14 days.",
                               7, 14, "days"))
        self.assertIn('aria-describedby="meter-x-desc"', svg)
        self.assertIn("<title", svg)
        self.assertIn("About 7 days; the aim is 14 days.", svg)
        self.assertIn("Aim 14 days", svg)
        self.assertIn(">7 days</text>", svg)
        self.assertIn('class="chart-aim"', svg)
        self.assertIn('stroke-dasharray="4 3"', svg)
        self.assertEqual(svg.count('class="chart-bar"'), 1)

    def test_bar_length_follows_the_value_and_stops_at_the_axis_end(self):
        def width(value, aim):
            svg = str(charts.meter("m", "t", "d", value, aim, "days"))
            return float(re.search(r'class="chart-bar"[^>]*width="([\d.]+)"', svg).group(1))
        self.assertAlmostEqual(width(0, 3), 0.0)
        self.assertLess(width(1, 3), width(2, 3))
        self.assertGreater(width(30, 3), width(2, 3))
        self.assertLessEqual(width(30, 3), charts.WIDTH)

    def test_words_are_escaped(self):
        svg = str(charts.meter("m", "<b>t</b>", "a & b", 2, 3, "days"))
        self.assertNotIn("<b>", svg)
        self.assertIn("a &amp; b", svg)


class HomeMeterTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)

    def start(self, names, people=None):
        for name in names:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        data = self.tmp / "data"
        report = startup.prepare(data, self.tmp / "modules")
        self.conn = db.connect(data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.store = records.Records(self.conn, records.build_registry(report.loaded))
        settings.put(self.conn, "setup.done", True)
        if people:
            settings.put(self.conn, "household.people", people)
        app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: TODAY
        self.client = app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def home(self):
        response = self.client.get("/", base_url=BASE)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def water(self, litres):
        self.store.create("stock__items", {"name": "Water casks", "category": "water", "unit": "litres",
                                           "drinking": True, "quantity": litres})

    def test_meter_beside_the_days_when_worked_out(self):
        self.start(("people", "stock"), people=2)
        self.water(14)
        page = self.home()
        self.assertIn("data-days-meter", page)
        figure = page[page.index("data-days-meter"):]
        figure = figure[:figure.index("</figure>")]
        self.assertIn("Aim 3 days", figure)
        self.assertIn(">2.3 days</text>", figure)
        self.assertIn("About 2.3 days of drinking water; the aim is 3 days.", figure)
        self.assertIn("About 2.3 days of drinking water", re.sub(r"<[^>]+>", "", page))  # the card's own words stay

    def test_no_meter_without_a_people_count(self):
        self.start(("people", "stock"))
        self.water(14)
        self.assertNotIn("data-days-meter", self.home())

    def test_no_meter_without_stock(self):
        self.start(("people",), people=2)
        self.assertNotIn("data-days-meter", self.home())
