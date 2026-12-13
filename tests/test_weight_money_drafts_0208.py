"""Tests for decision 0208 (part 2): Lane B's pet weight rule and Money plans drafts as regression checks, for the checks no earlier test proved: same-day, corrected, deleted, restored and switched-off weigh-ins; a stopped weight line surviving a fixed earlier reading; moves, money in, early entries, unsorted entries and corrections in a plan month; a vehicle's costs agreeing with the plan."""
from datetime import date

from test_health_weight_watch_0183 import BASE as WEIGHT_BASE, PETS, WEIGHTS, WatchTestCase
from test_money_plans import MAY, JUNE, PLANS, PlanCase
from test_my_views_sources_0166 import SourcesCase
from test_module_money import ACCOUNTS, BASE as MONEY_BASE, MONEY, MOVES
from dashboard.core import records_ledger as ledger, records_ledger_plans as plans, weight_watch


class WeightRuleTests(WatchTestCase):
    """The rules_alerts PLAN "Show the working" list, for the rule that shipped (decision 0183): the latest reading only."""

    def says(self, client=None) -> str:
        page = self.page("/attention", client or self.client())
        return self.text(page)

    def test_two_readings_on_one_day_the_one_recorded_last_is_the_one_compared_and_it_is_named(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-03", 9.1)
        self.weigh(pet, "2026-12-03", 9.8)  # weighed again the same day, inside
        self.assertEqual(self.lines(), [])
        self.weigh(pet, "2026-12-03", 9.0)  # and once more, outside
        (line,) = self.lines()
        self.assertIn("Rex weighed 9 kg on", line.words)
        self.assertEqual(self.says().count("Rex weighed"), 1)  # one line, not one for each reading of that day

    def test_a_much_older_reading_is_never_paired_with_the_latest_to_make_a_line(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-10-01", 8.0)  # long ago, outside the bound
        self.weigh(pet, "2026-12-03", 9.9)  # the latest, inside: nothing to say
        self.assertEqual(self.lines(), [])
        self.weigh(pet, "2026-12-10", 9.0)
        (line,) = self.lines()
        self.assertTrue(line.key.endswith("2026-12-10"), line.key)  # the crossing starts at the inside-to-outside change
        self.assertNotIn("2026-10-01", line.key)
        self.assertNotIn(self.show("2026-10-01"), line.words)  # the old date never appears in the sentence

    def test_a_corrected_weigh_in_changes_the_line_at_once_and_a_typo_in_the_date_is_followed(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-01", 10)
        later = self.weigh(pet, "2026-12-08", 9.1)
        self.assertEqual(len(self.lines()), 1)
        self.store.update(WEIGHTS, later, {"weight": 9.6})  # corrected to a number inside the bound
        self.assertEqual(self.lines(), [])
        self.store.update(WEIGHTS, later, {"weight": 9.2})
        self.assertIn("9.2 kg", self.lines()[0].words)
        self.store.update(WEIGHTS, later, {"day": "2026-11-20"})  # the day was a typo: now the 1 Dec reading is the latest
        self.assertEqual(self.lines(), [])

    def test_a_deleted_weigh_in_and_its_restore_are_followed(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-01", 10)
        low = self.weigh(pet, "2026-12-08", 9.1)
        self.store.delete(WEIGHTS, low)
        self.assertEqual(self.lines(), [])  # the line never outlives the reading it was about
        self.store.restore(WEIGHTS, low)
        self.assertEqual(len(self.lines()), 1)
        self.store.delete(WEIGHTS, low)
        only = self.weigh(pet, "2026-12-09", 9.4)
        self.store.delete(WEIGHTS, only)
        self.assertEqual(self.lines(), [])

    def test_a_stopped_line_stays_stopped_when_an_earlier_reading_of_the_same_run_is_corrected_or_deleted(self):
        pet = self.pet(below=9.5)
        first = self.weigh(pet, "2026-12-01", 9.1)
        self.weigh(pet, "2026-12-03", 9.0)
        client = self.client()
        client.post(f"/weight-watch/{pet}/stop", data={"_csrf": client.csrf, "key": self.lines()[0].key}, base_url=WEIGHT_BASE)
        self.assertTrue(self.lines()[0].stopped)
        self.store.update(WEIGHTS, first, {"day": "2026-12-02"})  # the first day was a typo: still one crossing
        self.assertTrue(self.lines()[0].stopped)
        self.store.delete(WEIGHTS, first)  # or that reading was a mistake and went
        self.assertTrue(self.lines()[0].stopped)
        self.store.restore(WEIGHTS, first)
        self.assertTrue(self.lines()[0].stopped)
        self.assertNotIn("Rex weighed", self.says(client))
        self.weigh(pet, "2026-12-05", 9.9)  # back inside, and a new crossing is told again
        self.weigh(pet, "2026-12-09", 9.2)
        self.assertFalse(self.lines()[0].stopped)

    def test_a_stopped_line_is_not_kept_for_a_new_crossing_that_begins_later(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-01", 9.1)
        client = self.client()
        client.post(f"/weight-watch/{pet}/stop", data={"_csrf": client.csrf, "key": self.lines()[0].key}, base_url=WEIGHT_BASE)
        self.weigh(pet, "2026-12-02", 9.7)
        self.weigh(pet, "2026-12-03", 9.1)
        self.assertFalse(self.lines()[0].stopped)

    def test_the_part_switched_off_says_nothing_anywhere_and_switched_on_says_it_again(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-03", 9.1)
        for page in ("/attention", "/"):
            self.assertIn("Rex weighed 9.1 kg", self.text(self.page(page, self.client())))
        self.conn.execute("UPDATE core__modules SET enabled = 0 WHERE name = 'pets'")
        self.conn.commit()
        for page in ("/attention", "/"):
            self.assertNotIn("Rex weighed", self.text(self.page(page, self.client())))
        self.conn.execute("UPDATE core__modules SET enabled = 1 WHERE name = 'pets'")
        self.conn.commit()
        self.assertIn("Rex weighed 9.1 kg", self.says())

    def test_reopening_and_restarting_show_one_line_for_one_crossing(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-01", 9.1)
        self.weigh(pet, "2026-12-03", 9.0)
        for _ in range(3):  # each page load is a new app, as after a restart
            self.assertEqual(self.says(self.client()).count("Rex weighed"), 1)
        self.assertEqual(len(self.lines()), 1)

    def test_kg_and_lb_are_compared_exactly_and_a_weigh_in_with_no_unit_is_kg(self):
        pet = self.pet(below=45.359237, unit="kg")  # exactly 100 lb, in the six places a record keeps
        self.weigh(pet, "2026-12-03", 100, unit="lb")  # exactly on the bound: inside
        self.assertEqual(self.lines(), [])
        self.weigh(pet, "2026-12-04", 99.9999, unit="lb")
        self.assertEqual(len(self.lines()), 1)
        other = self.pet(above=100, unit="lb", name="Luna")
        self.weigh(other, "2026-12-03", 45.359237, unit="kg")  # exactly 100 lb: inside
        self.assertEqual([line.name for line in self.lines()], ["Rex"])
        self.weigh(other, "2026-12-04", 45.359238, unit="kg")  # a millionth of a kg over
        self.assertEqual([line.name for line in self.lines()], ["Luna", "Rex"])
        self.conn.execute(f"UPDATE {WEIGHTS} SET unit = NULL WHERE pet = ?", (other,))
        self.assertEqual([line.name for line in self.lines()], ["Luna", "Rex"])  # no unit means kg, as every old weight
        self.assertEqual(weight_watch.convert(100, "lb", "kg"), weight_watch.LB_IN_KG * 100)


class MoneyPlanDraftTests(PlanCase):
    """Money plans PLAN "Acceptance walks" 2, 3 and 4 in the shipped words (decision 0154)."""

    def test_a_move_between_accounts_is_never_spending_never_unsorted_and_never_a_card_payment(self):
        savings = self.account("Savings", "savings", on="2026-01-01")
        card = self.account("Credit card", "credit_card", start="", on="2026-01-01")
        self.plan("group:groceries", "100.00")
        for target in (savings, card):
            self.store.create(MOVES, {"from_account": self.everyday, "to_account": target, "happened_on": "2026-05-21",
                                      "amount": "50.00"})
        view = self.view()
        self.assertEqual((view["moves"], view["unsorted"], view["income_out"], view["unplanned"],
                          view["unplanned_total"], view["card_payments"]), (2, 0, 0, 0, 0, 0))
        self.assertEqual(self.row("group:groceries")["out"], 0)
        move = self.conn.execute(f"SELECT id FROM {MOVES} ORDER BY id").fetchone()[0]
        self.store.delete(MOVES, move)
        self.assertEqual(self.view()["moves"], 1)

    def test_money_in_is_not_taken_off_what_a_month_passes_on(self):
        self.plan("pets_food", "100.00", carry="yes")
        self.spend(self.everyday, "30.00", day="2026-05-03", category="pets_food")
        self.spend(self.everyday, "30.00", day="2026-05-04", direction="in", category="pets_food")
        june = self.row("pets_food", JUNE)
        self.assertEqual((june["carried"], june["available"]), (7000, 17000))  # 100.00 - 30.00 out; the 30.00 back is apart

    def test_an_entry_before_the_accounts_starting_date_counts_in_its_month_in_what_carries_and_says_so(self):
        late = self.account("Cash", "cash", on="2026-05-20")
        self.plan("group:groceries", "100.00", carry="yes")
        self.spend(late, "7.00", day="2026-05-10", category="groceries_produce")
        self.assertEqual(self.row("group:groceries", JUNE)["carried"], 9300)
        client = self.client()
        shown = client.post("/ledger/money/plan", base_url=MONEY_BASE, data={"_csrf": client.csrf, "month": "2026-05"})
        page = shown.get_data(as_text=True)
        self.assertIn("Includes 1 entry before this account's starting date (7.00 AUD).", page)
        self.assertIn("does not change that account's balance", page)
        self.assertEqual([a["balance"] for a in ledger.accounts(self.conn, self.led) if a["name"] == "Cash"],
                         [100000])  # the 1,000.00 it started with: an earlier entry never changes the balance

    def test_unsorted_and_income_category_entries_are_said_apart_and_never_counted_as_spending(self):
        self.plan("group:groceries", "100.00")
        self.spend(self.everyday, "1.00", day="2026-05-03")
        self.spend(self.everyday, "2.00", day="2026-05-03")
        self.spend(self.everyday, "5.00", day="2026-05-04", category="income_wages")
        client = self.client()
        page = client.get("/ledger/money/plan?month=2026-05", base_url=MONEY_BASE).get_data(as_text=True)
        self.assertIn("Not sorted yet: 2 entries of Money out are outside these plans.", page)
        self.assertIn("1 entry of Money out with a Money coming in category. Outside this plan; check its category.", page)
        self.assertEqual(self.row("group:groceries")["out"], 0)
        self.assertEqual((self.view()["unsorted"], self.view()["income_out"], self.view()["unplanned"]), (2, 1, 0))

    def test_a_corrected_past_entry_recalculates_its_own_month_and_the_next_whichever_way_it_is_corrected(self):
        self.plan("group:groceries", "100.00", carry="yes")
        entry = self.spend(self.everyday, "40.00", day="2026-05-03", category="groceries_produce")
        self.assertEqual((self.row("group:groceries")["out"], self.row("group:groceries", JUNE)["carried"]), (4000, 6000))
        self.store.update(MONEY, entry, {"happened_on": "2026-06-02"})  # a wrong month
        self.assertEqual((self.row("group:groceries")["out"], self.row("group:groceries", JUNE)["out"],
                          self.row("group:groceries", JUNE)["carried"]), (0, 4000, 10000))
        self.store.update(MONEY, entry, {"happened_on": "2026-05-03", "category": "pets_food"})  # a wrong category
        self.assertEqual((self.row("group:groceries")["out"], self.view()["unplanned"]), (0, 1))
        self.store.update(MONEY, entry, {"category": "groceries_produce", "direction": "in"})  # money in, not out
        self.assertEqual((self.row("group:groceries")["out"], self.row("group:groceries")["in"]), (0, 4000))
        self.store.update(MONEY, entry, {"direction": "out"})
        self.store.delete(MONEY, entry)
        self.assertEqual(self.row("group:groceries", JUNE)["carried"], 10000)
        self.store.restore(MONEY, entry)
        self.assertEqual(self.row("group:groceries", JUNE)["carried"], 6000)

    def test_an_account_in_another_currency_is_not_in_the_plan_or_its_carry(self):
        usd = self.store.create(ACCOUNTS, {"name": "Travel card", "kind": "everyday", "currency": "USD",
                                           "starting_on": "2026-01-01"})
        self.plan("group:groceries", "100.00", carry="yes")
        self.spend(usd, "60.00", day="2026-05-03", category="groceries_produce")
        self.assertEqual((self.row("group:groceries")["out"], self.row("group:groceries", JUNE)["carried"]), (0, 10000))
        self.assertEqual(self.view(currency="USD")["plans"], [])


class MoneyPlanAndCostsAgreeTests(SourcesCase):
    """Money plans and My views' running costs (decisions 0154, 0166 and 0187) read the same Money out: it counts once in each."""

    def setUp(self):
        super().setUp()
        self.led = ledger.of_module(self.registry, "money")
        self.plan = self.store.create(PLANS, {"scope": "transport_fuel", "amount": "200.00", "starts_on": "2026-11-01"})
        self.other = self.account("Joint account", "AUD")

    def month(self):
        return next(p for p in plans.month(self.conn, self.led, date(2026, 11, 1), "AUD")["plans"]
                    if p["scope"] == "transport_fuel")

    def car_total(self, first=date(2026, 11, 1), last=date(2026, 11, 30)):
        blocks = ledger.costs(self.conn, self.led, "vehicle", self.car, first, last)
        return sum(b["total"] for b in blocks if b["currency"] == "AUD")

    def test_a_fuel_entry_counts_once_in_the_plan_and_once_in_the_cars_costs_and_money_in_and_moves_not_at_all(self):
        fuel = self.money("60.00", "2026-11-03")
        self.money("15.00", "2026-11-04", direction="in")
        self.store.create(MOVES, {"from_account": self.aud, "to_account": self.other, "happened_on": "2026-11-05",
                                  "amount": "99.00"})
        self.assertEqual((self.month()["out"], self.car_total()), (6000, 6000))
        self.assertEqual(self.month()["in"], 1500)
        self.store.update(MONEY, fuel, {"amount": "65.00"})
        self.assertEqual((self.month()["out"], self.car_total()), (6500, 6500))
        self.store.delete(MONEY, fuel)
        self.assertEqual((self.month()["out"], self.car_total()), (0, 0))
        self.store.restore(MONEY, fuel)
        self.assertEqual((self.month()["out"], self.car_total()), (6500, 6500))

    def test_month_by_month_follows_a_corrected_date_as_the_plan_does(self):
        fuel = self.money("60.00", "2026-10-29")
        first, last = date(2026, 10, 1), date(2026, 11, 30)

        def by_month():
            (block,) = ledger.costs_by_month(self.conn, self.led, "vehicle", self.car, first, last)
            return [(m["first"].month, m["total"], m["count"]) for m in block["months"]]
        self.assertEqual(by_month(), [(10, 6000, 1), (11, 0, 0)])
        self.assertEqual(self.month()["out"], 0)
        self.store.update(MONEY, fuel, {"happened_on": "2026-11-02"})
        self.assertEqual(by_month(), [(10, 0, 0), (11, 6000, 1)])
        self.assertEqual(self.month()["out"], 6000)

    def test_an_entry_with_no_category_is_in_the_cars_costs_but_outside_every_plan_and_said_so(self):
        self.money("20.00", "2026-11-03", category="")
        self.assertEqual(self.car_total(), 2000)
        view = plans.month(self.conn, self.led, date(2026, 11, 1), "AUD")
        self.assertEqual((view["unsorted"], self.month()["out"]), (1, 0))
