"""Tests for Running low by day (decision 0321): the last 90 days' kept Running low counts drawn as dots and listed newest first, an unsaved day shown nowhere as 0, counts only, health and private lists left out, and the link on Needs attention."""
import re
from datetime import date, timedelta

import test_outcome_cover_0230 as cover  # first: it sets up the path; imported whole so its tests run once
from support import TempDirTestCase, freeze_today, main_part

BASE, TODAY = cover.BASE, cover.TODAY
PAGE = "/attention/running-low-by-day"


class RunningLowByDayTests(TempDirTestCase):
    start = cover.CoverTests.start
    text = cover.CoverTests.text

    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)

    def save(self, day, low, none_left, items=None):
        """Write one kept day the way Home does (decision 0236), with invented ids."""
        items = [{"table": "stock__items", "id": i + 1} for i in range(low)] if items is None else items
        import json
        self.conn.execute("INSERT INTO core__low_kept (day, low, none_left, items, kept_at) VALUES (?, ?, ?, ?, ?)",
                          (day.isoformat(), low, none_left, json.dumps(items), "2026-12-01T09:00:00"))
        self.conn.commit()

    def three_days(self):
        self.start(("people", "stock"))
        self.save(TODAY - timedelta(days=4), 2, 1)
        self.save(TODAY - timedelta(days=3), 3, 0)
        self.save(TODAY - timedelta(days=1), 1, 1)  # the day between (TODAY - 2) was not saved

    def test_three_saved_days_and_a_gap(self):
        self.three_days()
        page, text = self.text(PAGE)
        self.assertEqual(main_part(page).count("<circle"), 3)  # a dot for each saved day
        rows = re.findall(r'<tr id="(low-kept-[^"]+)"', page)
        self.assertEqual(rows, ["low-kept-2026-12-10", "low-kept-2026-12-08", "low-kept-2026-12-07"])  # newest first
        self.assertIn("Below Keep at least", text)
        self.assertIn("None left", text)
        row = lambda d: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.search(rf'<tr id="low-kept-{d}".*?</tr>', page,
                                                                             re.S).group(0))).strip()
        self.assertEqual(row("2026-12-10").split()[-2:], ["1", "1"])
        self.assertEqual(row("2026-12-08").split()[-2:], ["3", "0"])
        self.assertEqual(row("2026-12-07").split()[-2:], ["2", "1"])

    def test_the_line_breaks_at_the_gap(self):
        self.three_days()
        page, _ = self.text(PAGE)
        # the two saved days next to each other are joined; the day after the gap is a dot on its own
        self.assertEqual(len(re.findall(r'<polyline class="chart-line"', page)), 1)
        self.assertEqual(len(re.findall(r'<polyline[^>]*points="([^"]+)"', page)[0].split()), 2)

    def test_an_unsaved_day_is_never_a_nought_or_a_verdict(self):
        self.three_days()
        page, text = self.text(PAGE)
        self.assertNotIn("low-kept-2026-12-09", page)  # no row for the unsaved day
        self.assertIn("Days with no dot were not saved because the dashboard was not opened that day.", text)
        for word in ("missed", "nothing low", "nothing was low", "good", "bad", "should", "better", "worse"):
            self.assertNotIn(word, text.lower())

    def test_fewer_than_two_days_draws_no_chart(self):
        self.start(("people", "stock"))
        self.save(TODAY, 2, 0)
        page, text = self.text(PAGE)
        self.assertNotIn("<svg", page[page.index("<main"):])
        self.assertIn("Fewer than 2 days were saved in the last 90 days, so there is no chart yet.", text)
        self.assertEqual(re.findall(r'<tr id="(low-kept-[^"]+)"', page), ["low-kept-2026-12-11"])

    def test_no_days_saved_says_so(self):
        self.start(("people", "stock"))
        page, text = self.text(PAGE)
        self.assertNotIn("<svg", page[page.index("<main"):])
        self.assertIn("No days were saved in the last 90 days.", text)
        self.assertNotIn('<tr id="low-kept', page)

    def test_days_older_than_ninety_are_left_out(self):
        self.start(("people", "stock"))
        self.save(TODAY - timedelta(days=90), 4, 0)  # the 91st day back
        self.save(TODAY - timedelta(days=89), 2, 0)  # the 90th day, the oldest shown
        self.save(TODAY, 1, 0)
        page, _ = self.text(PAGE)
        self.assertEqual(re.findall(r'<tr id="(low-kept-[^"]+)"', page),
                         [f"low-kept-{TODAY.isoformat()}", f"low-kept-{(TODAY - timedelta(days=89)).isoformat()}"])

    def test_counts_only_no_names_amounts_or_prices(self):
        self.start(("people", "stock"))
        rice = self.store.create("stock__items", {"name": "Basmati rice", "category": "pantry", "unit": "packs",
                                                  "quantity": 1, "minimum": 3})
        self.save(TODAY - timedelta(days=1), 1, 0, [{"table": "stock__items", "id": rice}])
        self.save(TODAY, 1, 0, [{"table": "stock__items", "id": rice}])
        page, text = self.text(PAGE)
        main = page[page.index("<main"):page.index("</main>")]
        for word in ("Basmati", "rice", "packs", "4.75", "price", "href=\"/t/stock__items"):
            self.assertNotIn(word, main)

    def test_health_private_and_unloaded_lists_are_not_counted(self):
        self.start(("people", "stock"))
        day = TODAY - timedelta(days=1)
        self.save(day, 3, 2, [{"table": "stock__items", "id": 1}, {"table": "stock__items", "id": 2},
                              {"table": "gone__table", "id": 1}])  # a table no longer loaded
        self.save(TODAY, 1, 1, [{"table": "stock__items", "id": 1}])  # nothing filtered out: stored figure is used
        _, text = self.text(PAGE)
        self.assertIn("not shown", text)  # the day with one filtered out
        page, _ = self.text(PAGE)
        today_row = re.search(r'<tr id="low-kept-2026-12-11".*?</tr>', page, re.S).group(0)
        self.assertNotIn("not shown", today_row)
        day_row = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.search(
            r'<tr id="low-kept-2026-12-10".*?</tr>', page, re.S).group(0))).strip()
        self.assertEqual(day_row.split()[-3:], ["2", "not", "shown"])  # two counted, none-left not shown
        # a list marked health or private is left out of the counts, and that day's none left is not shown
        stock = self.store.registry["stock__items"].table
        for flag in ("health", "private"):
            setattr(stock, flag, True)
            try:
                page, _ = self.text(PAGE)
            finally:
                setattr(stock, flag, False)
            for d in ("2026-12-10", "2026-12-11"):
                row = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.search(
                    rf'<tr id="low-kept-{d}".*?</tr>', page, re.S).group(0))).strip()
                self.assertTrue(row.endswith("0 not shown"), row)

    def test_no_running_low_list_means_no_page_and_no_link(self):
        self.start(("people", "wins"))
        self.assertEqual(self.client.get(PAGE, base_url=BASE).status_code, 404)
        page = self.client.get("/attention", base_url=BASE).get_data(as_text=True)
        self.assertNotIn(PAGE, page)

    def test_link_on_needs_attention_and_the_chart_in_words(self):
        self.three_days()
        page = self.client.get("/attention", base_url=BASE).get_data(as_text=True)
        self.assertLess(page.index('<h2 id="running-low">Running low</h2>'), page.index(f'href="{PAGE}"'))
        self.assertLess(page.index(f'href="{PAGE}"'), page.index('<h2 id="worth-filling-in">'))
        page, text = self.text(PAGE)
        self.assertIn("skip", page.lower())  # the chart's skip link to its table
        self.assertIn("Dots for the number of Stock items below their Keep at least on each day the list was saved, "
                      "on a scale starting at 0", text)
