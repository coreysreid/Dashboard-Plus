"""Tests for month against month (decision 0216): two whole counted months in a row compared in counts, a baseline until then, a month still going on never compared, the bars with no zero for a month not counted, and no judgement words."""
import re

from test_outcomes_month_by_month_0185 import BASE, JUDGEMENT, NOT_COUNTED, OutcomesTestCase, TODAY
from dashboard.core import outcomes

BASELINE = "Collecting your baseline"


class AgainstTests(OutcomesTestCase):
    def months(self):
        return outcomes.months(self.conn, self.measure, TODAY, TODAY)

    def test_nothing_said_is_a_baseline_and_no_bars(self):
        self.assertIsNone(outcomes.against(self.months()))
        stock = self.section(self.text(), "Thrown away or expired")
        self.assertIn(f"{BASELINE}: a month is set against the one before once two whole months in a row are counted.",
                      stock)
        self.assertNotIn("You have one so far", stock)
        page = self.client().get("/outcomes", base_url=BASE).get_data(as_text=True)
        self.assertNotIn('m-stock--movements-thrown-away-chart-title', page)

    def test_one_whole_month_is_still_a_baseline(self):
        client = self.client()
        self.move("2026-10-03")
        self.say(client, "01/10/26", "31/10/26")
        stock = self.section(self.text(client), "Thrown away or expired")
        self.assertIn(f"{BASELINE}", stock)
        self.assertIn("You have one so far.", stock)

    def test_two_whole_months_in_a_row_are_compared_in_counts(self):
        client = self.client()
        for day in ("2026-10-03", "2026-10-09", "2026-10-20", "2026-11-04"):
            self.move(day)
        self.move("2026-11-05", reason="used")  # not this count's kind
        self.say(client, "01/10/26", "30/11/26")
        pair = outcomes.against(self.months())
        self.assertEqual((pair.month.start.month, pair.before.start.month, pair.difference), (11, 10, -2))
        stock = self.section(self.text(client), "Thrown away or expired")
        self.assertIn("November 2026: 1 entry, 2 fewer than October 2026 (3 entries).", stock)
        for word in JUDGEMENT:
            self.assertNotIn(word, stock.lower())

    def test_more_and_the_same(self):
        client = self.client()
        self.move("2026-10-03")
        for day in ("2026-11-04", "2026-11-05"):
            self.move(day)
        self.say(client, "01/10/26", "30/11/26")
        self.assertIn("November 2026: 2 entries, 1 more than October 2026 (1 entry).", self.text(client))
        self.move("2026-10-04")
        self.assertIn("November 2026: 2 entries, the same as October 2026.", self.text(client))

    def test_an_empty_counted_month_compares_as_zero_and_a_month_going_on_never_counts(self):
        client = self.client()
        self.move("2026-10-03")
        self.say(client, "01/10/26", "11/12/26")  # through today, while December is still going on
        found = self.months()
        self.assertTrue(found[0].so_far)  # December is still going on, so it is never set against November
        pair = outcomes.against(found)
        self.assertEqual((pair.month.start.month, pair.month.count, pair.before.count), (11, 0, 1))
        self.assertIn("November 2026: 0 entries, 1 fewer than October 2026 (1 entry).", self.text(client))

    def test_a_gap_between_counted_months_is_not_bridged(self):
        found = [outcomes.Month(TODAY.replace(month=11, day=1), TODAY, True, 2),
                 outcomes.Month(TODAY.replace(month=10, day=1), TODAY, False, None),
                 outcomes.Month(TODAY.replace(month=9, day=1), TODAY, True, 4)]
        self.assertIsNone(outcomes.against(found))
        self.assertEqual(outcomes.whole_counted(found), 2)

    def test_the_bars_draw_counted_months_and_leave_the_rest_empty(self):
        client = self.client()
        self.move("2026-10-03")
        self.move("2026-10-04")
        self.say(client, "01/10/26", "30/11/26")
        page = client.get("/outcomes", base_url=BASE).get_data(as_text=True)
        chart = re.search(r'<svg[^>]*aria-labelledby="m-stock--movements-thrown-away-chart-title".*?</svg>', page, flags=re.S).group(0)
        marks = re.findall(r'<a href="#(m-stock--movements-thrown-away-\d{4}-\d{2})"[^>]*aria-label="([^"]+)"', chart)
        self.assertEqual(len(marks), outcomes.SHOWN)
        labels = dict(marks)
        self.assertEqual(labels["m-stock--movements-thrown-away-2026-10"], "October 2026: 2 entries")
        self.assertEqual(labels["m-stock--movements-thrown-away-2026-11"], "November 2026: 0 entries")
        self.assertEqual(labels["m-stock--movements-thrown-away-2026-09"], "September 2026: not counted yet")
        for anchor in labels:
            self.assertIn(f'id="{anchor}"', page)  # every bar goes to its line in the list
        self.assertEqual(chart.count('class="chart-bar"'), 1)  # only October has a bar; nothing drawn as a zero
        self.assertIn(f"September 2026: {NOT_COUNTED}", self.text(client))

    def test_the_printable_view_says_the_same(self):
        client = self.client()
        self.move("2026-10-03")
        self.say(client, "01/10/26", "30/11/26")
        printed = self.text(client, "/outcomes/print")
        self.assertIn("November 2026: 0 entries, 1 fewer than October 2026 (1 entry).", printed)


if __name__ == "__main__":
    import unittest
    unittest.main()
