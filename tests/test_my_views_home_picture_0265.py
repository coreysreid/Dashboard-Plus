"""Tests for a view's picture on Home (decision 0265): the first chart or bars panel of a view pinned on Home is drawn small on its card with its one sentence, never for a view with a private source, a panel with nothing recorded or one that cannot be shown."""
import test_my_views_0155
from test_my_views_0155 import DOSES, FEED, SECRET, ViewsTestCase
from dashboard.web import my_view_panels as panels


class HomePictureTests(ViewsTestCase):
    def card(self) -> str:
        home = self.page("/", self.web)
        return home.split("data-home-view-picture", 1)[1].split("</figure>", 1)[0] if "data-home-view-picture" in home \
            else ""

    def test_the_first_chart_is_drawn_on_the_home_card(self):
        view = self.make("Rex this season", on_home=True)
        self.table(view)
        self.chart(view)
        picture = self.card()
        self.assertIn("<svg", picture)
        self.assertIn("Recorded weights", picture)
        self.assertIn(f'href="/views/{view}#panel-2"', picture)
        self.assertNotIn("Flea chew", picture)  # the table stays on the view's page
        drawing = picture.split("<svg", 1)[1].split("</svg>", 1)[0]
        self.assertNotIn("<a ", drawing)  # its marks link into the view's table, so on Home they are a picture
        self.assertIn('class="chart-mark"', drawing)
        self.assertIn("<title>", drawing)

    def test_bars_are_drawn_too(self):
        view = self.make("Rex food", on_home=True)
        self.add(view, source=f"bars:{FEED}:{self.rule()['key']}", subject=self.rex, period="week")
        self.assertIn("<svg", self.card())
        self.assertNotIn("<a ", self.card().split("</svg>", 1)[0])

    def test_a_view_off_home_or_with_only_a_table_draws_nothing(self):
        self.chart(self.make("Not on Home"))
        self.table(self.make("Only a table", on_home=True))
        self.assertEqual(self.card(), "")

    def test_a_view_with_a_private_source_draws_nothing(self):
        test_my_views_0155.PrivacyTests.dose(self)
        view = self.make("Rex and doses", on_home=True)
        self.chart(view)
        source = next(s for s in panels.display_sources(self.registry) if s["table"] == DOSES and s["kind"] == "bars")
        self.add(view, source=source["id"], subject=self.rosa, period="week")
        home = self.page("/", self.web)
        self.assertEqual(self.card(), "")
        self.assertIn("Private view", home)
        self.assertNotIn(SECRET, home)

    def test_nothing_recorded_draws_nothing(self):
        view = self.make("Rosa's routines", on_home=True)
        self.chart(view)
        self.conn.execute("DELETE FROM pets__weigh_ins")
        self.conn.commit()
        self.assertEqual(self.card(), "")
        self.assertIn("Rosa&#39;s routines", self.page("/", self.web))
