"""Tests for days of cover kept each day (decision 0235): opening Home keeps the day's last figure, one row a day; nothing is kept without a figure; What your records did shows a month's lowest and the days under the aim; the supply page lists and draws the kept days, newest first; and no judgement words."""
from datetime import date, timedelta

import test_outcome_cover_0230 as cover  # first: it sets up the path; imported whole so its tests run once
from dashboard.core import outcomes, settings

BASE, TODAY = cover.BASE, cover.TODAY


class KeptTests(cover.CoverTests):
    def open_home_on(self, day: date):
        self.client.application.config["TODAY"] = lambda: day
        self.assertEqual(self.client.get("/", base_url=BASE).status_code, 200)

    def household(self, litres):
        self.start(("people", "stock", "pets"))
        settings.put(self.conn, "household.people", 2)
        self.store.create("pets__pets", {"name": "Rex", "species": "dog"})
        self.water(litres)

    def more_water(self, litres):
        self.store.create("stock__items", {"name": "Water bottles", "category": "water", "unit": "litres",
                                           "drinking": True, "quantity": litres})

    def kept(self):
        return outcomes.cover_kept(self.conn, "stock__items", date(2026, 1, 1), date(2026, 12, 31))

    def test_home_keeps_the_days_last_figure_once_a_day(self):
        self.household(14)
        self.open_home_on(TODAY)
        self.assertEqual([(k.day, k.days, k.target_days, k.people, k.pets) for k in self.kept()],
                         [(TODAY, 2.0, 3.0, 2, 1)])
        self.more_water(7)
        self.open_home_on(TODAY)
        self.assertEqual([(k.day, k.days) for k in self.kept()], [(TODAY, 3.0)])  # the day's last figure
        self.open_home_on(TODAY + timedelta(days=1))
        self.assertEqual([(k.day, k.days) for k in self.kept()], [(TODAY, 3.0), (TODAY + timedelta(days=1), 3.0)])

    def test_nothing_is_kept_without_a_figure(self):
        self.start(("people", "stock"))
        self.water(10)
        self.open_home_on(TODAY)
        self.assertEqual(self.kept(), [])

    def test_a_month_shows_its_lowest_and_the_days_under_the_aim(self):
        self.household(14)  # 2 days, under the aim of 3
        self.open_home_on(date(2026, 12, 2))
        self.more_water(14)  # 4 days
        self.open_home_on(date(2026, 12, 5))
        self.open_home_on(TODAY)
        _, text = self.text("/outcomes/month?month=2026-12")
        self.assertIn("Drinking water: about 4 days for 2 people and 1 pet; the aim is 3 days. In December 2026, "
                      "the lowest was about 2 days on 02/12/26; under the aim on 1 of the 3 days kept.", text)
        self.assertIn("Each day's figure is kept when Home is opened", text)
        _, text = self.text("/outcomes/month?month=2026-11")
        self.assertIn("No figures were kept in November 2026.", text)
        part = text.lower()[text.index("Days of cover today"):text.index("Entries this month")]
        for word in ("short", "enough", "good", "bad", "should", "better", "worse"):
            self.assertNotIn(f" {word} ", part)

    def test_the_supply_page_lists_and_draws_the_kept_days(self):
        self.household(14)
        page, text = self.text("/supplies/stock__items")
        self.assertNotIn("Days of cover kept each day", text)
        self.open_home_on(date(2026, 12, 9))
        self.more_water(14)
        self.open_home_on(TODAY)
        page, text = self.text("/supplies/stock__items")
        self.assertIn("Days of cover kept each day The last 90 days: 2 days kept, the lowest about 2 days on 09/12/26, "
                      "under that day's aim on 1 of them.", text)
        self.assertLess(page.index('id="kept-stock__items-2026-12-11"'), page.index('id="kept-stock__items-2026-12-09"'))
        self.assertIn('href="#kept-stock__items-2026-12-09"', page)  # each dot goes to its row
        self.assertIn("2 people and 1 pet", text)
