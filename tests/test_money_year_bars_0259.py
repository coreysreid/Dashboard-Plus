"""Tests for Money out and Money in per month on A year in Money (decision 0259): bars only after a pressed Show, one a month each linked to its row of the By month table, and no picture for a side with nothing recorded."""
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
