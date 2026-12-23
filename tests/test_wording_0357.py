"""Tests for decision 0357: Add buttons that name their list, and one "Nothing in ... yet." on Home's pinned views, the backups list and the exit sketch."""
import html
import re

from support import ROOT, TempDirTestCase
from test_list_wording_0198 import ShippedListsTestCase
from dashboard.core import my_views
from dashboard.web import display

TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"


def words(page: str) -> str:
    main = page[page.index("<main>"):page.index("</main>")] if "<main>" in page else page
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)))


class AddButtonsNameTheirList(ShippedListsTestCase):
    def test_readings_and_estimates_say_add_to_their_list(self):
        for table, title in (("vehicle_running__readings", "Odometer readings"),
                             ("vehicle_running__estimates", "Service estimates"),
                             ("utilities__readings", "Meter readings")):
            self.assertEqual(display.add_words(self.registry[table]), f"Add to {title}")

    def test_the_module_files_no_longer_hold_those_special_words(self):
        for name, old in (("utilities", "Add a reading"), ("vehicle_running", "Add estimate")):
            text = (ROOT / "modules" / name / "labels.toml").read_text(encoding="utf-8")
            self.assertNotIn(f'add_button = "{old}"', text)

    def test_a_vehicles_page_offers_add_to_odometer_readings(self):
        client = self.client()
        page = self.page(client, "/t/vehicles__vehicles")
        self.assertNotIn("Add a reading", page)


class NothingInRemainingLists(ShippedListsTestCase):
    def test_a_pinned_view_with_no_panels_says_nothing_in_it_yet(self):
        my_views.create(self.conn, "Weekend", on_home=True)
        self.assertIn("Nothing in Weekend yet.", words(self.page(self.client(), "/")))
        self.assertNotIn("No panels yet", words(self.page(self.client(), "/")))

    def test_the_backups_list_says_nothing_in_backups_yet(self):
        text = (TEMPLATES / "restore_list.html").read_text(encoding="utf-8")
        self.assertIn("Nothing in Backups yet.", text)
        self.assertNotIn("No backups yet", text)


class ExitSketchEmptyWords(TempDirTestCase):
    def test_the_sketch_with_no_rooms_says_nothing_in_rooms_yet(self):
        from types import SimpleNamespace
        from dashboard.web import exit_drawing
        found = exit_drawing.blocks(SimpleNamespace(floors=[], meeting=""))
        self.assertEqual(found[0].floor, "Nothing in rooms yet")
