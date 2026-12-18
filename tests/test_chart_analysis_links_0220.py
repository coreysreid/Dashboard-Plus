"""Tests for links from a chart to Analysis and a note about a shift (decision 0220): which charts link, where the links go, the question after a clear shift with no note near it, and the note form it opens."""
import html
import re
import unittest
from datetime import date, timedelta

from test_chart_analysis_0215 import BASE, FOOD, WEIGHT, _Household  # first: it sets up the path
from dashboard.core import analysis, records
from dashboard.web.chart_analysis import look_links


class LinkTests(_Household):
    def get(self, address: str) -> str:
        response = self.client.get(address, base_url=BASE)
        self.assertEqual(response.status_code, 200, address)
        return response.get_data(as_text=True)

    def test_a_pets_charts_link_to_analysis_about_their_own_measure_when_they_show_something(self):
        page = self.get(f"/t/pets__pets/{self.pet}")  # the weights chart is on the pet's own page
        food = self.get(f"/bars/pet_feeding__servings/food?subject={self.pet}&by=month")  # months with food
        lines = [line for shown in (page, food)
                 for line in re.findall(r'<p class="muted chart-analysis-links">(.*?)</p>', shown)]
        self.assertEqual(len(lines), 2)
        hrefs = [html.unescape(h) for line in lines for h in re.findall(r'href="([^"]+)"', line)]
        for key in (WEIGHT, FOOD):
            value = f"{key}:{self.pet}".replace(":", "%3A")
            for page_address in ("/analysis/days-of-the-week?", "/analysis/when-it-changed?", "/analysis?"):
                self.assertIn(f"{page_address}first={value}", hrefs)
        for href in hrefs:
            shown = self.get(href)
            if href.startswith("/analysis?"):  # Compare two measures: the chart's measure chosen, the other theirs
                value = href.split("first=")[1].replace("%3A", ":")
                self.assertRegex(shown, rf'<option value="{re.escape(value)}"[^>]*selected')
                self.assertNotIn("analysis-headline", shown)
                self.assertNotIn("Choose two things", shown)
            else:
                self.assertIn('class="chart-headline" id="analysis-headline"', shown)
        self.assertIn("Look closer in Analysis: ", self.text(page))
        empty = self.get(f"/bars/pet_feeding__servings/food?subject={self.pet}&by=day")  # nothing in these 14 days
        self.assertIn('class="chart-empty"', empty)
        self.assertNotIn("chart-analysis-links", empty)

    def test_a_measure_analysis_does_not_offer_gets_no_links(self):
        offered = {m.key for m in analysis.measures(self.registry)}
        hidden = [f"bars.{info.name}.{rule['key']}" for info in self.registry.values() for rule in info.table.bars
                  if info.table.health or info.table.private or rule.get("money")]
        self.assertTrue(hidden)
        for key in hidden:
            self.assertNotIn(key, offered)
            self.assertEqual(look_links(self.registry, key, 1), [])
        self.assertEqual(len(look_links(self.registry, FOOD, self.pet)), 4)

    def _shift(self) -> analysis.Change:
        food = analysis.find(self.registry, FOOD)
        return analysis.change_point(analysis.series(self.conn, food, self.pet, date(1900, 1, 1),
                                                     date(2026, 11, 21)))

    def test_a_clear_shift_with_no_note_near_asks_and_offers_a_note_on_that_day(self):
        found = self._shift()
        self.assertTrue(found.clear)
        page = self.get(f"/analysis/when-it-changed?first={FOOD}:{self.pet}&range=all")
        words = self.text(page)
        self.assertRegex(words, r"Do you know what happened around \d\d/\d\d/\d\d\?")
        self.assertIn("Nothing is saved unless you write a note. It's fine not to know.", words)
        for word in ("because", "caused", "due to"):
            self.assertNotIn(word, words.split("Do you know what happened")[1].split("It can't say why")[0])
        href = html.unescape(re.search(r'<a href="([^"]+)">Add a note about', page).group(1))
        self.assertEqual(href, f"/t/pets__chart_notes/new?pet={self.pet}&from_day={found.day.isoformat()}")
        form = self.get(href)
        self.assertRegex(form, r'name="from_day"[^>]*value="[^"]+"')

    def test_no_question_when_a_note_is_near_or_nothing_shifted(self):
        found = self._shift()
        records.Records(self.conn, self.registry).create(
            "pets__chart_notes", {"pet": self.pet, "from_day": (found.day + timedelta(days=3)).isoformat(),
                                  "note": "Moved the bowl"})
        self.addCleanup(lambda: (self.conn.execute("DELETE FROM pets__chart_notes"), self.conn.commit()))
        words = self.text(self.get(f"/analysis/when-it-changed?first={FOOD}:{self.pet}&range=all"))
        self.assertIn("“Moved the bowl”", words)
        self.assertNotIn("Do you know what happened", words)
        flat = self.text(self.get(f"/analysis/when-it-changed?first={FOOD}:{self.pet}&range=3m"))
        self.assertIn("No clear shift in", flat)
        self.assertNotIn("Do you know what happened", flat)


if __name__ == "__main__":
    unittest.main()
