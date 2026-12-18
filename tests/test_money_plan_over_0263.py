"""Tests for one Money plan over 12 months (decision 0263): each month's Money out recorded in the plan's group or category with what was available and left, worked out as that month's own page does, a month without a plan said so, and the bars and table only after Show."""
from datetime import date

from test_money_plans import JUNE, MAY, PLANS, PlanCase
from test_module_money import BASE
from dashboard.core import records_ledger_plans as plans


class OverMonthsTests(PlanCase):
    def test_each_month_matches_its_own_plan_page(self):
        self.plan("group:groceries", "100.00", starts="2026-04-01", carry="yes")
        self.spend(self.everyday, "30.00", day="2026-04-10", category="groceries_produce")
        self.spend(self.everyday, "150.00", day="2026-05-10", category="groceries_produce")
        self.spend(self.everyday, "20.00", day="2026-06-10", category="groceries_produce")
        found = plans.over_months(self.conn, self.led, "group:groceries", "AUD", JUNE)
        self.assertEqual([m["first"] for m in found][-3:], [date(2026, 4, 1), MAY, JUNE])
        for m in found[-3:]:
            page = self.row("group:groceries", m["first"])
            self.assertEqual((m["planned"], m["carried"], m["available"], m["out"], m["left"]),
                             (page["planned"], page["carried"], page["available"], page["out"], page["left"]))
        self.assertEqual(found[-2]["carried"], 7000)  # April's unused 70.00
        self.assertEqual(found[-1]["carried"], 2000)  # May's 170.00 available less 150.00
        self.assertEqual(len(found), 12)

    def test_a_month_without_a_plan_has_no_planned_amount_and_carries_nothing(self):
        self.plan("pets_food", "50.00", starts="2026-03-01", ends="2026-03-31", carry="yes")
        self.plan("pets_food", "50.00", starts="2026-05-01", carry="yes")
        self.spend(self.everyday, "12.00", day="2026-04-03", category="pets_food")
        found = {m["first"]: m for m in plans.over_months(self.conn, self.led, "pets_food", "AUD", MAY)}
        april = found[date(2026, 4, 1)]
        self.assertEqual((april["planned"], april["available"], april["left"], april["out"]), (None, None, None, 1200))
        self.assertEqual(found[MAY]["carried"], 0)
        self.assertIsNone(found[date(2025, 6, 1)]["planned"])

    def test_drawn_only_after_show_with_an_equal_table(self):
        self.plan("group:groceries", "400.00", starts="2026-04-01")
        self.spend(self.everyday, "120.00", day="2026-05-03", category="groceries_produce")
        self.spend(self.everyday, "1,000.00", day="2026-04-03", category="groceries_produce")
        client = self.client()
        hidden = client.get("/ledger/money/plan?month=2026-05&over=group:groceries", base_url=BASE)
        self.assertNotIn("Draw over 12 months", hidden.get_data(as_text=True))
        self.assertNotIn("1,000.00", hidden.get_data(as_text=True))
        shown = client.post("/ledger/money/plan", base_url=BASE, data={
            "_csrf": client.csrf, "month": "2026-05", "over": "group:groceries"}).get_data(as_text=True)
        self.assertIn("One plan over 12 months", shown)
        self.assertIn("data-plan-over-drawn", shown)
        self.assertIn("May 2026: 120.00 AUD recorded, 400.00 AUD available", shown)
        self.assertIn("March 2026: 0.00 AUD recorded, no plan this month", shown)
        self.assertIn('<tr id="over-2026-04">', shown)
        self.assertIn("600.00 AUD more recorded than planned", shown)
        self.assertIn("No plan this month", shown)
        self.assertIn('<input type="hidden" name="over" value="group:groceries">', shown)  # kept on Earlier month

    def test_only_a_plan_on_this_page_can_be_drawn(self):
        self.plan("group:groceries", "400.00")
        client = self.client()
        shown = client.post("/ledger/money/plan", base_url=BASE, data={
            "_csrf": client.csrf, "month": "2026-05", "over": "pets_food"}).get_data(as_text=True)
        self.assertIn("Draw over 12 months", shown)
        self.assertNotIn("data-plan-over-drawn", shown)
