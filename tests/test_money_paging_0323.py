"""Tests for an account's entries in pages (decision 0323): newest 100 by default, page and per in the address on a GET and a pressed Show, bad sizes falling back to 100 with a note, the last page for one past the end, the same balance after on every page, nothing private before Show, and the balance picture linking to the page a dot's row is on."""
import re

from test_module_money import BASE, MoneyCase

URL = "/ledger/money/account/{}"


class PagingCase(MoneyCase):
    def setUp(self):
        super().setUp()
        self.acct = self.account(start="0.00", on="2026-01-01")
        self.ids = []
        for n in range(250):  # entry n is dated one day after entry n-1, so ids run oldest to newest
            day = f"2026-{1 + n // 28:02d}-{1 + n % 28:02d}"
            self.ids.append(self.spend(self.acct, f"{n + 1}.00", day=day, direction="in", category="income_wages",
                                       payee=f"Payee {n + 1}"))

    def get(self, query=""):
        return self.client().get(URL.format(self.acct) + query, base_url=BASE).get_data(as_text=True)

    def post(self, query="", client=None, csrf=True):
        client = client or self.client()
        return client.post(URL.format(self.acct) + query, base_url=BASE, data={"_csrf": client.csrf} if csrf else {})

    def shown(self, text):
        return len(re.findall(r'<tr id="entry-transaction-', text))


class PagesTests(PagingCase):
    def test_newest_hundred_by_default_and_the_last_page_holds_the_rest(self):
        text = self.get()
        self.assertEqual(self.shown(text), 100)
        self.assertIn("Entries 1 to 100 of 250", text)
        self.assertIn("Older", text)
        self.assertNotIn("Newer", text)
        self.assertIn(f'id="entry-transaction-{self.ids[-1]}"', text)
        self.assertNotIn(f'id="entry-transaction-{self.ids[149]}"', text)
        last = self.get("?page=3")
        self.assertEqual(self.shown(last), 50)
        self.assertIn("Entries 201 to 250 of 250", last)
        self.assertNotIn("Older", last)
        self.assertIn("Newer", last)
        self.assertIn("Entries per page:", text)
        self.assertIn("Another number", text)

    def test_page_sizes(self):
        self.assertEqual(self.shown(self.get("?per=50")), 50)
        self.assertEqual(self.shown(self.get("?per=2000")), 250)
        self.assertIn("Entries 1 to 250 of 250", self.get("?per=2000"))
        text = self.get("?per=37&page=7")
        self.assertEqual(self.shown(text), 250 - 6 * 37)
        self.assertIn("Entries 223 to 250 of 250", text)
        self.assertNotIn("data-per-note", text)

    def test_a_bad_size_is_100_with_a_note_and_never_an_error(self):
        for bad in ("0", "abc", "999999", "9", "-5", "12.5", "%E0%A5%A9"):
            response = self.client().get(URL.format(self.acct) + f"?per={bad}", base_url=BASE)
            self.assertEqual(response.status_code, 200, bad)
            text = response.get_data(as_text=True)
            self.assertEqual(self.shown(text), 100, bad)
            self.assertIn("data-per-note", text, bad)
            self.assertIn("so 100 are shown", text, bad)
        self.assertEqual(self.post("?per=abc").status_code, 200)

    def test_a_bad_page_is_the_first_and_one_past_the_end_is_the_last(self):
        self.assertIn("Entries 201 to 250 of 250", self.get("?page=99"))
        self.assertIn("Entries 1 to 100 of 250", self.get("?page=abc"))
        self.assertIn("Entries 1 to 100 of 250", self.get("?page=0"))
        self.assertIn("Entries 1 to 100 of 250", self.get("?page=-3"))

    def test_balance_after_on_page_two_is_what_one_page_shows(self):
        whole = self.get("?per=2000")
        second = self.client()
        text = self.post("?page=2", second).get_data(as_text=True)
        for position in (100, 150, 199):  # newest-first positions 100, 150 and 199 are on page 2
            entry = self.ids[249 - position]
            row = lambda t: re.search(rf'<tr id="entry-transaction-{entry}">.*?</tr>', t, re.S).group(0)
            whole_row = row(self.post("?per=2000", self.client()).get_data(as_text=True))
            self.assertEqual(row(text), whole_row)
            total = sum(range(1, 250 - position + 1))  # entry n adds n dollars
            self.assertIn(f"{total:,}.00 AUD", row(text))


class PrivacyTests(PagingCase):
    def test_nothing_private_before_show_on_any_page_and_after_show_it_stays_while_moving(self):
        for query in ("", "?page=2", "?page=3&per=50", "?per=2000"):
            text = self.get(query)
            self.assertNotIn("Payee ", text, query)
            self.assertNotRegex(text, r"\d\.\d\d AUD", query)
            self.assertNotIn("data-balance-dots", text, query)
        client = self.client()
        text = self.post("", client).get_data(as_text=True)
        self.assertIn("Payee 250", text)
        self.assertIn('method="post" action="/ledger/money/account/%d?page=2"' % self.acct, text)
        self.assertIn("_csrf", text)
        moved = self.post("?page=2", client).get_data(as_text=True)
        self.assertIn("Payee 150", moved)
        self.assertIn("Entries 101 to 200 of 250", moved)
        self.assertIn(f'action="/ledger/money/account/{self.acct}?page=3"', moved)
        self.assertIn(f'action="/ledger/money/account/{self.acct}"', moved)  # Newer to page 1 has no page in it

    def test_before_show_the_controls_are_plain_links_carrying_page_and_per(self):
        text = self.get("?page=2&per=50")
        self.assertIn(f'href="/ledger/money/account/{self.acct}?page=3&amp;per=50"', text)
        self.assertIn(f'href="/ledger/money/account/{self.acct}?per=50"', text)
        self.assertIn(f'<form method="post" action="/ledger/money/account/{self.acct}?page=2&amp;per=50"', text)  # Show

    def test_a_post_without_csrf_is_refused(self):
        self.assertIn(self.post("?page=2", csrf=False).status_code, (400, 403))


class PictureTests(PagingCase):
    def test_the_picture_is_the_same_on_every_page_and_an_off_page_dot_links_to_its_page(self):
        pictures, links = [], []
        for query in ("", "?page=2", "?page=3"):
            client = self.client()
            text = self.post(query, client).get_data(as_text=True)
            figure = re.search(r'<figure class="chart" data-balance-dots>.*?</figure>', text, re.S).group(0)
            pictures.append(len(re.findall('class="chart-mark"', figure)))
            links.append(figure)
        self.assertEqual(len(set(pictures)), 1)
        self.assertGreater(pictures[0], 2)
        oldest, newest = self.ids[0], self.ids[-1]
        self.assertIn(f'href="#entry-transaction-{newest}"', links[0])  # on this page
        self.assertIn(f'href="/ledger/money/account/{self.acct}?page=3#entry-transaction-{oldest}"', links[0])
        self.assertIn(f'href="/ledger/money/account/{self.acct}#entry-transaction-{newest}"', links[2])
        self.assertIn(f'href="#entry-transaction-{oldest}"', links[2])
