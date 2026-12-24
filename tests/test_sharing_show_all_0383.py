"""Tests for Show all on Settings, What your other computers get (decision 0383): each part starts closed with a line of what is in it, and one link opens every part and every list's details."""
import re

from test_owners_groups_0375 import OwnersTestCase


class ShowAllTests(OwnersTestCase):
    HREF = "/settings/sharing"

    def test_parts_start_closed_and_show_all_opens_everything(self):
        short = self.see(self.rosa, self.HREF)
        parts = short.count('<details class="sharing-part"')
        self.assertGreater(parts, 3)
        self.assertNotRegex(short, r"<details[^>]* open")
        self.assertIn(f'href="{self.HREF}?all=1#sharing-1" data-show-all>Show all</a>', short)
        full = self.see(self.rosa, self.HREF + "?all=1")
        main = full[full.index("data-sharing-jump"):full.index("Earlier sharing choices")]
        self.assertEqual(main.count("<details"), len(re.findall(r"<details[^>]* open", main)))
        self.assertIn(f'href="{self.HREF}" data-show-less>Show less</a>', full)

    def test_a_closed_part_says_what_is_in_it(self):
        self.press(self.rosa, self.HREF + "/answer", answer="stock__items:shared")
        page = self.see(self.rosa, self.HREF)
        summary = next(s for s in re.findall(r"<summary><h2.*?</summary>", page, re.S) if ", 1 shared" in s)
        self.assertRegex(summary, r"\d+ lists: \d+ not answered yet, 1 shared")

    def test_nothing_of_a_list_hidden_from_this_person_is_opened(self):
        self.only_rosa()
        self.assertIn("list-documents__documents", self.see(self.rosa, self.HREF + "?all=1"))
        self.assertNotIn("list-documents__documents", self.see(self.leo, self.HREF + "?all=1"))
