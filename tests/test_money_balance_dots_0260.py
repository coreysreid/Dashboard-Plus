"""Tests for an account's balance by day as dots (decision 0260): only after a pressed Show, one dot a day at that day's last balance linked to its row, a card or loan drawn as what is owed, a fitted scale when a dot is below zero, nothing for fewer than two days, and only the year up to the newest entry."""
import re

from test_module_money import BASE, MoneyCase


class BalanceDotsTests(MoneyCase):
    def page(self, account, show=True):
        client = self.client()
        if show:
            return client.post(f"/ledger/money/account/{account}", base_url=BASE,
                               data={"_csrf": client.csrf}).get_data(as_text=True)
        return client.get(f"/ledger/money/account/{account}", base_url=BASE).get_data(as_text=True)

    def test_one_dot_a_day_at_its_last_balance_only_after_show(self):
        everyday = self.account(start="1000.00")
        self.spend(everyday, "24.50", day="2026-11-05")
        last = self.spend(everyday, "75.50", day="2026-11-05")
        self.spend(everyday, "200.00", day="2026-11-09", direction="in", category="income_wages")
        self.assertNotIn("data-balance-dots", self.page(everyday, show=False))
        text = self.page(everyday)
        self.assertIn("data-balance-dots", text)
        self.assertEqual(text.count('class="chart-mark"'), 2)
        self.assertIn(f'href="#entry-transaction-{last}" class="chart-mark"', text)
        self.assertIn(f'<tr id="entry-transaction-{last}">', text)
        self.assertRegex(text, r'aria-label="[^"]*: 900.00 AUD"')
        self.assertRegex(text, r'aria-label="[^"]*: 1,100.00 AUD"')
        self.assertIn("Days without a dot had no entry, so the balance stayed as the dot before.", text)
        self.assertNotIn("Scale starts at", text)

    def test_a_card_is_drawn_as_owed_and_a_credit_on_a_fitted_scale(self):
        card = self.account("Credit card", "credit_card", start="-100.00")
        self.spend(card, "50.00", day="2026-11-03")
        self.spend(card, "300.00", day="2026-11-10", direction="in")
        text = self.page(card)
        self.assertIn("Owed after each day, Credit card", text)
        self.assertRegex(text, r'aria-label="[^"]*: 150.00 AUD owed"')
        self.assertRegex(text, r'aria-label="[^"]*: 150.00 AUD in credit"')
        self.assertIn("A dot below 0 is money in credit.", text)
        self.assertIn("Scale starts at -", text)

    def test_fewer_than_two_days_and_older_than_a_year_draw_nothing(self):
        everyday = self.account(start="1000.00", on="2025-01-01")
        self.spend(everyday, "10.00", day="2025-01-02")
        self.spend(everyday, "10.00", day="2026-11-05")
        self.assertNotIn("data-balance-dots", self.page(everyday))  # the 2025 day is more than a year before
        self.spend(everyday, "10.00", day="2026-11-06")
        text = self.page(everyday)
        self.assertEqual(len(re.findall('class="chart-mark"', text)), 2)
