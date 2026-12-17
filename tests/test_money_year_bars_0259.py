"""Tests for Money out and Money in per month on A year in Money (decision 0259): bars only after a pressed Show, one a month each linked to its row of the By month table, and no picture for a side with nothing recorded; and one chosen category per month with an equal table (decision 0261)."""
from test_money_year_0172 import BASE, YearCase


class YearBarsTests(YearCase):
    def test_after_show_a_bar_a_month_linked_to_its_row(self):
        self.worked_example()
        text = self.show(self.client()).get_data(as_text=True)
        self.assertIn('data-year-bars="out"', text)
        self.assertIn('data-year-bars="in"', text)
        self.assertEqual(text.count('class="chart-mark"'), 24)  # twelve months, two sides
        self.assertIn('href="#month-2027-05" class="chart-mark" aria-label="May 2027: 200.00 AUD"', text)
        self.assertIn('href="#month-2027-06" class="chart-mark" aria-label="June 2027: 20.00 AUD"', text)
        self.assertIn('<tr id="month-2027-05">', text)
        self.assertIn("Money out recorded in each month from 1 January 2027 to 31 December 2027, in AUD.", text)

    def test_before_show_no_bars(self):  # decision 0172: amounts only after a pressed Show
        self.worked_example()
        for path in ("/ledger/money/year?year=2027", "/ledger/money/year?year=2027&show=1"):
            text = self.client().get(path, base_url=BASE).get_data(as_text=True)
            self.assertNotIn("data-year-bars", text)
            self.assertNotIn("chart-mark", text)

    def test_a_side_with_nothing_recorded_draws_no_picture(self):
        self.spend(self.everyday, "12.50", day="2027-03-04", category="groceries_produce")
        text = self.show(self.client()).get_data(as_text=True)
        self.assertIn('data-year-bars="out"', text)
        self.assertNotIn('data-year-bars="in"', text)
        self.assertIn('aria-label="March 2027: 12.50 AUD"', text)


class OneCategoryTests(YearCase):  # decision 0261
    def test_one_category_per_month_with_an_equal_table(self):
        self.worked_example()
        client = self.client()
        before = self.show(client).get_data(as_text=True)
        self.assertIn("data-year-draw", before)
        self.assertNotIn("data-year-drawn", before)
        self.assertIn('<option value="out:groceries_produce">', before)
        text = self.show(client, draw="out:transport_fuel").get_data(as_text=True)
        self.assertIn("data-year-drawn", text)
        self.assertIn('<option value="out:transport_fuel" selected>', text)
        self.assertIn('href="#drawn-2027-06" class="chart-mark" aria-label="June 2027: 50.00 AUD"', text)
        self.assertIn('aria-label="May 2027: 0.00 AUD"', text)
        self.assertIn('<tr id="drawn-2027-06"><th scope="row">June 2027</th><td data-label="Entries">1</td>'
                      '<td data-label="Amount">50.00 AUD</td></tr>', text)
        self.assertIn("50.00 AUD from 1 entry in all.", text)

    def test_a_category_not_offered_draws_nothing_and_nothing_before_show(self):
        self.worked_example()
        client = self.client()
        text = self.show(client, draw="out:not_a_category").get_data(as_text=True)
        self.assertNotIn("data-year-drawn", text)
        closed = client.get("/ledger/money/year?year=2027&draw=out:transport_fuel", base_url=BASE)
        self.assertNotIn("data-year-draw", closed.get_data(as_text=True))

    def test_the_drawn_category_stays_while_the_tax_list_is_made(self):
        self.worked_example()
        text = self.show(self.client(), draw="out:transport_fuel", step="review",
                         pick="out:groceries_produce").get_data(as_text=True)
        self.assertIn("data-year-drawn", text)
        self.assertIn("data-tax-review", text)
        self.assertEqual(text.count('name="draw" value="out:transport_fuel"'), 3)  # the forms below the picture
