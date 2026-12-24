"""Tests for My own conversions (decision 0383): the standard units, a household's own ratio for one item or everything, where they are used, the preview, history, Remove, and what is refused."""
from datetime import date, datetime, timezone
from decimal import Decimal

from test_owners_groups_0375 import ITEMS, OwnersTestCase
from dashboard.core import (bars, daily, db, records, settings, takes_from, unit_change, units_custom as units, users_owners as
                            owning, watch)

FOODS, SERVINGS, MOVES = "pet_feeding__stock_foods", "pet_feeding__servings", "stock__movements"


class ConversionsTestCase(OwnersTestCase):
    MODULES = (*OwnersTestCase.MODULES, "pet_feeding")

    def setUp(self):
        super().setUp()
        self.app.config["TODAY"] = lambda: date(2026, 6, 1)
        self.app.config["NOW"] = lambda: datetime(2026, 6, 1, 12, tzinfo=timezone.utc)
        settings.put(self.conn, "household.country", "New Zealand")
        self.food = self.store.create(ITEMS, {"name": "Dry dog food", "category": "pet", "unit": "kg", "quantity": 3})
        self.pet = self.store.create("pets__pets", {"name": "Bella", "species": "dog"})
        self.store.create(FOODS, {"food": "Dry food", "item": self.food})

    def own(self, a, amount, b, item=None):
        return units.add(self.conn, self.registry, a, amount, b, (ITEMS, item) if item else None)

    def factor(self, a, b, item=None):
        return units.load(self.conn).factor(a, b, (ITEMS, item) if item else None)

    def refused(self, words, *args):
        before = self.conn.execute(f"SELECT COUNT(*) FROM {units.TABLE}").fetchone()[0]
        with self.assertRaises(units.ConversionError) as caught:
            self.own(*args)
        self.assertIn(words, str(caught.exception))
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {units.TABLE}").fetchone()[0], before)

    def feed(self, amount, unit, at="2026-06-01T08:00"):
        return self.store.create(SERVINGS, {"pet": self.pet, "given_at": at, "food": "Dry food", "amount": amount,
                                            "unit": unit})


class FactorTests(ConversionsTestCase):
    def test_standard_units_convert_without_being_asked(self):
        for a, b, times in (("kg", "g", "1000"), ("lb", "g", "453.59237"), ("Ounces", "g", "28.349523125"),
                            ("Litres", "ml", "1000"), ("tsp", "ml", "5"), ("tablespoons", "tsp", "3"), ("cups", "ml", "250"),
                            ("cm", "mm", "10"), ("feet", "inches", "12"), ("pouch", "pouches", "1")):
            self.assertEqual(self.factor(a, b), Decimal(times), (a, b))
        for a, b in (("g", "ml"), ("scoop", "g"), ("cup", "g"), ("gallon", "ml"), ("", "g"), ("cm", "ml")):
            self.assertIsNone(self.factor(a, b), (a, b))

    def test_a_country_has_its_own_spoons_cups_and_gallons(self):
        for country, unit, ml in (("Australia", "tbsp", "20"), ("United States", "cup", "236.5882365"),
                                  ("United States", "gallon", "3785.411784"), ("United Kingdom", "gallon", "4546.09")):
            settings.put(self.conn, "household.country", country)
            self.assertEqual(self.factor(unit, "ml"), Decimal(ml), (country, unit))

    def test_ones_own_works_both_ways_and_through_standard_units(self):
        self.own("scoop", "25", "g")
        self.assertEqual(self.factor("scoops", "kg"), Decimal("0.025"))
        self.assertEqual(self.factor("kg", "scoop"), 40)
        self.own("bag", "20", "scoops")
        self.assertEqual(self.factor("bag", "g"), 500)

    def test_an_items_own_wins_over_everything_and_stays_with_that_item(self):
        flour = self.store.create(ITEMS, {"name": "Flour", "category": "pantry", "unit": "g"})
        self.own("scoop", "25", "g")
        self.own("scoop", "40", "g", self.food)
        self.own("cup", "120", "g", flour)
        self.assertEqual(self.factor("scoop", "g", self.food), 40)
        self.assertEqual(self.factor("scoop", "g", flour), 25)
        self.assertEqual(self.factor("ml", "g", flour), Decimal("0.48"))
        self.assertIsNone(self.factor("cup", "g", self.food))
        self.assertIsNone(self.factor("cup", "g"))

    def test_a_household_says_what_its_own_cup_holds(self):
        self.own("cup", "200", "ml")
        self.assertEqual(self.factor("cup", "ml"), 200)
        self.assertEqual(self.factor("tbsp", "ml"), 15)
        self.refused("already: 1 cup = 200 ml", "cup", "220", "ml")

    def test_what_is_refused(self):
        self.refused("already converts kg to g", "kg", "900", "g")
        self.refused("Choose the item", "cup", "120", "g")
        self.refused("same unit", "pouch", "2", "pouches")
        for amount in ("", "0", "-1", "many", "NaN", "inf", "1e30", "0.0000001"):
            self.refused("number more than 0", "scoop", amount, "g")
        self.refused("both units", "", "25", "g")
        self.refused("40 letters", "s" * 41, "25", "g")
        self.refused("item could not be found", "scoop", "25", "g", 9999)
        self.refused("card number", "4111 1111 1111 1111", "25", "g")
        self.own("scoop", "25", "g")
        self.refused("already: 1 scoop = 25 g", "scoop", "30", "g")
        self.refused("already: 1 scoop = 25 g", "scoop", "1", "oz")
        self.refused("Choose the item", "scoop", "40", "ml")


class UsedTests(ConversionsTestCase):
    def plan(self, amount, unit):
        info = self.registry[SERVINGS]
        return takes_from.plan(self.store, info, {"pet": self.pet, "given_at": "2026-06-01T08:00", "food": "Dry food",
                                                  "amount": amount, "unit": unit})

    def test_food_in_scoops_comes_off_stock_in_kg(self):
        refused = self.plan(2, "scoop")
        self.assertEqual(refused.state, takes_from.REFUSED)
        self.assertIn("My own conversions", refused.words)
        self.own("scoop", "25", "g", self.food)
        ready = self.plan(2, "scoop")
        self.assertEqual((ready.state, ready.taken), (takes_from.READY, "0.05 kg"))
        self.assertIn("2 scoop is 0.05 kg", ready.words)

    def test_a_days_total_adds_scoops_to_grams_and_says_so(self):
        for amount, unit in ((120, "g"), (2, "scoop"), (1, "piece")):
            self.feed(amount, unit)
        info = self.registry[SERVINGS]
        words = lambda: daily.totals_words(info.table.daily, daily.days(  # noqa: E731
            self.conn, info, self.pet, "2026-06-01", "2026-06-01", None)[0])
        self.assertEqual(words(), "120 g, 2 scoops and 1 piece put out")
        self.own("scoop", "25", "g", self.food)
        self.assertEqual(words(), "170 g and 1 piece put out (2 scoops converted)")

    def test_bars_add_what_converts_and_keep_the_rest_apart(self):
        self.feed(2, "scoop", "2026-06-01T07:00")
        self.feed(1, "piece", "2026-06-01T07:30")
        self.feed(120, "g")
        self.own("scoop", "25", "g", self.food)
        page = self.see(self.rosa, f"/bars/{SERVINGS}/food?subject={self.pet}")
        self.assertIn("170 g", page)
        self.assertIn("2 scoops converted to g and added", page)
        self.assertIn("1 piece", page)

    def test_stock_used_before_a_unit_change_counts_in_the_new_unit(self):
        self.store.create(MOVES, {"item": self.food, "reason": "used", "amount": 1, "happened_on": "2026-06-01"})
        info = self.registry[MOVES]
        entry = dict(self.conn.execute(f"SELECT * FROM {MOVES} WHERE reason = 'used'").fetchone())
        rule = next(r for r in info.table.bars if r["key"] == "used")
        found = bars.amounts(rule, bars.Period(date(2026, 6, 1), date(2026, 6, 1), entries=[entry]), "g",
                             units.turner(self.conn, info))
        self.assertEqual((found.total, found.turned), (1000, {"kg": 1}))

    def test_change_unit_knows_the_usual_ones_and_shows_them_first(self):
        found = unit_change.plan(self.store, ITEMS, self.food, "g", "convert", "")
        self.assertEqual((found["factor"], found["known"], found["total_after"]), (1000, True, 3000))
        answer = self.press(self.rosa, f"/t/{ITEMS}/{self.food}/unit", step="preview", unit="g", how="convert", factor="")
        self.assertIn("a conversion Dashboard Plus knows", answer.get_data(as_text=True))
        with self.assertRaises(records.ValidationError):
            unit_change.plan(self.store, ITEMS, self.food, "packs", "convert", "")
        self.own("pack", "500", "g", self.food)
        self.assertEqual(unit_change.plan(self.store, ITEMS, self.food, "packs", "convert", "")["factor"], 2)

    def test_drinking_water_counts_a_jug_the_household_measured(self):
        jugs = self.store.create(ITEMS, {"name": "Water jugs", "category": "water", "drinking": True, "unit": "jugs",
                                         "quantity": 4})
        supply = lambda: watch.supplies(self.conn, self.registry)[0]  # noqa: E731
        self.assertEqual((supply().total, supply().wrong_unit), (0, ["Water jugs (4 jugs)"]))
        self.own("jug", "10", "litres", jugs)
        self.assertEqual((supply().total, supply().wrong_unit), (40, []))

    def test_medicine_is_never_converted(self):
        for info in self.registry.values():
            if info.table.private or info.table.health:
                self.assertIsNone(units.turner(self.conn, info), info.name)


class PageTests(ConversionsTestCase):
    HREF = "/settings/conversions"

    def test_preview_saves_nothing_then_save_history_and_remove(self):
        self.assertIn(self.HREF, self.see(self.rosa, "/settings"))
        form = {"from_unit": "scoop", "amount": "25", "to_unit": "g", "item": f"{ITEMS}:{self.food}"}
        preview = self.press(self.rosa, self.HREF, step="preview", **form).get_data(as_text=True)
        for words in ("1 scoop = 25 g", "For: Dry dog food", "10 scoops = 250 g", "1 kg is about 40 scoops"):
            self.assertIn(words, preview)
        self.assertEqual(units.load(self.conn).own, [])
        self.assertEqual(self.press(self.rosa, self.HREF, step="save", **form).status_code, 302)
        page = self.see(self.leo, self.HREF)
        self.assertIn("added 1 scoop = 25 g, for Dry dog food", page)
        self.assertIn("Rosa Garcia", page)
        number = units.load(self.conn).own[0].id
        self.assertEqual(self.press(self.leo, f"{self.HREF}/{number}/remove").status_code, 302)
        page = self.see(self.rosa, self.HREF)
        self.assertIn("removed 1 scoop = 25 g, for Dry dog food", page)
        self.assertEqual(self.press(self.leo, f"{self.HREF}/{number}/remove").status_code, 409)

    def test_a_refusal_never_puts_a_card_number_back(self):
        answer = self.press(self.rosa, self.HREF, step="preview", from_unit="4111 1111 1111 1111", amount="2", to_unit="g")
        self.assertEqual(answer.status_code, 422)
        self.assertNotIn("4111 1111", answer.get_data(as_text=True))

    def test_nobody_else_sees_one_for_an_item_in_a_private_list(self):
        secret = self.store.create(ITEMS, {"name": "Surprise cake mix", "category": "pantry", "unit": "g"})
        kept = self.own("sachet", "77", "g", secret)
        self.give(ITEMS, (owning.PERSON, self.rosa))
        self.assertIn("Surprise cake mix", self.see(self.rosa, self.HREF))
        page = self.see(self.leo, self.HREF)
        for words in ("Surprise cake mix", "sachet", "switched off"):
            self.assertNotIn(words, page)
        self.assertEqual(self.press(self.leo, f"{self.HREF}/{kept.id}/remove").status_code, 409)
        answer = self.press(self.leo, self.HREF, step="preview", from_unit="scoop", amount="2", to_unit="g",
                            item=f"{ITEMS}:{secret}")
        self.assertIn("item could not be found", answer.get_data(as_text=True))

    def test_an_older_data_file_starts_with_none(self):
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {units.TABLE}").fetchone()[0], 0)
        self.assertTrue(db.kept_read(self.conn, ("x",), lambda: True))
