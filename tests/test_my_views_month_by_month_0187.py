"""Tests for decision 0187: My views' due table also lists the use-by dates Needs attention watches in one calendar month, running costs month by month for the last 12 months, private items counted until Show, private view titles, and helpers refused."""
import re
from datetime import date

from unittest import mock
from support import freeze_today
from test_bar_charts import BASE, TODAY
from test_my_views_sources_0166 import CARS, JOBS, MONEY, SourcesCase
from dashboard.core import helpers, my_views, records_ledger, watch
from dashboard.web import my_view_panels as panels

ITEMS, LOTS = "stock__items", "stock__lots"


class UseByCase(SourcesCase):
    def setUp(self):
        super().setUp()
        self.beans = self.store.create(ITEMS, {"name": "Example tinned beans", "quantity": 0, "minimum": 1})
        self.soon = self.lot("2026-11-25")  # later this month
        self.gone = self.lot("2026-11-10")  # this month, already passed
        self.lot("2026-10-30")  # before this month: Needs attention says so, this month's table does not
        self.lot("2026-12-02")  # next month
        self.lot("2026-11-26", quantity=0)  # used up: no reminder, as on Needs attention
        self.store.delete(LOTS, self.lot("2026-11-27"))  # a deleted batch is never read
        self.job("Clean the gutters", "2026-11-24")

    def lot(self, expires, quantity=3):
        return self.store.create(LOTS, {"item": self.beans, "quantity": quantity, "expires": expires})

    def rows(self, period="this", today=TODAY, show=False):
        panel = {"kind": "due", "table": "", "period": period}
        return panels.render(self.store, panel, panels.known_tables(self.report.loaded), today, show)


class DueUseByTests(UseByCase):
    def test_use_by_dates_join_the_due_table_in_this_calendar_month_soonest_first(self):
        view = self.make(on_home=True)
        self.due(view)
        page = self.view(view)
        table = page.split("data-due-table")[1].split("</table>")[0]
        due = re.findall(r'<td data-label="Due">([^<]+)</td>', table)
        self.assertEqual(due, ["10/11/26, passed", "24/11/26", "25/11/26"])
        names = re.findall(r'<td data-label="What">([^<]+)</td>', table)
        self.assertIn("tinned beans", names[0])
        self.assertEqual(names[1], "Clean the gutters")
        self.assertIn('<td data-label="What is due">Use by</td><td data-label="From">Household stock</td>', table)
        self.assertIn(f'href="/t/{LOTS}/{self.soon}"', table)
        for absent in ("30/10/26", "02/12/26", "26/11/26", "27/11/26"):
            self.assertNotIn(absent, table)
        self.assertNotIn("late from before this month", page, "a use-by date before the month is never called late")
        self.assertNotIn("10/11/26, late", page)

    def test_the_same_dates_as_needs_attention_reads(self):
        window = date(2026, 12, 20)  # Household stock warns 30 days ahead
        found = [(i.record_id, i.detail) for i in watch.other_dates(self.conn, self.registry, TODAY, window)]
        attention = [(i.record_id, i.detail) for i in watch.expiring(self.conn, self.registry, TODAY) if i.table == LOTS]
        self.assertEqual(found, attention)
        self.assertEqual(len(found), 4, "passed, this month and next month; never used up or deleted")
        self.assertNotIn(JOBS, {i.table for i in watch.other_dates(self.conn, self.registry, TODAY, date(2027, 1, 1))},
                         "Things to do's due dates are not read twice")

    def test_month_boundaries_first_and_last_day_in_the_next_day_out(self):
        for day in ("2026-12-01", "2026-12-31", "2027-01-01", "2026-11-30"):
            self.lot(day)
        this = [r["due"] for r in self.rows()["rows"] if r["what"] == panels.USE_BY]
        self.assertEqual(this, ["10/11/26, passed", "25/11/26", "30/11/26"])
        upcoming = [r["due"] for r in self.rows("next")["rows"] if r["what"] == panels.USE_BY]
        self.assertEqual(upcoming, ["01/12/26", "02/12/26", "31/12/26"])
        self.assertEqual(my_views.due_bounds("next", date(2026, 12, 31)), (date(2027, 1, 1), date(2027, 1, 31)))
        self.assertEqual(my_views.due_bounds("this", date(2028, 2, 10)), (date(2028, 2, 1), date(2028, 2, 29)))

    def test_switching_stock_off_takes_its_dates_away(self):
        from dashboard.core import settings
        view = self.make()
        self.due(view)
        settings.set_module_enabled(self.conn, "stock", False)  # lists that need Stock go too
        page = self.view(view)
        self.assertNotIn("tinned beans", page)
        self.assertIn("Nothing due in November 2026, from the dates you recorded.", page)
        settings.set_module_enabled(self.conn, "stock", True)
        self.assertIn("tinned beans", self.view(view), "and come back with it")

    def test_the_builder_says_use_by_dates_are_included(self):
        view = self.make()
        self.assertIn("and the use-by dates Needs attention watches",
                      self.page(f"/views/{view}/add?source=due::", self.web))

    def test_this_week_at_a_glance_still_reads_the_same_use_by_dates(self):
        from dashboard.web.home_week import week_glance
        glance = week_glance(self.conn, self.registry, TODAY)
        lines = [line["href"] for day in glance["days"] for line in day["lines"]]
        self.assertIn(f"/t/{LOTS}/{self.soon}", lines)
        self.assertEqual(lines.count(f"/t/{LOTS}/{self.gone}"), 1, "a passed date is shown once, on today")
        self.assertEqual(glance["days"][0]["lines"][0]["href"].split("/")[2], LOTS)
        self.assertFalse([h for h in lines if h.endswith(f"/{self.lot('2026-12-02')}")], "beyond the week")


class PrivateUseByTests(UseByCase):
    """No private list keeps a use-by date today; if one did (or its date were a private detail), its rows are only
    counted until a pressed Show, the view is "Private view" everywhere, and nothing is printed."""

    def test_a_private_use_by_list_is_counted_until_show_and_hides_the_view_name(self):
        hidden = "Example beans month"
        with mock.patch.object(self.registry[LOTS].table, "private", True):
            self.assertTrue(panels.due_source(self.registry)["private"])
            view = self.make(hidden, on_home=True)
            self.due(view)
            for path in (f"/views/{view}", f"/views/{view}?show=1", "/views", "/", f"/views/{view}/edit"):
                page = self.page(path, self.web)
                if path != "/":  # Home's Needs attention reads Stock, which is never private outside this test
                    self.assertNotIn("tinned beans", page, path)
                self.assertNotIn(hidden, page, path)
                self.assertIn("Private view", page, path)
            page = self.view(view)
            self.assertIn("2 private items also due. Private", page)
            self.assertIn("Printed Private view.", page)
            self.assertIn("Clean the gutters", page, "a public row still shows")
            shown = self.post(f"/views/{view}/show", status=200)
            self.assertEqual(shown.headers["Cache-Control"], "no-store")
            text = shown.get_data(as_text=True)
            self.assertEqual(text.count('<tr class="view-private">'), 2)
            self.assertIn("tinned beans", text)
            self.assertIn("Private items are not printed.", text)
            self.assertNotIn(hidden, text)
            self.assertNotIn("tinned beans", self.view(view), "a reload closes it again")

    def test_a_use_by_date_kept_as_a_private_detail_counts_as_private(self):
        column = self.registry[LOTS].table.columns["expires"]
        with mock.patch.object(column, "sensitive", True):
            self.assertTrue(watch.kept_private(self.registry[LOTS]))
            card = self.rows()
            self.assertEqual(card["hidden"], 2)
            self.assertFalse([r for r in card["rows"] if r["what"] == panels.USE_BY])
            self.assertEqual(len([r for r in self.rows(show=True)["rows"] if r["private"]]), 2)
            from dashboard.web.home_week import week_glance
            glance = week_glance(self.conn, self.registry, TODAY) or {"days": []}
            self.assertFalse([line for day in glance["days"] for line in day["lines"] if LOTS in line["href"]],
                             "This week at a glance never reads a private date")


class CostsByMonthTests(SourcesCase):
    def setUp(self):
        super().setUp()
        self.money("40.00", "2025-11-30")  # the day before the 12 months: never counted
        self.money("50.00", "2025-12-01")  # the first day of the first month
        self.money("60.00", "2026-03-15", category="transport_vehicle_maintenance")
        self.money("15.50", "2026-03-20")
        self.money("70.00", "2026-11-03")
        self.store.delete(MONEY, self.money("999.00", "2026-11-04"))  # deleted: never counted
        self.money("25.00", "2026-11-05", vehicle=self.van)  # another vehicle
        self.money("20.00", "2026-11-06", direction="in")  # money in: never taken off
        self.money("12.00", "2026-06-01", account=self.usd)  # its own currency, never converted

    def test_the_core_adds_each_calendar_month_per_currency(self):
        led = records_ledger.of_module(self.registry, "money")
        first, last = my_views.cost_bounds("by_month", TODAY)
        self.assertEqual((first, last), (date(2025, 12, 1), date(2026, 11, 30)))
        blocks = records_ledger.costs_by_month(self.conn, led, "vehicle", self.car, first, last)
        self.assertEqual([(b["currency"], b["total"], b["count"]) for b in blocks], [("AUD", 19550, 4), ("USD", 1200, 1)])
        months = blocks[0]["months"]
        self.assertEqual(len(months), 12)
        self.assertEqual((months[0]["first"], months[0]["total"]), (date(2025, 12, 1), 5000))
        self.assertEqual((months[3]["first"], months[3]["total"], months[3]["count"]), (date(2026, 3, 1), 7550, 2))
        self.assertEqual((months[1]["total"], months[1]["count"]), (0, 0))
        self.assertEqual(months[-1]["first"], date(2026, 11, 1))
        self.assertEqual(records_ledger.costs_by_month(self.conn, led, "account", self.aud, first, last), [],
                         "only a declared link is added up")
        self.assertEqual(my_views.cost_bounds("by_month", date(2027, 1, 31)), (date(2026, 2, 1), date(2027, 1, 31)))

    def test_amounts_only_after_a_pressed_show_and_never_printed(self):
        view = self.make(on_home=True)
        self.costs(view, period="by_month")
        for path in (f"/views/{view}", f"/views/{view}?show=1", "/views", "/", f"/views/{view}/edit"):
            page = self.page(path, self.web)
            for secret in ("195.50", "75.50", "50.00", "70.00", "12.00"):
                self.assertNotIn(secret, page, path)
        page = self.view(view)
        self.assertIn("Running costs · Family car", page)
        self.assertIn("5 Money out entries. Amounts are private", page)
        self.assertIn("01/12/25 to 30/11/26", page)
        shown = self.post(f"/views/{view}/show", status=200)
        self.assertEqual(shown.headers["Cache-Control"], "no-store")
        text = shown.get_data(as_text=True)
        aud = text.split("Money out in AUD")[1].split("</table>")[0]
        months = re.findall(r'<td data-label="Month">([^<]+)</td>', aud)
        self.assertEqual(months[0], "December 2025")
        self.assertEqual(months[-1], "November 2026 (so far)")
        self.assertEqual(len(months), 12)
        for words in ("75.50 AUD", "50.00 AUD", "70.00 AUD", "195.50 AUD", "All 12 months", "Nothing recorded"):
            self.assertIn(words, aud)
        self.assertIn("12.00 USD", text)
        self.assertNotIn("0.00 AUD</td>", aud.replace("70.00 AUD", "").replace("50.00 AUD", ""),
                         "an empty month says Nothing recorded, never 0.00")
        for absent in ("40.00", "999.00", "25.00", "20.00"):
            self.assertNotIn(absent, aud)
        self.assertIn("These amounts are not printed.", text)
        self.assertIn('class="view-private" data-costs-shown', text)
        self.assertNotIn("195.50", self.view(view), "a reload closes it again")

    def test_the_builder_offers_month_by_month_and_saves_a_choice_only(self):
        view = self.make()
        page = self.page(f"/views/{view}/add?source=costs:{MONEY}:vehicle", self.web)
        self.assertIn("Month by month: this month and the 11 before", page)
        self.assertIn("by category or month by month", page)
        self.costs(view, period="by_month")
        saved = my_views.get(self.conn, view)["panels"][0]
        self.assertEqual(saved["period"], "by_month")
        self.assertEqual(set(saved), {"kind", "table", "key", "period", "subject"})

    def test_a_deleted_vehicle_explains_itself(self):
        view = self.make()
        self.costs(view, period="by_month")
        self.store.delete(CARS, self.car)
        self.assertIn(my_views.GONE_RECORD, self.view(view))

    def test_a_year_boundary_reads_the_right_months(self):
        freeze_today(self, date(2027, 1, 10))
        self.money("33.00", "2027-01-02")
        led = records_ledger.of_module(self.registry, "money")
        blocks = records_ledger.costs_by_month(self.conn, led, "vehicle", self.car,
                                               *my_views.cost_bounds("by_month", date(2027, 1, 10)))
        months = blocks[0]["months"]
        self.assertEqual((months[0]["first"], months[-1]["first"]), (date(2026, 2, 1), date(2027, 1, 1)))
        self.assertEqual(months[-1]["total"], 3300)
        self.assertNotIn(date(2025, 12, 1), [m["first"] for m in months])


class HelperRefusedTests(UseByCase):
    def test_a_helper_reads_no_view_its_name_or_its_amounts(self):
        self.money("70.00", "2026-11-03")
        view = self.make("Example beans and car month", on_home=True)
        self.costs(view, period="by_month")
        self.due(view)
        key = helpers.issue(self.conn, self.data, "Stock helper", "suggest", ["stock", "money", "vehicles"])[1]
        app_client = self.web.application.test_client()
        headers = {"Authorization": f"Bearer {key}"}
        for path in ("/api/v1/views", f"/api/v1/views/{view}", f"/views/{view}", "/views"):
            answer = app_client.get(path, base_url=BASE, headers=headers)
            self.assertNotEqual(answer.status_code, 200, path)
            text = answer.get_data(as_text=True)
            self.assertNotIn("Example beans and car month", text, path)
            self.assertNotIn("70.00", text, path)
        guide = app_client.get("/api/v1/guide", base_url=BASE, headers=headers).get_json()["text"]
        self.assertNotIn("Example beans and car month", guide)
        self.assertIn("My views", guide)
