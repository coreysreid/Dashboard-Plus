"""Tests for record pages that read first on a wide grid: summary, latest measure, coming up, Edit and quick add (decision 0148)."""
import re

from support import ROOT
from test_bar_charts import BASE, TODAY, BarsTestCase
from dashboard.core import watch
from dashboard.web import record_page

TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"


def plain(page: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", page).split())


def section(page: str, ident: str) -> str:
    """One card of the record's grid, up to the next card (a chart card holds a section of its own)."""
    start = page.index(f'id="{ident}"')
    end = page.find('<section class="card', start)
    return page[start:end if end > 0 else page.index('<script src="/static/form-helpers.js"', start)]


class ReadFirstTests(BarsTestCase):
    MODULES = ("people", "stock", "pets", "pet_feeding", "routines", "medicine_doses")

    def setUp(self):
        super().setUp()
        self.store.update("pets__pets", self.rex, {"breed": "Kelpie", "microchip": "900000000000123",
                                                   "vaccinations_due": "2026-12-10", "notes": "Sleeps in the laundry."})
        self.store.create("pets__weigh_ins", {"pet": self.rex, "day": "2026-10-01", "weight": "31.6"})
        self.store.create("pets__weigh_ins", {"pet": self.rex, "day": "2026-11-12", "weight": "31.2"})
        self.flea = self.store.create("pets__treatments", {"pet": self.rex, "name": "Flea chew", "kind": "flea",
                                                           "next_due": "2026-11-25"})

    def test_a_record_opens_on_its_summary_without_the_form_and_with_edit(self):
        page = self.page(f"/t/pets__pets/{self.rex}")
        self.assertNotIn('id="record-form"', page)
        self.assertNotIn('name="microchip"', page)
        self.assertIn(f'href="/t/pets__pets/{self.rex}?mode=edit" id="edit-record" aria-label="Edit Rex">Edit</a>', page)
        self.assertIn('<body class="wide">', page)
        self.assertIn('<div class="cards fitted" id="record-cards">', page)

    def test_edit_mode_shows_the_form_and_cancel_goes_back_to_the_summary(self):
        page = self.page(f"/t/pets__pets/{self.rex}?mode=edit")
        self.assertIn('id="record-form"', page)
        self.assertIn('name="microchip"', page)
        self.assertNotIn('id="record-cards"', page)
        self.assertIn(f'<a href="/t/pets__pets/{self.rex}">Cancel</a>', page)
        self.assertIn('data-confirm="Delete this record?', page)  # Delete lives with editing now

    def test_the_summary_has_the_key_facts_the_latest_weight_with_its_change_and_what_is_coming_up(self):
        summary = plain(section(self.page(f"/t/pets__pets/{self.rex}"), "sec-summary"))
        for words in ("Kind of animal Dog", "Breed Kelpie", "Weight 31.2 kg on 12/11/26 (down 0.4 kg)",
                      "Vaccinations due by Due 10/12/26 (in 20 days)", "Coming up Flea chew : due 25/11/26 (in 5 days)"):
            self.assertIn(words, summary)
        self.assertNotIn("Microchip", summary)  # rarely changed details go last, under Details

    def test_the_summary_puts_the_latest_weight_then_what_is_due_then_the_lists_own_facts(self):
        """What a household checks most comes first, from declarations only (decision 0157)."""
        summary = plain(section(self.page(f"/t/pets__pets/{self.rex}"), "sec-summary"))
        order = [summary.index(words) for words in (
            "Weight 31.2 kg", "Vaccinations due by Due 10/12/26", "Coming up Flea chew", "About Rex",
            "Kind of animal Dog", "Breed Kelpie")]
        self.assertEqual(order, sorted(order), summary)
        parts = record_page.summary(self.store, self.registry["pets__pets"], self.store.get("pets__pets", self.rex),
                                    TODAY, [])
        self.assertEqual([c["column"] for c in parts["watched"]], ["vaccinations_due"])
        self.assertNotIn("vaccinations_due", [c["column"] for c in parts["facts"]])

    def test_a_person_page_puts_what_is_coming_up_before_their_details(self):
        person = self.store.create("people__people", {"name": "Example Person", "lives_here": 1})
        self.store.update("pets__pets", self.rex, {"owner": person})
        summary = plain(section(self.page(f"/t/people__people/{person}"), "sec-summary"))
        self.assertLess(summary.index("Coming up"), summary.index("About Example Person"), summary)
        self.assertLess(summary.index("About Example Person"), summary.index("Lives here"), summary)

    def test_with_nothing_due_or_measured_the_facts_need_no_heading_of_their_own(self):
        cat = self.store.create("pets__pets", {"name": "Mittens", "species": "cat"})
        summary = plain(section(self.page(f"/t/pets__pets/{cat}"), "sec-summary"))
        self.assertIn("Summary Kind of animal Cat", summary)
        self.assertNotIn("About Mittens", summary)

    def test_details_come_last_with_notes_at_the_end_and_say_what_is_not_filled_in(self):
        page = self.page(f"/t/pets__pets/{self.rex}")
        cards = re.findall(r'data-card="(\w+)[^"]*"', page)  # the kind; the key adds its list (decision 0149)
        self.assertEqual(cards[0], "summary")
        self.assertLess(cards.index("chart"), cards.index("timeline"))
        self.assertEqual(cards[-2:], ["details", "history"])
        details = plain(section(page, "sec-details"))
        self.assertLess(details.index("Microchip number"), details.index("Notes Sleeps in the laundry."))
        self.assertIn("Not filled in yet: Vet, Birthday, Looked after by.", details)

    def test_the_weigh_in_card_keeps_its_own_quick_add_and_the_other_adds_sit_beside_edit(self):
        page = self.page(f"/t/pets__pets/{self.rex}")
        chart = section(page, "sec-chart-1")
        self.assertIn(f'href="/t/pets__weigh_ins/new?pet={self.rex}"', chart)
        tools = page[page.index('class="actions record-tools"'):page.index('id="record-cards"')]
        self.assertIn(f'href="/t/pets__treatments/new?pet={self.rex}"', tools)
        self.assertNotIn("weigh_ins/new", tools)
        self.assertEqual(page.count(f'href="/t/pets__weigh_ins/new?pet={self.rex}"'), 1)

    def test_saving_returns_to_the_summary_with_saved(self):
        client = self.client()
        reply = client.post(f"/t/pets__pets/{self.rex}", base_url=BASE, data={
            "_csrf": client.csrf, "name": "Rex", "species": "dog", "breed": "Kelpie cross"})
        self.assertEqual(reply.status_code, 302)
        self.assertTrue(reply.headers["Location"].endswith(f"/t/pets__pets/{self.rex}?saved=1"))
        page = self.page(f"/t/pets__pets/{self.rex}?saved=1", client)
        self.assertIn('<p class="notice" role="status">Saved.</p>', page)
        self.assertIn("Kelpie cross", section(page, "sec-summary"))
        refused = client.post(f"/t/pets__pets/{self.rex}", base_url=BASE, data={"_csrf": client.csrf, "name": ""})
        self.assertEqual(refused.status_code, 422)
        self.assertIn('id="record-form"', refused.get_data(as_text=True))  # a refused save stays on the form

    def test_quick_add_saves_and_the_summary_shows_the_new_weight(self):
        client = self.client()
        back = f"/t/pets__pets/{self.rex}"
        reply = client.post("/t/pets__weigh_ins/new", base_url=BASE, data={
            "_csrf": client.csrf, "pet": str(self.rex), "day": "19/11/26", "weight": "31.9", "back": back,
            "then": "back"})
        self.assertEqual(reply.status_code, 302)
        self.assertTrue(reply.headers["Location"].partition("?added=")[0].endswith(back))
        self.assertIn("31.9 kg on 19/11/26 (up 0.7 kg)", plain(section(self.page(back, client), "sec-summary")))

    def test_needs_attention_fill_this_in_opens_the_form_at_the_field(self):
        gaps = watch.gaps(self.conn, self.registry)
        fixes = [g.fix for g in gaps if g.table == "pets__pets"]
        self.assertIn(f"/t/pets__pets/{self.rex}?mode=edit#f-vet", fixes)

    def test_the_grid_fills_the_width_and_is_one_column_on_a_phone(self):
        base = (TEMPLATES / "_style.css").read_text(encoding="utf-8")
        self.assertIn("grid-template-columns: repeat(auto-fill, minmax(min(100%, 22rem), 1fr))", base)
        self.assertIn("body.wide { --wide: 160rem; }", base)
        self.assertNotIn("dense", base)  # reading order stays the page order (decision 0135)
        self.assertIn('{% block body_class %} class="wide"{% endblock %}', (TEMPLATES / "home.html").read_text(
            encoding="utf-8"))
        self.assertNotIn(' style="', (TEMPLATES / "form.html").read_text(encoding="utf-8").split("{% elif reading %}")[1]
                         .split("{% else %}\n{% if record %}<p class=\"lead\">")[0])  # no new inline styles


class PrivateStaysBehindShowTests(BarsTestCase):
    MODULES = ("people", "stock", "pets", "pet_feeding", "routines", "medicine_doses")

    def test_a_private_fact_is_only_a_show_button_in_the_summary(self):
        person = self.store.create("people__people", {"name": "Example Person"})
        info = self.store.create("people__important_info", {"person": person, "kind": "allergy",
                                                             "detail": "Example allergy words"})
        page = self.page(f"/t/people__important_info/{info}")
        self.assertNotIn("Example allergy words", page)
        self.assertIn(f'formaction="/t/people__important_info/{info}/reveal" name="column" value="detail"', page)
        self.assertNotIn("Example allergy words", self.page(f"/t/people__important_info/{info}?mode=edit"))

    def test_a_private_list_is_never_read_for_coming_up(self):
        for info in self.registry.values():
            rule = info.table.watch.get("expiring")
            if info.table.private and rule:
                self.fail(f"{info.name} is private and watched; check coming_up leaves it out")
        self.assertEqual(record_page.EDIT, "edit")


if __name__ == "__main__":
    import unittest
    unittest.main()
