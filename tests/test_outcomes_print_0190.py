"""Tests for the printable Month by month (decision 0190): the six months shown with what the household said and the notes beside each month, no forms or buttons that would print, page rules for A4 and Letter, and the link from the page."""
import re

from test_outcomes_how_worked_out_0190 import said_earlier
from test_outcomes_month_by_month_0185 import BASE, MOVES, NOT_COUNTED, STOCK, TODAY, OutcomesTestCase
from dashboard.core import outcomes


class PrintTests(OutcomesTestCase):
    def page(self, path="/outcomes/print"):
        response = self.client().get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_it_shows_the_six_months_and_what_was_said(self):
        self.move("2026-10-03")
        outcomes.say(self.conn, STOCK, "2026-09-01", "2026-11-30", TODAY)
        text = self.text(path="/outcomes/print")
        self.assertIn("Month by month: July 2026 to December 2026", text)
        self.assertIn("You said everything thrown away or expired is in from 1 September 2026 through 30 November 2026",
                      text)
        self.assertIn("October 2026 1 entry", text)
        self.assertIn(f"August 2026 {NOT_COUNTED}", text)
        self.assertIn("You haven't said every garden job done is in for any dates yet.", text)

    def test_earlier_months_print_too(self):
        text = self.text(path="/outcomes/print?to=2026-03")
        self.assertIn("Month by month: October 2025 to March 2026", text)

    def test_nothing_on_it_is_a_form_and_its_one_button_is_not_printed(self):
        page = self.page()
        self.assertNotIn("<form", page[page.index("<main"):page.index("</main>")])
        sheet = page[page.index("data-outcome-sheet"):]
        self.assertNotIn("<button", sheet)
        self.assertNotIn("<a ", sheet)
        print_rules = re.search(r"@media print \{(.*?)\n  \}", page, re.S).group(1)
        self.assertIn(".no-print { display: none !important; }", print_rules)
        self.assertRegex(page, r'<div class="actions no-print">\s*<button type="button" data-print class="needs-script">Print</button>')

    def test_page_rules_suit_a4_and_letter(self):
        page = self.page()
        self.assertIn("@page { margin: 12mm; }", page)
        self.assertNotRegex(page, r"@page[^}]*size")  # the printer's own paper, A4 or Letter, is used
        self.assertIn("break-inside: avoid", page)

    def test_notes_beside_a_month_print_too(self):
        entry = self.move("2026-10-03")
        said_earlier(self, "2026-09-01", "2026-11-30")
        self.store.update(MOVES, entry, {"happened_on": "2026-11-05"})
        text = self.text(path="/outcomes/print")
        self.assertIn("October 2026 0 entries · 1 entry moved to another month after you said this", text)

    def test_the_month_by_month_page_links_to_it_and_hides_its_forms_in_print(self):
        page = self.page("/outcomes?to=2026-09")
        self.assertIn('href="/outcomes/print?to=2026-09"', page)
        self.assertIn(".outcome form, .outcome-say", page)
