"""Tests for A year in Money (decision 0172): Lane B's acceptance checks that apply to the view (arithmetic, currencies, moves, money back, partial records, privacy before and after Show, print), the year from a chosen month, an empty year, Money switched off, the temporary tax time list, and the 320px browser check."""
from datetime import date

from support import ROOT, freeze_today
from dashboard.core import dates, records_ledger as ledger, records_ledger_year as year, settings
from test_module_money import ACCOUNTS, BASE, CATEGORIES, MONEY, MOVES, MoneyCase

LINKS = "money__money_back"
NOW = date(2028, 7, 1)  # every invented 2027 and 2027-28 entry is in the past
Y2027 = (date(2027, 1, 1), date(2027, 12, 31))


class YearCase(MoneyCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, NOW)
        self.everyday = self.account(on="2027-01-01")
        self.savings = self.account("Savings", "savings", on="2027-01-01")

    def view(self, first=Y2027[0], last=Y2027[1], currency="AUD"):
        return year.year(self.conn, self.led, first, last, currency)

    def worked_example(self):
        """Lane B's invented AUD year: Groceries 120.00 + 80.00, Petrol and diesel 50.00, Pharmacy 10.00 before its
        account's starting date, 20.00 Money in and a 100.00 move."""
        self.late = self.account("Cash", "cash", on="2027-06-01")
        self.out_120 = self.spend(self.everyday, "120.00", day="2027-05-03", category="groceries_produce",
                                  payee="Example Grocer")
        self.out_80 = self.spend(self.everyday, "80.00", day="2027-05-17", category="groceries_other_grocery")
        self.fuel = self.spend(self.everyday, "50.00", day="2027-06-02", category="transport_fuel")
        self.pharmacy = self.spend(self.late, "10.00", day="2027-03-01", category="health_pharmacy")
        self.back = self.spend(self.everyday, "20.00", day="2027-06-10", direction="in",
                               category="income_gifts_received")
        self.store.create(MOVES, {"from_account": self.everyday, "to_account": self.savings,
                                  "happened_on": "2027-07-01", "amount": "100.00"})

    def side(self, view, direction):
        return {g["name"]: g["total"] for g in view[direction]["groups"]}

    def show(self, client, **form):
        values = {"_csrf": client.csrf, "period": "calendar", "year": "2027", "currency": "AUD"}
        values.update(form)
        return client.post("/ledger/money/year", base_url=BASE, data=values)


class ArithmeticTests(YearCase):
    def test_lane_b_worked_example(self):  # acceptance 1 and the plan's own sentence
        self.worked_example()
        view = self.view()
        self.assertEqual(self.side(view, "out"), {"Groceries": 20000, "Getting around": 5000, "Health": 1000})
        self.assertEqual((view["out"]["total"], view["in"]["total"], view["moves"]), (26000, 2000, 1))
        self.assertEqual(year.summary(view), "200.00 AUD Groceries; 50.00 AUD Getting around; 10.00 AUD Health; "
                                             "260.00 AUD Money out recorded. 20.00 AUD Money in recorded. "
                                             "1 move left out.")

    def test_a_correction_recalculates_with_no_second_entry(self):  # acceptance 6
        self.worked_example()
        self.store.update(MONEY, self.out_80, {"amount": "85.00"})
        view = self.view()
        self.assertEqual((self.side(view, "out")["Groceries"], view["out"]["total"], view["out"]["count"]),
                         (20500, 26500, 4))

    def test_delete_and_restore_leave_no_ghost(self):  # acceptance 6
        self.worked_example()
        self.store.delete(MONEY, self.out_120)
        self.assertEqual(self.view()["out"]["total"], 14000)
        self.store.restore(MONEY, self.out_120)
        self.assertEqual(self.view()["out"]["total"], 26000)

    def test_pending_entries_are_not_counted(self):  # only accepted entries, as on the month page
        pending = self.spend(self.everyday, "5.00", day="2027-02-01", category="groceries_produce")
        self.conn.execute(f"UPDATE {MONEY} SET review_status = 'pending' WHERE id = ?", (pending,))
        self.conn.commit()
        self.assertEqual(self.view()["count"], 0)

    def test_months_add_up_to_the_year(self):  # acceptance 1: monthly columns reconcile
        self.worked_example()
        view = self.view()
        self.assertEqual(len(view["months"]), 12)
        self.assertEqual(sum(m["out"] for m in view["months"]), view["out"]["total"])
        self.assertEqual(sum(m["in"] for m in view["months"]), view["in"]["total"])
        may = next(m for m in view["months"] if m["key"] == "2027-05")
        self.assertEqual((may["out"], may["out_count"]), (20000, 2))

    def test_before_the_starting_date_is_counted_once_and_named(self):  # acceptance 3
        self.worked_example()
        view = self.view()
        self.assertEqual((view["early_count"], view["early"]), (1, 1000))
        cash = next(a for a in ledger.accounts(self.conn, self.led) if a["name"] == "Cash")
        self.assertEqual(cash["balance"], 100000)  # the account's balance still leaves it out


class CategoryTests(YearCase):
    def test_unsorted_unknown_and_unusual_keep_their_amounts(self):  # acceptance 4
        self.spend(self.everyday, "10.00", day="2027-02-01")
        unknown = self.spend(self.everyday, "7.00", day="2027-02-02", category="groceries_produce")
        self.conn.execute(f"UPDATE {MONEY} SET category = 'retired_old_key' WHERE id = ?", (unknown,))
        self.conn.commit()
        self.spend(self.everyday, "3.00", day="2027-02-03", category="income_wages")  # out, an income category
        self.spend(self.everyday, "4.00", day="2027-02-04", direction="in", category="groceries_produce")
        view = self.view()
        out = {g["name"]: g for g in view["out"]["groups"]}
        self.assertEqual(out["Not sorted yet"]["total"], 1000)
        self.assertEqual(out[year.NEEDS_REVIEW]["total"], 700)
        self.assertEqual(out[year.OUTSIDE["out"]]["categories"][0]["name"], "Wages and salary")
        self.assertEqual(view["out"]["total"], 2000)
        self.assertEqual({g["name"]: g["total"] for g in view["in"]["groups"]}, {year.OUTSIDE["in"]: 400})
        self.assertEqual((view["unsorted"], view["needs_review"], view["outside"]), (1, 1, 2))
        offered = {i["value"] for side in year.choices(view).values() for i in side}
        self.assertNotIn("out:retired_old_key", offered)  # never offered for tax time until corrected
        self.assertIn("out:", offered)

    def test_rename_and_put_away_keep_the_amount(self):  # acceptance 5
        self.spend(self.everyday, "45.00", day="2027-02-01", category="health_pharmacy")
        self.store.create(CATEGORIES, {"key": "health_pharmacy", "name": "Chemist", "archived": "yes"})
        leaf = self.view()["out"]["groups"][0]["categories"][0]
        self.assertEqual((leaf["name"], leaf["total"], leaf["put_away"]), ("Chemist", 4500, True))


class CurrencyAndPeriodTests(YearCase):
    def uk_year(self):
        settings.put(self.conn, "household.country", "United Kingdom")
        gbp = self.account("UK account", currency="GBP", on="2027-01-01")
        self.spend(gbp, "45.00", day="2027-04-06", category="health_pharmacy")
        self.spend(gbp, "30.00", day="2028-04-05", category="transport_registration_tax")
        self.spend(gbp, "99.00", day="2027-04-05")  # the day before: outside
        self.spend(gbp, "88.00", day="2028-04-06")  # the day after: outside
        self.spend(self.everyday, "500.00", day="2027-05-01", category="health_pharmacy")  # AUD

    def test_own_dates_one_currency_never_mixed(self):  # acceptance 2, the plan's UK example
        self.uk_year()
        first, last = year.period("own", None, None, "06/04/2027", "05/04/2028", dates.DAY_FIRST, NOW)
        self.assertEqual((first, last), (date(2027, 4, 6), date(2028, 4, 5)))
        view = self.view(first, last, "GBP")
        self.assertEqual((view["out"]["total"], view["out"]["count"]), (7500, 2))
        self.assertIn("Vehicle tax", [c["name"] for g in view["out"]["groups"] for c in g["categories"]])
        self.assertEqual(self.view(first, last, "AUD")["out"]["total"], 50000)

    def test_a_year_from_a_chosen_month_includes_both_ends(self):
        first, last = year.period("from_month", 2027, 7, None, None, dates.DAY_FIRST, NOW)
        self.assertEqual((first, last), (date(2027, 7, 1), date(2028, 6, 30)))
        self.spend(self.everyday, "1.00", day="2027-06-30")
        self.spend(self.everyday, "2.00", day="2027-07-01")
        self.spend(self.everyday, "4.00", day="2028-06-30")
        self.spend(self.everyday, "8.00", day="2028-07-01")
        view = self.view(first, last)
        self.assertEqual(view["out"]["total"], 600)
        self.assertEqual([m["key"] for m in view["months"]][:2], ["2027-07", "2027-08"])
        self.assertEqual(len(view["months"]), 12)
        april = year.period("from_month", 2027, 4, None, None, dates.DAY_FIRST, NOW)
        self.assertEqual(april, (date(2027, 4, 1), date(2028, 3, 31)))
        self.assertEqual(year.period("from_month", 2028, 3, None, None, dates.DAY_FIRST, NOW)[1], date(2029, 2, 28))

    def test_calendar_year_and_unreadable_dates(self):
        self.assertEqual(year.period("calendar", "2027", "7", None, None, dates.DAY_FIRST, NOW), Y2027)
        with self.assertRaises(year.PeriodProblem):
            year.period("own", None, None, "31/02/2027", "01/03/2027", dates.DAY_FIRST, NOW)
        with self.assertRaises(year.PeriodProblem) as caught:
            year.period("own", None, None, "05/04/2028", "06/04/2027", dates.DAY_FIRST, NOW)
        self.assertIn("on or after the first day", str(caught.exception))

    def test_the_page_offers_each_currency_apart(self):
        self.uk_year()
        client = self.client()
        text = self.show(client, currency="GBP", period="own", first="06/04/2027",
                         last="05/04/2028").get_data(as_text=True)
        self.assertIn("6 April 2027 to 5 April 2028, in GBP", text)
        self.assertIn("75.00 GBP", text)
        self.assertNotIn("500.00 AUD", text)
        self.assertIn("never added together or converted", text)

    def test_the_page_reads_own_dates_and_says_a_problem(self):
        client = self.client()
        page = client.get("/ledger/money/year?period=own&first=05/04/2028&last=06/04/2027", base_url=BASE)
        self.assertIn("The last day must be on or after the first day.", page.get_data(as_text=True))
        page = client.get("/ledger/money/year?period=from_month&year=2027&starts=7", base_url=BASE)
        self.assertIn("1 July 2027 to 30 June 2028", page.get_data(as_text=True))


class MoneyBackAndMovesTests(YearCase):
    def test_linked_money_back_stays_money_in_and_never_nets(self):  # decision 0161
        self.worked_example()
        back = self.spend(self.everyday, "30.00", day="2027-06-12", direction="in", payee="Example Grocer")
        self.store.create(LINKS, {"money_in": back, "money_out": self.out_120})
        view = self.view()
        self.assertEqual((view["out"]["total"], view["in"]["total"]), (26000, 5000))
        text = self.show(self.client()).get_data(as_text=True)
        self.assertIn("Of Money in, 30.00 AUD is money back you linked to a purchase.", text)
        self.assertIn("Money out recorded: 260.00 AUD", text)

    def test_moves_are_counted_apart(self):  # acceptance 2
        self.worked_example()
        text = self.show(self.client()).get_data(as_text=True)
        self.assertIn("Moves between your accounts left out: 1", text)
        self.assertNotIn("100.00 AUD", text)


class PrivacyTests(YearCase):
    def test_before_show_only_a_count(self):  # acceptance 11
        self.worked_example()
        client = self.client()
        for path in ("/ledger/money/year?year=2027", "/ledger/money/year?year=2027&show=1"):
            page = client.get(path, base_url=BASE)
            text = page.get_data(as_text=True)
            self.assertEqual(page.status_code, 200)
            self.assertIn("5 entries recorded in this period.", text)
            self.assertIn("This uses the entries recorded in Money on this computer. Missing entries can make a "
                          "total look lower than it was.", text)
            for secret in ("260.00", "120.00", "Example Grocer", "Groceries", "Pharmacy", "Petrol", "move",
                           year.NEEDS_REVIEW, "Review chosen entries"):
                self.assertNotIn(secret, text, secret)

    def test_show_is_a_pressed_post_with_the_page_token(self):
        self.worked_example()
        client = self.client()
        refused = client.post("/ledger/money/year", base_url=BASE, data={"year": "2027", "currency": "AUD"})
        self.assertNotEqual(refused.status_code, 200)
        page = self.show(client)
        text = page.get_data(as_text=True)
        self.assertEqual(page.headers["Cache-Control"], "no-store")
        self.assertIn("Money out recorded: 260.00 AUD", text)
        self.assertIn("Money in recorded: 20.00 AUD", text)
        self.assertIn("Before an account&#39;s starting date: listed here, not counted in that balance. 1 entry, 10.00 AUD.", text)
        self.assertIn("Choose categories to look through for tax time", text)
        self.assertIn('name="pick" value="out:transport_fuel"', text)
        self.assertNotIn("checked", text.split("data-tax-time")[1].split("Review chosen entries")[0])

    def test_print_keeps_only_what_is_on_screen(self):  # acceptance 17: no controls on paper
        self.worked_example()
        text = self.show(self.client()).get_data(as_text=True)
        self.assertIn("@media print { header, .year-tools { display: none; }", text)
        self.assertIn('class="actions year-tools"', self.client().get("/ledger/money/year?year=2027",
                                                                       base_url=BASE).get_data(as_text=True))

    def test_the_period_not_over_is_said(self):  # acceptance 10 and 16: no claim the year is complete
        self.spend(self.everyday, "5.00", day="2028-02-01")
        text = self.show(self.client(), year="2028").get_data(as_text=True)
        self.assertIn("This period has not ended yet.", text)


class EmptyAndOffTests(YearCase):
    def test_an_empty_year_says_no_entries_not_no_spending(self):
        client = self.client()
        text = client.get("/ledger/money/year?year=2027", base_url=BASE).get_data(as_text=True)
        self.assertIn("Nothing in Transactions for this period yet.", text)
        self.assertNotIn("No spending", text)
        self.assertNotIn("data-show-amounts", text)
        view = self.view()
        self.assertEqual((view["count"], view["out"]["total"], view["moves"]), (0, 0, 0))

    def test_money_switched_off(self):
        self.worked_example()
        settings.set_module_enabled(self.conn, "money", False)
        client = self.client()
        self.assertEqual(client.get("/ledger/money/year", base_url=BASE).status_code, 404)
        self.assertEqual(self.show(client).status_code, 404)
        self.assertNotIn("A year in Money", client.get("/", base_url=BASE).get_data(as_text=True))

    def test_linked_from_home_and_the_month(self):
        self.worked_example()
        client = self.client()
        self.assertIn("/ledger/money/year", client.get("/", base_url=BASE).get_data(as_text=True))
        self.assertIn("A year in Money", client.get("/ledger/money", base_url=BASE).get_data(as_text=True))


class TaxTimeTests(YearCase):
    def review(self, client, picks, **more):
        return self.show(client, step="review", pick=picks, **more).get_data(as_text=True)

    def test_chosen_categories_and_removing_one_entry(self):  # acceptance 8 and 9
        self.worked_example()
        client = self.client()
        text = self.review(client, ["out:transport_fuel", "out:health_pharmacy"])
        self.assertIn("60.00 AUD of entries chosen to review", text)
        self.assertIn("Entries outside these choices are not in this list.", text)
        self.assertIn("Group and category subtotals are review aids, not tax figures.", text)
        self.assertIn("Choose the categories you want to review. This does not decide what you can claim or "
                      "report. Check each entry and ask your accountant if you need advice.", text)
        mark = year.fingerprint(self.conn, self.led, *Y2027, "AUD")
        text = self.show(client, step="remove", pick=["out:transport_fuel", "out:health_pharmacy"],
                         remove=str(self.pharmacy), seen=mark).get_data(as_text=True)
        self.assertIn("50.00 AUD of entries chosen to review", text)
        self.assertIn("1 entry removed from this list. The Money entries themselves are unchanged.", text)
        self.assertIn("Money out recorded: 260.00 AUD", text)  # the year is unchanged
        self.assertEqual(self.conn.execute(f"SELECT amount, deleted_at FROM {MONEY} WHERE id = ?",
                                           (self.pharmacy,)).fetchone()[:], (1000, None))
        for word in ("Deductible", "deductible", "Tax owed", "Refund expected", "Claim total"):
            self.assertNotIn(word, text)

    def test_each_entry_once_and_money_in_needs_its_own_tick(self):  # acceptance 9
        self.worked_example()
        found = year.chosen_entries(self.conn, self.led, *Y2027, "AUD",
                                    {"out:groceries_produce", "out:groceries_other_grocery"}, set())
        self.assertEqual([r["id"] for r in found["entries"]], [self.out_120, self.out_80])
        self.assertEqual(found["totals"], {"out": 20000, "in": 0})
        both = year.chosen_entries(self.conn, self.led, *Y2027, "AUD",
                                   {"out:groceries_produce", "in:income_gifts_received"}, set())
        self.assertEqual(both["totals"], {"out": 12000, "in": 2000})

    def test_a_change_after_the_list_was_made_is_said(self):  # acceptance 10 and 18
        self.worked_example()
        client = self.client()
        mark = year.fingerprint(self.conn, self.led, *Y2027, "AUD")
        self.spend(self.everyday, "9.00", day="2027-06-03", category="transport_fuel")  # a backdated entry
        self.assertNotEqual(year.fingerprint(self.conn, self.led, *Y2027, "AUD"), mark)
        text = self.show(client, step="remove", pick=["out:transport_fuel"], seen=mark).get_data(as_text=True)
        self.assertIn("These Money entries changed since you made this list. Check it again.", text)
        self.assertIn("59.00 AUD of entries chosen to review", text)  # always from live records

    def test_a_typed_choice_outside_the_offer_is_ignored(self):  # acceptance 18
        self.worked_example()
        text = self.review(self.client(), ["out:<script>", "out:retired_old_key", "out:transport_fuel"])
        self.assertIn("50.00 AUD of entries chosen to review", text)
        self.assertNotIn("<script>", text)

    def test_clear_empties_the_list_and_nothing_is_saved(self):
        self.worked_example()
        before = self.conn.total_changes
        text = self.show(self.client(), step="clear", pick=["out:transport_fuel"]).get_data(as_text=True)
        self.assertNotIn("entries chosen to review", text)
        self.assertNotIn('value="out:transport_fuel" checked', text)
        self.assertEqual(self.conn.total_changes, before)


class BrowserCheckTests(YearCase):
    def test_the_browser_check_opens_the_year_at_320px(self):
        script = (ROOT / "tools" / "browser_check.js").read_text(encoding="utf-8")
        self.assertIn("async function checkMoneyYear()", script)
        self.assertIn("'/ledger/money/year'", script)
        body = script.split("async function checkMoneyYear()")[1].split("async function ")[0]
        self.assertIn("width: 320", body)
        self.assertIn("data-show-amounts", body)
        self.assertIn("Review chosen entries", (ROOT / "src" / "dashboard" / "web" / "templates" /
                                                "ledger_year.html").read_text(encoding="utf-8"))
