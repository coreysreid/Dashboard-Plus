"""Tests for Money plans (decision 0154): monthly amounts per group or category compared with confirmed Money out, moves and money back kept out, carrying unused amounts, a yearly cost spread over months, one currency at a time, Show, the pages and the Smith example."""
import shutil
from datetime import date

from support import ROOT, TempDirTestCase
from dashboard.core import db, modules, records, records_ledger as ledger, records_ledger_plans as plans, settings
from dashboard.core import sync_sharing
import load_example
from test_module_money import ACCOUNTS, BASE, MONEY, MOVES, MoneyCase, TODAY

PLANS = "money__budgets"
MAY, JUNE, JULY = date(2026, 5, 1), date(2026, 6, 1), date(2026, 7, 1)


class PlanCase(MoneyCase):
    def setUp(self):
        super().setUp()
        self.everyday = self.account(on="2026-01-01")

    def plan(self, scope, amount, starts="2026-05-01", ends=None, carry="no", **more):
        return self.store.create(PLANS, dict(scope=scope, amount=amount, starts_on=starts, ends_on=ends, carry=carry,
                                             **more))

    def view(self, first=MAY, currency="AUD"):
        return plans.month(self.conn, self.led, first, currency)

    def row(self, scope, first=MAY, currency="AUD"):
        return next(p for p in self.view(first, currency)["plans"] if p["scope"] == scope)

    def worked_example(self):
        """Lane B's invented May: Groceries 400.00, Vehicle registration 100.00, money back and a move."""
        savings = self.account("Savings", "savings", on="2026-01-01")
        self.plan("group:groceries", "400.00")
        self.plan("transport_registration_tax", "100.00")
        self.spend(self.everyday, "120.00", day="2026-05-03", category="groceries_produce")
        self.first_90 = self.spend(self.everyday, "90.00", day="2026-05-17", category="groceries_other_grocery")
        self.spend(self.everyday, "20.00", day="2026-05-18", direction="in", category="groceries_other_grocery")
        self.spend(self.everyday, "130.00", day="2026-05-20", category="transport_registration_tax")
        self.store.create(MOVES, {"from_account": self.everyday, "to_account": savings, "happened_on": "2026-05-21",
                                  "amount": "50.00"})


class ArithmeticTests(PlanCase):
    def test_lane_b_worked_example(self):
        self.worked_example()
        groceries = self.row("group:groceries")
        self.assertEqual((groceries["out"], groceries["in"], groceries["left"]), (21000, 2000, 19000))
        self.assertEqual(plans.left_words(groceries, "AUD"), "Under budget: 190.00 AUD left in this plan")
        registration = self.row("transport_registration_tax")
        self.assertEqual(plans.left_words(registration, "AUD"), "30.00 AUD more recorded than planned")
        self.assertEqual(self.view()["moves"], 1)
        self.assertEqual(sum(p["out"] for p in self.view()["plans"]), 34000)  # the 50.00 move is not in it

    def test_money_in_is_never_taken_off_money_out(self):
        self.plan("groceries_produce", "50.00")
        self.spend(self.everyday, "30.00", day="2026-05-03", category="groceries_produce")
        self.spend(self.everyday, "30.00", day="2026-05-04", direction="in", category="groceries_produce")
        found = self.row("groceries_produce")
        self.assertEqual((found["out"], found["in"], found["left"]), (3000, 3000, 2000))

    def test_only_confirmed_undeleted_out_counts_once(self):
        self.plan("group:groceries", "100.00")
        self.spend(self.everyday, "10.00", day="2026-05-03", category="groceries_produce")
        gone = self.spend(self.everyday, "40.00", day="2026-05-04", category="groceries_produce")
        self.store.delete(MONEY, gone)
        self.conn.execute(f"UPDATE {MONEY} SET review_status = 'pending' WHERE id = "
                          f"{self.spend(self.everyday, '5.00', day='2026-05-05', category='groceries_produce')}")
        self.conn.commit()
        self.assertEqual(self.row("group:groceries")["out"], 1000)

    def test_a_zero_plan_with_nothing_recorded_says_so(self):
        self.plan("leisure_streaming", "0.00")
        self.assertEqual(plans.left_words(self.row("leisure_streaming"), "AUD"), "Nothing recorded against this plan yet")

    def test_what_is_left_outside_every_plan_is_said(self):
        card = self.account("Credit card", "credit_card", start="", on="2026-01-01")
        self.plan("group:groceries", "100.00")
        self.spend(self.everyday, "1.00", day="2026-05-03")  # not sorted yet
        self.spend(self.everyday, "2.00", day="2026-05-03", category="income_wages")  # out with an income category
        self.spend(self.everyday, "3.00", day="2026-05-03", category="pets_food")  # no plan
        self.spend(card, "4.00", day="2026-05-03", direction="in")  # a card payment typed as money in
        view = self.view()
        self.assertEqual((view["unsorted"], view["income_out"], view["unplanned"], view["unplanned_total"],
                          view["card_payments"]), (1, 1, 1, 300, 1))
        self.assertEqual(self.row("group:groceries")["out"], 0)

    def test_an_entry_before_the_starting_date_counts_with_its_caveat(self):
        late = self.account("Cash", "cash", on="2026-05-20")
        self.plan("group:groceries", "100.00")
        self.spend(late, "7.00", day="2026-05-10", category="groceries_produce")
        found = self.row("group:groceries")
        self.assertEqual((found["out"], found["early_count"], found["early"]), (700, 1, 700))


class CarryTests(PlanCase):
    def test_carry_unused_amount_and_recalculate_after_a_correction(self):
        self.worked_example()
        groceries = self.store.conn.execute(f"SELECT id FROM {PLANS} WHERE scope = 'group:groceries'").fetchone()[0]
        self.store.update(PLANS, groceries, {"carry": "yes"})
        june = self.row("group:groceries", JUNE)
        self.assertEqual((june["carried"], june["available"]), (19000, 59000))
        self.assertEqual(plans.available_words(june, "AUD", JUNE),
                         "Planned 400.00 AUD + 190.00 AUD unused from May = 590.00 AUD available")
        self.store.update(MONEY, self.first_90, {"amount": "100.00"})
        self.assertEqual(self.row("group:groceries", JUNE)["carried"], 18000)
        self.store.update(PLANS, groceries, {"carry": "no"})
        self.assertEqual(self.row("group:groceries", JUNE)["available"], 40000)

    def test_an_overspend_carries_nothing_and_an_ended_plan_stops(self):
        self.plan("group:dining", "100.00", carry="yes", ends="2026-06-30")
        self.spend(self.everyday, "130.00", day="2026-05-03", category="dining_cafe")
        self.assertEqual(self.row("group:dining", JUNE)["carried"], 0)
        self.assertEqual(self.view(JULY)["plans"], [])
        self.assertEqual(plans.carried_into(self.conn, self.led, "group:dining", "AUD", JULY)[0], 10000)
        self.plan("group:dining", "10.00", starts="2026-08-01")  # a gap in July: nothing jumps it
        self.assertEqual(self.row("group:dining", date(2026, 8, 1))["carried"], 0)

    def test_carry_runs_over_several_months(self):
        self.plan("pets_food", "50.00", starts="2026-03-01", carry="yes")
        self.spend(self.everyday, "20.00", day="2026-04-10", category="pets_food")
        self.assertEqual(self.row("pets_food", MAY)["available"], 5000 + 5000 + 3000)


class IrregularTests(PlanCase):
    def test_spread_rounds_up_to_the_cent(self):
        self.assertEqual(plans.spread(120000, 12), 10000)
        self.assertEqual(plans.spread(100000, 12), 8334)
        self.assertEqual(plans.spread(1, 3), 1)

    def test_twelve_shares_with_carry_add_up_and_the_payment_counts_once(self):
        client = self.client()
        form = {"_csrf": client.csrf, "scope": "transport_registration_tax", "amount": "1200.00", "due": "2027-05",
                "months": "12"}
        page = client.post("/ledger/money/plan/irregular", base_url=BASE, data=form)
        text = page.get_data(as_text=True)
        self.assertEqual(page.headers["Cache-Control"], "no-store")
        self.assertIn("If you want to plan across 12 months, that is 100.00 AUD a month.", text)
        self.assertIn("Setting aside in this plan does not move money.", text)
        saved = client.post("/ledger/money/plan/irregular", base_url=BASE, data=dict(form, plan="spread"))
        self.assertEqual(saved.status_code, 302)
        row = dict(self.conn.execute(f"SELECT * FROM {PLANS}").fetchone())
        self.assertEqual((row["amount"], row["carry"], row["starts_on"], row["ends_on"]),
                         (10000, "yes", "2026-06-01", "2027-05-01"))
        self.spend(self.everyday, "1200.00", day="2026-11-20", category="transport_registration_tax")
        self.assertEqual(self.row("transport_registration_tax", date(2026, 11, 1))["out"], 120000)
        may = self.row("transport_registration_tax", date(2027, 5, 1))
        # Paid in November, more than the six shares so far: 0.00 carries on, never a debt, and the shares from
        # December gather again.
        self.assertEqual(self.row("transport_registration_tax", date(2026, 12, 1))["carried"], 0)
        self.assertEqual(may["available"], 10000 * 6)
        again = client.post("/ledger/money/plan/irregular", base_url=BASE, data=dict(form, plan="once"))
        self.assertIn("already has a plan", again.get_data(as_text=True))  # never a second plan for it

    def test_one_plan_for_the_month_only(self):
        client = self.client()
        client.post("/ledger/money/plan/irregular", base_url=BASE, data={
            "_csrf": client.csrf, "scope": "insurance_finance_home_insurance", "amount": "1000.00", "due": "2027-03",
            "months": "12", "plan": "once"})
        row = dict(self.conn.execute(f"SELECT * FROM {PLANS}").fetchone())
        self.assertEqual((row["amount"], row["starts_on"], row["ends_on"]), (100000, "2027-03-01", "2027-03-01"))

    def test_the_odd_cent_is_shown(self):
        client = self.client()
        text = client.post("/ledger/money/plan/irregular", base_url=BASE, data={
            "_csrf": client.csrf, "scope": "insurance_finance_home_insurance", "amount": "1000.00", "due": "2027-03",
            "months": "12"}).get_data(as_text=True)
        self.assertIn("that is 83.34 AUD a month", text)
        self.assertIn("0.08 more than 1,000.00", text)


class RuleTests(PlanCase):
    def test_a_group_and_its_category_cannot_both_be_planned(self):
        self.plan("group:transport", "300.00")
        self.assertEqual(self.problems(PLANS, {"scope": "transport_registration_tax", "amount": "10",
                                               "starts_on": "2026-06-01", "carry": "no"})["scope"],
                         "Getting around already has a plan for this month. Change that plan or end it before "
                         "planning Vehicle registration separately.")
        self.assertIn("already has a plan for these months", self.problems(
            PLANS, {"scope": "group:transport", "amount": "1", "starts_on": "2026-09-01", "carry": "no"})["scope"])
        self.plan("group:transport", "300.00", starts="2025-01-01", ends="2026-04-30")  # earlier months are fine

    def test_months_are_saved_as_their_first_day_and_in_order(self):
        made = self.plan("group:pets", "10.00", starts="2026-05-17", ends="2026-08-09")
        row = self.store.get(PLANS, made)
        self.assertEqual((row["starts_on"], row["ends_on"]), ("2026-05-01", "2026-08-01"))
        self.assertIn("ends_on", self.problems(PLANS, {"ends_on": "2026-04-30"}, made))

    def test_only_money_out_groups_and_categories(self):
        base = {"amount": "1", "starts_on": "2026-05-01", "carry": "no"}
        for scope in ("group:income", "income_wages", "pizza", "group:pizza"):
            self.assertIn("Money out", self.problems(PLANS, dict(base, scope=scope))["scope"], scope)
        self.assertIn("at least 0", self.problems(PLANS, dict(base, scope="pets_food", amount="-1"))["amount"])

    def test_one_currency_per_plan_never_converted(self):
        pounds = self.account("Pounds", "everyday", currency="GBP", on="2026-01-01")
        self.plan("group:groceries", "100.00")
        self.plan("group:groceries", "80.00", currency="gbp")
        self.spend(self.everyday, "10.00", day="2026-05-02", category="groceries_produce")
        self.spend(pounds, "7.00", day="2026-05-02", category="groceries_produce")
        self.assertEqual(self.row("group:groceries", currency="AUD")["out"], 1000)
        self.assertEqual(self.row("group:groceries", currency="GBP")["out"], 700)
        self.assertEqual(self.store.get(PLANS, 1)["currency"], "AUD")  # from Settings
        self.assertIn("three-letter", self.problems(PLANS, {"scope": "pets_food", "amount": "1", "currency": "pounds",
                                                            "starts_on": "2026-05-01", "carry": "no"})["currency"])
        page = self.client().get("/ledger/money/plan?month=2026-05&currency=GBP", base_url=BASE).get_data(as_text=True)
        self.assertIn("In GBP.", page)
        self.assertIn("Show AUD", page)

    def test_a_put_away_category_keeps_its_plan_readable(self):
        made = self.plan("pets_food", "10.00")
        self.store.create("money__categories", {"key": "pets_food", "archived": "yes"})
        self.assertTrue(self.row("pets_food")["archived"])
        self.store.update(PLANS, made, {"amount": "12.00"})  # an existing plan can still be changed
        self.assertIn("put away", self.problems(PLANS, {"scope": "pets_food", "amount": "1",
                                                        "starts_on": "2027-01-01", "carry": "no"})["scope"])


class ChangeTests(PlanCase):
    def test_a_new_amount_from_a_month_keeps_earlier_months(self):
        made = self.plan("group:groceries", "400.00", carry="yes")
        client = self.client()
        response = client.post(f"/ledger/money/plan/{made}/change", base_url=BASE,
                               data={"_csrf": client.csrf, "from": "2026-07", "amount": "450.00"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.row("group:groceries", JUNE)["planned"], 40000)
        july = self.row("group:groceries", JULY)
        self.assertEqual((july["planned"], july["carried"]), (45000, 80000))  # carry goes on across the change

    def test_one_month_only(self):
        made = self.plan("group:groceries", "400.00")
        client = self.client()
        client.post(f"/ledger/money/plan/{made}/change", base_url=BASE,
                    data={"_csrf": client.csrf, "from": "2026-06", "amount": "0", "only": "yes"})
        self.assertEqual([self.row("group:groceries", m)["planned"] for m in (MAY, JUNE, JULY)], [40000, 0, 40000])
        client.post(f"/ledger/money/plan/{made}/change", base_url=BASE,
                    data={"_csrf": client.csrf, "from": "2026-05", "amount": "300", "only": "yes"})
        self.assertEqual([self.row("group:groceries", m)["planned"] for m in (MAY, JUNE, JULY)], [30000, 0, 40000])
        bad = client.post(f"/ledger/money/plan/{made}/change", base_url=BASE,
                          data={"_csrf": client.csrf, "from": "1999-01", "amount": "x"})
        self.assertEqual(bad.status_code, 422)


class PrivacyTests(PlanCase):
    def test_plans_start_only_on_this_computer_and_take_no_helper_suggestions(self):
        info = self.registry[PLANS]
        self.assertEqual(sync_sharing.rules(self.conn, info).list, "local")
        self.assertFalse(info.table.suggestions)
        self.assertTrue(info.table.columns["amount"].sensitive)
        self.plan("group:groceries", "400.00")
        lines = self.conn.execute(f"SELECT COUNT(*) FROM core__sync_changes WHERE table_name = '{PLANS}'")
        self.assertEqual(lines.fetchone()[0], 0)

    def test_amounts_only_after_a_pressed_show(self):
        self.worked_example()
        client = self.client()
        for path in ("/ledger/money/plan?month=2026-05", "/ledger/money/plan?month=2026-05&show=1", f"/t/{PLANS}"):
            page = client.get(path, base_url=BASE).get_data(as_text=True)
            for secret in ("400.00", "210.00", "190.00", "30.00 AUD more"):
                self.assertNotIn(secret, page, path)
        hidden = client.get("/ledger/money/plan?month=2026-05", base_url=BASE).get_data(as_text=True)
        self.assertIn("Show amounts", hidden)
        self.assertIn("Groceries", hidden)
        shown = client.post("/ledger/money/plan", base_url=BASE, data={"_csrf": client.csrf, "month": "2026-05"})
        self.assertEqual(shown.headers["Cache-Control"], "no-store")
        page = shown.get_data(as_text=True)
        for words in ("Planned 400.00 AUD", "2 entries, 210.00 AUD", "190.00 AUD left in this plan",
                      "30.00 AUD more recorded than planned", "Money back is shown on its own line; it has not "
                      "reduced Money out or what is left in this plan.", "<svg", "1 move between your accounts, left out"):
            self.assertIn(words, page)
        for words in ("you failed", "over budget", "overspent", "all spending"):
            self.assertNotIn(words, page.lower())
        self.assertEqual(client.post("/ledger/money/plan", base_url=BASE, data={}).status_code, 400)


class PageTests(PlanCase):
    def test_every_plan_page_renders(self):
        made = self.plan("group:groceries", "400.00")
        client = self.client()
        for path in ("/ledger/money/plan", "/ledger/money/plan?month=1800-13", "/ledger/money/plan/irregular",
                     f"/ledger/money/plan/{made}/change", f"/t/{PLANS}", f"/t/{PLANS}/new", f"/t/{PLANS}/{made}"):
            self.assertEqual(client.get(path, base_url=BASE).status_code, 200, path)
        self.assertEqual(client.get("/ledger/money/plan/99/change", base_url=BASE).status_code, 404)
        form = client.get(f"/t/{PLANS}/new", base_url=BASE).get_data(as_text=True)
        self.assertIn('<option value="group:groceries">All of Groceries</option>', form)
        self.assertNotIn('value="group:income"', form)
        self.assertIn("No, start fresh each month", form)
        self.assertIn("Groceries, the whole group", client.get(f"/t/{PLANS}", base_url=BASE).get_data(as_text=True))
        home = client.get("/", base_url=BASE).get_data(as_text=True)
        self.assertIn("/ledger/money/plan", home)
        today = client.get("/ledger/money/plan", base_url=BASE).get_data(as_text=True)
        self.assertIn("3 days left in November, counting today", today)
        self.assertIn("This shows only transactions recorded in Money.", today)
        self.assertIn("It does not move or reserve money.", today)

    def test_each_plan_value_keeps_its_column_name_on_a_phone_and_paper_drops_the_buttons(self):
        self.plan("group:groceries", "400.00")
        page = self.client().get("/ledger/money/plan", base_url=BASE).get_data(as_text=True)
        for label in ("Planned", "Money out recorded", "Left in this plan"):
            self.assertIn(f'<td data-label="{label}">', page)
        table = page.split("data-plan-table", 1)[1].split("</table>", 1)[0]
        self.assertNotIn("<td>", table)  # a value without its column name would start with a bare colon
        self.assertIn('class="actions plan-tools"', page)  # Show amounts is screen-only
        self.assertIn("header, .plan-tools, .cal-nav { display: none; }", page)

    def test_an_empty_month_offers_a_plan(self):
        page = self.client().get("/ledger/money/plan?month=2026-01", base_url=BASE).get_data(as_text=True)
        self.assertIn("Nothing in Money plans for January 2026", page)
        self.assertIn("Plan an amount for a month", page)

    def test_the_month_page_says_money_back_is_not_taken_off(self):
        self.spend(self.everyday, "20.00", day="2026-11-03", direction="in", category="groceries_produce")
        page = self.client().get("/ledger/money/month?month=2026-11", base_url=BASE).get_data(as_text=True)
        self.assertIn("Money back stays in Money in, in the month it came back, and is never taken off Money out. "
                      "You can link it to the purchase it was for on the Money in's own page.", page)
        self.assertIn("/ledger/money/plan?month=2026-11", page)

    def test_days_left_in_words(self):
        self.assertEqual(plans.days_words(date(2026, 11, 1), date(2026, 11, 30)), "Today is the last day of November")
        self.assertEqual(plans.days_words(date(2026, 10, 1), TODAY), "October has ended")
        self.assertEqual(plans.days_words(date(2026, 12, 1), TODAY), "December has not started yet")


class LoadingTests(TempDirTestCase):
    def test_a_plan_list_that_could_travel_does_not_load(self):
        folder = self.tmp / "broken" / "money"
        shutil.copytree(ROOT / "modules" / "money", folder)
        text = (folder / "tables.toml").read_text(encoding="utf-8")
        before, after = text.split("[tables.budgets]", 1)
        (folder / "tables.toml").write_text(before + "[tables.budgets]" + after.replace('travels = "never"\n', "", 1),
                                            encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        self.assertIn("table 'budgets'", " ".join(caught.exception.problems))

    def test_the_smith_household_has_invented_plans(self):
        load_example.load("smith", self.tmp / "smith", today=TODAY)
        conn = db.connect(self.tmp / "smith" / "dashboard.db")
        self.addCleanup(conn.close)
        found, _ = modules.discover(ROOT / "modules")
        led = ledger.of_module(records.build_registry(found), "money")
        self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {PLANS}").fetchone()[0], 4)
        view = plans.month(conn, led, TODAY.replace(day=1), "AUD")
        self.assertEqual(len(view["plans"]), 4)
        self.assertEqual({r[0] for r in conn.execute(f"SELECT currency FROM {PLANS}")}, {"AUD"})
        self.assertEqual(conn.execute(f"SELECT starts_on FROM {PLANS} LIMIT 1").fetchone()[0][8:], "01")
