"""Tests for Pin to a view (decision 0341): the plain pin page, tiles kept as references only, Home cards and charts drawn when the view opens, Undo, move and remove, and the 12-tile and repeat limits."""
import json
import re

from test_bar_charts import BASE
from test_my_views_0155 import WEIGHS, ViewsTestCase
from dashboard.core import my_views


class PinTests(ViewsTestCase):
    def pin(self, tile, status=302, **form):
        return self.post("/pin", {"tile": tile, **form}, status=status)

    def stored(self, view):
        return my_views.get(self.conn, view)["panels"]

    def test_the_pin_page_is_a_plain_form_and_refuses_what_cannot_be_pinned(self):
        page = self.page("/pin?tile=card:things-to-do&back=/to-do", self.web)
        self.assertIn("Pin to a view", page)
        self.assertIn("New view", page)
        self.assertNotIn("<script", page.split("</head>")[1].split("<script src")[0])
        self.assertIn('href="/to-do"', page)
        for tile in ("card:../etc", "card:nothing-here", "display:chart:pets__weigh_ins::99999:3m", "other:x", ""):
            self.page(f"/pin?tile={tile}", self.web, status=404)
        self.assertNotIn("evil.example", self.page("/pin?tile=card:things-to-do&back=//evil.example", self.web))

    def test_pin_a_home_card_to_a_new_view_keeps_only_a_reference_and_undo_takes_it_back(self):
        response = self.pin("card:things-to-do", view="new", name="Family")
        view = int(re.search(r"/views/(\d+)\?done=pinned", response.headers["Location"]).group(1))
        self.assertEqual(self.stored(view), [{"kind": "card", "table": "", "key": "things-to-do"}])
        page = self.page(response.headers["Location"].replace(BASE, ""), self.web)
        self.assertIn("Pinned to this view", page)
        self.assertIn("Things to do", page)
        self.assertIn("data-undo", page)
        self.post(f"/views/{view}/undo", {"op": self.op(response)})
        self.assertEqual(self.stored(view), [])

    def test_a_chart_is_pinned_as_its_choices_never_its_readings(self):
        page = self.page(f"/charts/{WEIGHS}?subject={self.rex}&range=3m", self.web)
        self.assertIn("Pin to a view", page)
        link = re.search(r'href="(/pin\?[^"]+)"', page).group(1).replace("&amp;", "&")
        self.assertIn("Pin", self.page(link, self.web))
        view = self.make("Rex")
        self.pin(f"display:chart:{WEIGHS}::{self.rex}:3m", view=str(view))
        saved = self.stored(view)
        self.assertEqual([p["kind"] for p in saved], ["chart"])
        for value in ("30.1", "30.4", "30.2"):
            self.assertNotIn(value, json.dumps(saved))
        self.assertIn("30.2", self.page(f"/views/{view}", self.web))

    def test_a_repeat_a_full_view_and_a_bad_name_are_refused_in_words(self):
        view = self.make("Full")
        self.pin("card:things-to-do", view=str(view))
        again = self.pin("card:things-to-do", status=400, view=str(view))
        self.assertIn("already has this tile", again.get_data(as_text=True))
        self.assertIn("(already has it)", self.page("/pin?tile=card:things-to-do", self.web))
        names = [f"week-glance", "needs-attention", "noticed", "last-month", "my-home"] + \
            [f"area:{m}" for m in ("people", "stock", "pets", "pet_feeding", "routines", "medicine_doses")]
        for key in names:
            self.pin(f"card:{key}", view=str(view))
        self.assertEqual(len(self.stored(view)), 12)
        full = self.pin("card:supplies:people__people", status=400, view=str(view))
        self.assertIn("already has 12 tiles", full.get_data(as_text=True))
        bad = self.pin("card:noticed", status=400, view="new", name="Alarm code: 4821")
        self.assertNotIn("4821", bad.get_data(as_text=True))
        self.assertEqual(len(my_views.views(self.conn)), 1)
        self.pin("card:noticed", status=400, view="")

    def test_a_pinned_tile_is_moved_and_removed_from_the_view_with_undo(self):
        view = self.make("Mix")
        self.chart(view)
        self.pin("card:things-to-do", view=str(view))
        edit = self.page(f"/views/{view}/edit", self.web)
        self.assertIn("Things to do", edit)
        self.assertEqual(edit.count(">Change</a>"), 1, "a pinned card has nothing to change, only move and remove")
        self.post(f"/views/{view}/panels/1/earlier")
        self.assertEqual([p["kind"] for p in self.stored(view)], ["card", "chart"])
        removed = self.post(f"/views/{view}/panels/0/remove")
        self.assertEqual([p["kind"] for p in self.stored(view)], ["chart"])
        self.post(f"/views/{view}/undo", {"op": self.op(removed)})
        self.assertEqual([p["kind"] for p in self.stored(view)], ["card", "chart"])

    def test_a_card_with_nothing_to_show_keeps_its_place_and_says_so(self):
        view = self.make("Quiet")
        self.pin("card:supplies:stock__nothing_here", status=404)
        my_views.change(self.conn, view, panels=[{"kind": "card", "table": "", "key": "noticed"}])
        page = self.page(f"/views/{view}", self.web)
        self.assertIn("Noticed in your records", page)
        self.assertIn("data-tile-empty", page)

    def test_pin_links_are_on_home_cards_and_the_pages_they_come_from(self):
        home = self.page("/", self.web)
        self.assertIn("/pin?tile=card:", home)
        self.assertIn("Pin to a view", self.page("/attention", self.web))
        self.assertIn("Pin to a view", self.page("/to-do", self.web))
        arranging = self.page("/?mode=arrange", self.web)
        self.assertNotIn("Pin to a view", arranging)

    def test_the_pin_list_names_each_view(self):
        view = self.make("Rex medicine plans")
        self.assertIn("Rex medicine plans", self.page("/pin?tile=card:things-to-do", self.web))
