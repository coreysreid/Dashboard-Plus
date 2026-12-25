"""Tests for the Help index under five headings and Grab list links (decision 0328): every Help page in exactly one group, the headings in order, links that open, and a carrier or paper that opens its page on screen while the printed sheet stays as it was."""
import re
import unittest

from support import ROOT, TempDirTestCase, main_part
from test_module_grab_list import BASE, TABLE, GrabListCase
from dashboard.web.help_page import BY_SLUG, GROUPS, TOPICS

HEADINGS = ("First steps", "Every day", "People, pets and vehicles", "Money and looking back", "Being ready",
            "Connections and other computers")
HELP_DIR = ROOT / "src" / "dashboard" / "web" / "templates" / "help"


class HelpIndexGroupTests(unittest.TestCase):
    def test_five_plain_headings_in_a_households_order(self):
        self.assertEqual(tuple(heading for heading, _ in GROUPS), HEADINGS)

    def test_every_help_page_is_in_exactly_one_group_and_a_new_page_with_no_group_fails(self):
        grouped = [slug for _heading, slugs in GROUPS for slug in slugs]
        self.assertEqual(len(grouped), len(set(grouped)), "a page is in two groups")
        files = {p.stem for p in HELP_DIR.glob("*.html") if not p.name.startswith("_") and p.stem != "index"}
        self.assertEqual(files, set(BY_SLUG), "a Help page file and its topic must go together")
        self.assertEqual(set(grouped), files, "a Help page has no group, or a group names a page that is not there")
        self.assertEqual(set(grouped), {t.slug for t in TOPICS})

    def test_each_group_is_a_short_list(self):
        for heading, slugs in GROUPS:
            self.assertTrue(1 <= len(slugs) <= 8, heading)


class HelpIndexPageTests(GrabListCase):
    def test_the_index_shows_the_headings_in_order_and_every_link_opens(self):
        index = self.page("/help")
        at = -1
        for heading in HEADINGS:
            found = index.index(f"<h2>{heading}</h2>")
            self.assertGreater(found, at, heading)
            at = found
        for _heading, slugs in GROUPS:
            for slug in slugs:
                self.assertEqual(index.count(f'href="/help/{slug}"'), 1, slug)
                self.page(f"/help/{slug}")

    def test_the_index_is_laid_out_for_a_narrow_phone_and_holds_no_private_detail(self):
        index = self.page("/help")
        self.assertIn('name="viewport"', index)
        self.assertNotRegex(index, r"[\w.]+@[\w.]+\.\w+")
        self.assertNotRegex(index, r"\b\d{9,}\b")


class GrabListLinkTests(GrabListCase):
    def setUp(self):
        super().setUp()
        self.hall = self.place("Hall closet")
        self.paper_id = self.paper("Family papers", self.hall)
        self.carer = self.person("Maria Garcia")
        self.row_id = self.row("Family papers", priority="first", place=self.hall, document=self.paper_id,
                               carrier=self.carer)

    def test_the_list_links_a_carrier_to_their_page_and_the_target_pages_open(self):
        listing = self.page(f"/t/{TABLE}")
        self.assertIn(f'<a href="/t/people__people/{self.carer}">Maria Garcia</a>', listing)
        self.page(f"/t/people__people/{self.carer}")
        self.page(f"/t/documents__documents/{self.paper_id}")

    def test_a_row_page_links_them_too_and_leaves_the_place_as_words(self):
        page = self.page(f"/t/{TABLE}/{self.row_id}")
        self.assertIn(f'<a href="/t/people__people/{self.carer}">Maria Garcia</a>', page)
        self.assertIn(f'<a href="/t/documents__documents/{self.paper_id}">Family papers</a>', page)
        self.assertNotIn("/t/stock__places/", page.split("<h1")[-1].split("Edit")[0])

    def test_no_link_where_the_page_does_not_exist(self):
        self.store().delete("people__people", self.carer)
        self.switch(documents=False)
        page = self.page(f"/t/{TABLE}/{self.row_id}")
        self.assertNotIn(f"/t/people__people/{self.carer}", page)
        self.assertNotIn("/t/documents__documents/", page)
        self.assertNotIn("/t/documents__documents/", self.page(f"/t/{TABLE}"))

    def test_the_printed_sheet_has_no_links_and_the_same_words(self):
        client = self.client()
        sheet = client.post("/sheet/grab_list/grab_list", base_url=BASE,
                            data={"_csrf": client.csrf, "version": "redacted"}).get_data(as_text=True)
        self.assertNotIn("/t/people__people", main_part(sheet))
        self.assertNotIn("/t/documents__documents", main_part(sheet))
        self.assertIn('<td data-label="Who would carry it">Maria Garcia</td>', sheet)
        self.assertIn('<td data-label="What to take">Family papers</td>', sheet)
        self.assertEqual(re.findall(r"<a [^>]*>", main_part(sheet).split('<div class="sheet">')[-1]), [])

    def test_other_lists_are_not_changed(self):
        self.assertNotIn("/t/stock__places/", self.page(f"/t/{TABLE}"))
        self.assertNotIn("<a href=\"/t/people__people", main_part(self.page("/t/stock__places")))


if __name__ == "__main__":
    unittest.main()
