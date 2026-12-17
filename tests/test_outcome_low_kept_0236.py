"""Tests for Running low kept each day (decision 0236): opening Home keeps the day's last Running low list, one row a day, ids only; What your records did says on how many kept days something was low or had none left and names the things listed most often; a month with no kept days says so; nothing is kept or shown without Stock; and no judgement words."""
from datetime import date, timedelta

import test_outcome_cover_0230 as cover  # first: it sets up the path; imported whole so its tests run once
from dashboard.core import outcomes

BASE, TODAY = cover.BASE, cover.TODAY


class LowKeptTests(cover.CoverTests):
    def open_home_on(self, day: date):
        self.client.application.config["TODAY"] = lambda: day
        self.assertEqual(self.client.get("/", base_url=BASE).status_code, 200)

    def item(self, name, quantity, minimum):
        return self.store.create("stock__items", {"name": name, "category": "pantry", "unit": "packs",
                                                  "quantity": quantity, "minimum": minimum})

    def kept(self):
        return outcomes.low_kept(self.conn, date(2026, 1, 1), date(2026, 12, 31))

    def test_home_keeps_the_days_last_list_once_a_day(self):
        self.start(("people", "stock"))
        rice = self.item("Rice", 1, 3)
        self.item("Beans", 5, 2)  # not low
        self.open_home_on(TODAY)
        self.assertEqual([(k.day, k.low, k.none_left, k.items) for k in self.kept()],
                         [(TODAY, 1, 0, [{"table": "stock__items", "id": rice}])])
        oil = self.item("Oil", 0, 1)
        self.open_home_on(TODAY)
        self.assertEqual([(k.day, k.low, k.none_left) for k in self.kept()], [(TODAY, 2, 1)])  # the day's last list
        row = self.conn.execute("SELECT items FROM core__low_kept").fetchone()
        self.assertNotIn("Rice", row["items"])  # ids only, never names or amounts
        self.open_home_on(TODAY + timedelta(days=1))
        self.assertEqual(len(self.kept()), 2)
        self.assertIn({"table": "stock__items", "id": oil}, self.kept()[1].items)

    def test_a_day_with_nothing_low_is_still_kept(self):
        self.start(("people", "stock"))
        self.item("Beans", 5, 2)
        self.open_home_on(TODAY)
        self.assertEqual([(k.low, k.none_left, k.items) for k in self.kept()], [(0, 0, [])])

    def test_a_month_says_the_days_and_the_things_listed_most_often(self):
        self.start(("people", "stock"))
        rice = self.item("Rice", 1, 3)
        self.open_home_on(date(2026, 12, 2))
        self.store.update("stock__items", rice, {"minimum": 1})
        oil = self.item("Oil", 0, 1)
        self.open_home_on(date(2026, 12, 5))
        self.store.update("stock__items", oil, {"minimum": 0})
        self.open_home_on(TODAY)
        page, text = self.text("/outcomes/month?month=2026-12")
        self.assertIn("Running low on the days kept In December 2026, something was below its minimum on 2 of the "
                      "3 days kept, and something had none left on 1 of them.", text)
        self.assertIn("Below its minimum on the most days kept: Oil: 1 day Rice: 1 day", text)
        self.assertIn(f'href="/t/stock__items/{rice}"', page)
        part = text.lower()[text.index("Running low on the days kept"):text.index("Entries this month")]
        for word in ("short", "enough", "good", "bad", "should", "better", "worse", "missed"):
            self.assertNotIn(f" {word} ", part)
        _, text = self.text("/outcomes/month?month=2026-11")
        self.assertIn("Running low on the days kept No days were kept in November 2026.", text)

    def test_a_month_with_nothing_low_says_so(self):
        self.start(("people", "stock"))
        self.item("Beans", 5, 2)
        self.open_home_on(date(2026, 12, 3))
        self.open_home_on(TODAY)
        _, text = self.text("/outcomes/month?month=2026-12")
        self.assertIn("In December 2026, nothing was below its minimum on any of the 2 days kept.", text)

    def test_without_stock_nothing_is_kept_or_shown(self):
        self.start(("people",))
        self.open_home_on(TODAY)
        self.assertEqual(self.kept(), [])
        _, text = self.text("/outcomes/month?month=2026-12")
        self.assertNotIn("Running low on the days kept", text)
