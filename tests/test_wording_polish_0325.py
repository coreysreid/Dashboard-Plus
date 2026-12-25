"""Tests for decision 0325: one "Nothing in <list> yet." wording, the empty week's pointer, the percent weight rule's wording, and the Review keys off switch."""
import html
import re
import shutil

from support import ROOT, TempDirTestCase
from test_health_weight_watch_0183 import PETS, WatchTestCase
from test_home_setup import HomeSetupTestCase
from test_list_wording_0198 import ShippedListsTestCase
from test_review_speedups import BASE, SpeedTestCase
from dashboard.core import my_views, settings, weight_watch
from dashboard.web import checklist

OLD_WORDS = ("No storage spots yet", "No connections yet", "No rooms or areas yet", "No panels yet", "No views yet",
             "No helpers yet", "No rooms yet", "No views to add yet", "This view has no panels yet")
TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
ADVICE = ("overweight", "underweight", "obese", "healthy", "should", "normal")


def words(page: str) -> str:
    main = page[page.index("<main>"):page.index("</main>")] if "<main>" in page else page
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)))


class NothingInTests(HomeSetupTestCase):
    def test_set_up_my_home_says_nothing_in_each_empty_list(self):
        said = words(self.get("/set-up-home").get_data(as_text=True))
        self.assertIn("Nothing in rooms and areas yet.", said)
        self.place("Kitchen")
        said = words(self.get("/set-up-home").get_data(as_text=True))
        self.assertIn("Nothing in storage spots in Kitchen yet.", said)
        self.assertIn("Nothing in connections from Kitchen yet.", said)
        for old in OLD_WORDS:
            self.assertNotIn(old, said)


class NothingInViewsAndHelpers(ShippedListsTestCase):
    def test_helpers_and_my_views_say_nothing_in_the_list_yet(self):
        client = self.client()
        self.assertIn("Nothing in Connections yet.", words(self.page(client, "/settings/connections")))
        self.assertIn("Nothing in My views yet.", words(self.page(client, "/views")))
        view = my_views.create(self.conn, "Weekend")
        self.assertIn("Nothing in Weekend yet.", words(self.page(client, "/views")))
        self.assertIn("Nothing in Weekend yet.", words(self.page(client, f"/views/{view}")))
        self.assertIn("Nothing in Weekend yet.", words(self.page(client, f"/views/{view}/edit")))
        for path in ("/settings/connections", "/views", f"/views/{view}", f"/views/{view}/edit"):
            said = words(self.page(client, path))
            for old in OLD_WORDS:
                self.assertNotIn(old, said, path)

    def test_the_old_empty_words_are_gone_from_the_templates(self):
        for name in ("home_setup.html", "helpers.html", "my_views.html", "my_view.html", "my_view_edit.html",
                     "my_view_add.html", "exit_sketch.html", "_exit_parts.html"):
            text = (TEMPLATES / name).read_text(encoding="utf-8")
            for old in OLD_WORDS:
                self.assertNotIn(old, text, name)


class EmptyWeekTests(ShippedListsTestCase):
    def test_an_empty_week_points_to_things_to_do(self):
        client = self.client()
        page = self.page(client, "/to-do/week")
        self.assertIn("Nothing due this week. Things to do shows later dates.", words(page))
        self.assertIn('<a href="/to-do">Things to do</a>', page)
        self.assertEqual(checklist.empty_words("week"), "Nothing due this week. Things to do shows later dates.")

    def test_other_windows_and_a_chosen_list_keep_their_words(self):
        self.assertTrue(checklist.empty_words("today").startswith("Nothing due or late today"))
        self.assertTrue(checklist.empty_words("week", "Home care jobs").startswith("Nothing due or late this week in Home"))


class PercentWeightTests(WatchTestCase):
    def set_target(self, pet, target, percent, unit="kg"):
        self.store.update(PETS, pet, {"weight_target": target, "weight_percent": percent, "weight_watch_unit": unit})

    def test_below_the_target_by_more_than_the_percent(self):
        pet = self.pet()
        self.set_target(pet, 9.5, 4)  # 4% of 9.5 is 0.38, so 9.12 is the edge
        self.weigh(pet, "2026-12-03", 9.1)
        (line,) = self.lines()
        self.assertEqual(line.words, f"Rex weighed 9.1 kg on {self.show('2026-12-03')}, below the target weight of 9.5 kg")

    def test_above_the_target_by_more_than_the_percent(self):
        pet = self.pet()
        self.set_target(pet, 9.5, 4)
        self.weigh(pet, "2026-12-03", 9.9)
        (line,) = self.lines()
        self.assertEqual(line.words, f"Rex weighed 9.9 kg on {self.show('2026-12-03')}, above the target weight of 9.5 kg")

    def test_inside_the_percent_and_exactly_on_the_edge_say_nothing(self):
        pet = self.pet()
        self.set_target(pet, 10, 10)
        self.weigh(pet, "2026-12-01", 9.5)
        self.assertEqual(self.lines(), [])
        self.weigh(pet, "2026-12-02", 9)  # exactly 10% under: not below the edge
        self.assertEqual(self.lines(), [])
        self.weigh(pet, "2026-12-03", 11)  # exactly 10% over
        self.assertEqual(self.lines(), [])

    def test_a_target_with_no_percent_or_a_percent_with_no_target_does_nothing(self):
        pet = self.pet()
        self.store.update(PETS, pet, {"weight_target": 9.5})
        self.weigh(pet, "2026-12-03", 5)
        self.assertEqual(self.lines(), [])
        self.store.update(PETS, pet, {"weight_target": None, "weight_percent": 4})
        self.assertEqual(self.lines(), [])

    def test_the_other_unit_is_converted_exactly_and_shown_beside(self):
        pet = self.pet()
        self.set_target(pet, 9.5, 4, unit="kg")
        self.weigh(pet, "2026-12-03", 20, unit="lb")  # about 9.07 kg
        (line,) = self.lines()
        self.assertEqual(line.words, f"Rex weighed 20 lb (about 9.07 kg) on {self.show('2026-12-03')}, "
                                     f"below the target weight of 9.5 kg")

    def test_the_fixed_numbers_use_the_same_target_weight_words(self):
        pet = self.pet(below=9.5, above=14)
        self.weigh(pet, "2026-12-03", 9.1)
        self.assertEqual(self.lines()[0].words,
                         f"Rex weighed 9.1 kg on {self.show('2026-12-03')}, below the target weight of 9.5 kg")

    def test_no_advice_words_and_stop_still_works(self):
        pet = self.pet()
        self.set_target(pet, 9.5, 4)
        self.weigh(pet, "2026-12-03", 9.1)
        (line,) = self.lines()
        for word in ADVICE:
            self.assertNotIn(word, line.words.lower())
        self.assertTrue(line.key)
        self.store.update(PETS, pet, {"weight_watch_stopped": line.key})
        self.assertTrue(self.lines()[0].stopped)

    def test_the_pets_form_asks_for_both_and_they_stay_private(self):
        text = (ROOT / "modules" / "pets" / "labels.toml").read_text(encoding="utf-8")
        self.assertIn("weight_target", text)
        self.assertIn("weight_percent", text)
        tables = (ROOT / "modules" / "pets" / "tables.toml").read_text(encoding="utf-8")
        self.assertIn('target = "weight_target"', tables)
        self.assertIn('percent = "weight_percent"', tables)


class ReviewKeysTests(SpeedTestCase):
    def setUp(self):
        super().setUp()
        self.receipt()

    def test_on_by_default(self):
        self.assertEqual(settings.household_choice(self.conn, "review_keys"), "on")
        page = self.page()
        self.assertIn('<script src="/static/review-keys.js" defer data-keys="on"></script>', page)
        self.assertIn('id="review-keys"', page)

    def test_off_means_no_key_script_and_no_help_line_but_the_buttons_stay(self):
        settings.put(self.conn, "household.review_keys", "off")
        page = self.page()
        self.assertNotIn('id="review-keys"', page)
        self.assertNotIn("<kbd>", page)
        self.assertIn('data-keys="off"', page)  # the script ticks groups still, but no key does anything
        self.assertIn('formaction="/review/ticked/accept"', page)
        self.assertIn("data-accept", page)

    def test_settings_saves_the_choice(self):
        settings_page = self.client.get("/settings/home", base_url=BASE).get_data(as_text=True)
        self.assertIn('name="review_keys"', settings_page)
        reply = self.post("/settings", {"modules": ["stock"], "review_keys": "off", "week_starts": "monday"})
        self.assertEqual(reply.status_code, 302, reply.get_data(as_text=True)[:300])
        self.assertEqual(settings.household_choice(self.conn, "review_keys"), "off")
        self.assertNotIn('id="review-keys"', self.page())
        self.post("/settings", {"modules": ["stock"], "review_keys": "on", "week_starts": "monday"})
        self.assertIn('id="review-keys"', self.page())

    def test_the_script_does_nothing_on_keys_when_off(self):
        script = (ROOT / "src" / "dashboard" / "web" / "static" / "review-keys.js").read_text(encoding="utf-8")
        self.assertLess(script.index("if (!keysOn) return;"), script.index('addEventListener("keydown"'))

    def test_a_bad_value_is_refused(self):
        reply = self.post("/settings", {"modules": ["stock"], "review_keys": "sometimes", "week_starts": "monday"})
        self.assertEqual(reply.status_code, 422)
        self.assertEqual(settings.household_choice(self.conn, "review_keys"), "on")
