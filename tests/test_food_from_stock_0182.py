"""Tests for Taken from Stock (decision 0182): off until chosen, food by food; the same or an exact unit only; asked on the same save; edits, delete, Undo and a second press each move Stock once; a day with no stock is said."""
import shutil

from support import ROOT, freeze_today
from test_module_pet_feeding import BASE, FeedingTestCase
from dashboard.core import actions, modules, records, takes_from

FEED, CHOICES = "pet_feeding__servings", "pet_feeding__stock_foods"
ITEMS, MOVES = "stock__items", "stock__movements"
DOG_FOOD = "Example dry dog food"


class StockTestCase(FeedingTestCase):
    MODULES = ("people", "pets", "pet_feeding", "stock")

    def setUp(self):
        super().setUp()
        freeze_today(self)
        self.bag = self.records.create(ITEMS, {"name": DOG_FOOD, "category": "pet", "unit": "kg"})
        self.records.create(MOVES, {"item": self.bag, "reason": "bought", "amount": 2, "happened_on": "2026-11-10"})

    def choose(self, food=DOG_FOOD, item=None):
        return self.records.create(CHOICES, {"food": food, "item": item or self.bag})

    def left(self, item=None):
        return self.records.get(ITEMS, item or self.bag)["quantity"]

    def outs(self, item=None):
        return [(r["reason"], r["amount"], r["unit"], r["happened_on"]) for r in self.conn.execute(
            "SELECT * FROM stock__movements WHERE item = ? AND reason = 'used' AND deleted_at IS NULL ORDER BY id",
            (item or self.bag,))]

    def take(self, entry_id=None, answer="take", op=None, **values):
        values = {"pet": self.rex, "given_at": "2026-11-20T07:15", "kind": "bowl", "food": DOG_FOOD, "amount": 120,
                  "unit": "g", **values}
        return takes_from.save(self.records, self.info, entry_id, values, answer, op or actions.new_operation())

    def plan(self, **values):
        whole = {"pet": self.rex, "given_at": "2026-11-20T07:15", "food": DOG_FOOD, "amount": 120, "unit": "g",
                 **values}
        return takes_from.plan(self.records, self.info, whole)


class OffByDefaultTests(StockTestCase):
    def test_nothing_is_chosen_at_first_and_a_feeding_of_the_same_name_takes_nothing(self):
        self.assertEqual(self.records.count(CHOICES), 0)
        self.assertEqual(self.plan().state, takes_from.OFF)
        self.feed()
        self.assertEqual(self.left(), 2)
        self.assertEqual(self.outs(), [])

    def test_the_form_asks_nothing_and_takes_nothing_until_a_food_is_chosen(self):
        client = self.client()
        reply = client.post(f"/t/{FEED}/new", data={"_csrf": client.csrf, "pet": self.rex, "given_at": "2026-11-20T07:15",
                                                     "kind": "bowl", "food": DOG_FOOD, "amount": "120", "unit": "g",
                                                     "then": "done"}, base_url=BASE)
        self.assertEqual(reply.status_code, 302)
        self.assertEqual(self.records.count(FEED), 1)
        self.assertEqual(self.left(), 2)

    def test_a_blank_amount_or_another_food_takes_nothing(self):
        self.choose()
        self.assertEqual(self.plan(amount=None).state, takes_from.OFF)
        self.assertEqual(self.plan(food="Example wet food").state, takes_from.OFF)

    def test_saving_a_feeding_in_code_never_takes_on_its_own(self):
        self.choose()
        self.feed()
        self.assertEqual(self.left(), 2)


class UnitTests(StockTestCase):
    def test_exact_conversions_only(self):
        self.assertEqual(takes_from.factor("g", "kg"), takes_from.factor("grams", "KG"))
        self.assertEqual(str(takes_from.factor("kg", "g")), "1000")
        self.assertEqual(str(takes_from.factor("ml", "litres")), "0.001")
        self.assertEqual(takes_from.factor("pouch", "pouches"), 1)
        for a, b in (("cups", "kg"), ("scoop", "kg"), ("g", "ml"), ("pouch", "bags"), ("g", ""), ("", "")):
            self.assertIsNone(takes_from.factor(a, b), (a, b))

    def test_a_matching_unit_takes_the_same_amount(self):
        tins = self.records.create(ITEMS, {"name": "Example wet cat food", "category": "pet", "unit": "pouches"})
        self.records.create(MOVES, {"item": tins, "reason": "bought", "amount": 12, "happened_on": "2026-11-10"})
        self.choose("Example wet cat food", tins)
        entry, saved = self.take(food="Example wet cat food", amount=1, unit="pouch", pet=self.luna)
        self.assertTrue(saved)
        self.assertEqual(self.outs(tins), [("used", 1.0, "pouches", "2026-11-20")])
        self.assertEqual(self.left(tins), 11)

    def test_a_converted_unit_takes_the_exact_amount_on_the_feedings_day_with_a_note(self):
        self.choose()
        plan = self.plan()
        self.assertEqual((plan.state, plan.taken), (takes_from.READY, "0.12 kg"))
        self.assertIn("Take 0.12 kg off Example dry dog food in Stock? (120 g is 0.12 kg)", plan.words)
        self.assertIn("not food eaten", plan.words)
        entry, _ = self.take()
        self.assertEqual(self.outs(), [("used", 0.12, "kg", "2026-11-20")])
        self.assertEqual(self.left(), 1.88)
        move = self.records.get(FEED, entry)["stock_out"]
        self.assertEqual(self.records.get(MOVES, move)["notes"], "Food put out for Rex (120 g)")
        history = [h["after"].get("_words") for h in self.records.history(FEED, entry) if h["after"]]
        self.assertIn("took 0.12 kg off Example dry dog food in Stock (120 g put out)", history)

    def test_a_unit_that_does_not_convert_exactly_is_refused_in_plain_words(self):
        self.choose()
        plan = self.plan(unit="scoop", amount=1)
        self.assertEqual(plan.state, takes_from.REFUSED)
        self.assertIn("this feeding is in scoop and Example dry dog food counts in kg", plan.words)
        self.assertIn("can't be converted exactly, so nothing is guessed", plan.words)
        with self.assertRaises(records.ValidationError):
            self.take(unit="scoop", amount=1)
        self.assertEqual((self.records.count(FEED), self.outs()), (0, []))
        self.take(unit="scoop", amount=1, answer="skip")
        self.assertEqual((self.records.count(FEED), self.left()), (1, 2))


class FollowTests(StockTestCase):
    def setUp(self):
        super().setUp()
        self.choose()
        self.entry, _ = self.take()

    def test_editing_the_amount_changes_its_own_stock_out_once(self):
        self.records.update(FEED, self.entry, {"amount": 150})
        self.assertEqual(self.outs(), [("used", 0.15, "kg", "2026-11-20")])
        self.assertEqual(self.left(), 1.85)
        self.records.update(FEED, self.entry, {"amount": 150})  # the same again changes nothing
        self.assertEqual(self.left(), 1.85)
        move = self.records.get(FEED, self.entry)["stock_out"]
        self.assertEqual(self.records.get(MOVES, move)["notes"], "Food put out for Rex (150 g)")

    def test_editing_to_another_food_or_unit_puts_it_back(self):
        self.records.update(FEED, self.entry, {"unit": "scoop", "amount": 1})
        self.assertEqual((self.outs(), self.left()), ([], 2))
        self.assertIsNone(self.records.get(FEED, self.entry)["stock_out"])
        words = takes_from.latest_words(self.records, self.info, self.entry)
        self.assertEqual(words, "put 0.12 kg back in Example dry dog food in Stock: no longer taken for this feeding")

    def test_deleting_the_feeding_puts_it_back_and_restore_takes_it_again(self):
        self.records.delete(FEED, self.entry)
        self.assertEqual((self.outs(), self.left()), ([], 2))
        self.records.restore(FEED, self.entry)
        self.assertEqual(self.left(), 1.88)
        self.assertEqual(len(self.outs()), 1)
        self.assertEqual(self.records.get(FEED, self.entry)["stock_out"],
                         self.conn.execute("SELECT id FROM stock__movements WHERE reason = 'used'").fetchone()[0])

    def test_restore_is_refused_whole_when_stock_has_run_out_since(self):
        self.records.delete(FEED, self.entry)
        self.records.create(MOVES, {"item": self.bag, "reason": "used", "amount": 2})
        with self.assertRaises(records.ValidationError):
            self.records.restore(FEED, self.entry)
        self.assertTrue(self.records.get(FEED, self.entry, include_deleted=True)["deleted_at"])

    def test_its_stock_out_changes_only_through_the_feeding(self):
        move = self.records.get(FEED, self.entry)["stock_out"]
        with self.assertRaises(records.ValidationError) as caught:
            self.records.update(MOVES, move, {"amount": 1})
        self.assertIn("Change or delete that feeding instead", caught.exception.problems["amount"])
        self.records.update(MOVES, move, {"notes": "From the new bag"})
        with self.assertRaises(records.ValidationError):
            self.records.delete(MOVES, move)
        self.records.delete(FEED, self.entry)
        with self.assertRaises(records.ValidationError) as caught:
            self.records.restore(MOVES, move)
        self.assertIn("Restore that feeding instead", caught.exception.problems["restore"])
        self.assertEqual(self.left(), 2)

    def test_nobody_can_type_or_send_the_link(self):
        move = self.records.get(FEED, self.entry)["stock_out"]
        with self.assertRaises(records.ValidationError):
            self.feed(stock_out=move)
        with self.assertRaises(records.ValidationError):
            self.records.update(FEED, self.entry, {"stock_out": None})

    def test_a_second_press_of_the_same_save_does_nothing(self):
        op = actions.new_operation()
        first, saved = self.take(op=op, amount=100)
        again, saved_again = self.take(op=op, amount=100)
        self.assertEqual((first, saved, again, saved_again), (first, True, first, False))
        self.assertEqual(self.records.count(FEED), 2)
        self.assertEqual(self.left(), 1.78)

    def test_undo_puts_it_back_once(self):
        op = actions.new_operation()
        entry, _ = self.take(op=op, amount=100)
        self.assertEqual(self.left(), 1.78)
        takes_from.undo(self.records, self.info, entry, op)
        self.assertEqual(self.left(), 1.88)
        with self.assertRaises(takes_from.NothingToUndo):
            takes_from.undo(self.records, self.info, entry, op)
        self.assertEqual(self.left(), 1.88)
        self.assertEqual(self.records.count(FEED), 2)  # the feeding itself stays

    def test_a_food_is_chosen_for_one_item_only(self):
        with self.assertRaises(records.ValidationError) as caught:
            self.choose(DOG_FOOD.upper())
        self.assertIn("already has a Stock item chosen", caught.exception.problems["food"])


class BackdatedTests(StockTestCase):
    def test_a_day_before_any_stock_came_in_is_said_and_nothing_is_taken(self):
        self.choose()
        plan = self.plan(given_at="2026-11-05T08:00")
        self.assertEqual(plan.state, takes_from.REFUSED)
        self.assertIn("no batch of Example dry dog food had stock on 05/11/26", plan.words)
        with self.assertRaises(records.ValidationError):
            self.take(given_at="2026-11-05T08:00")
        self.assertEqual((self.records.count(FEED), self.left()), (0, 2))

    def test_a_backdated_feeding_after_stock_came_in_takes_on_its_own_day(self):
        self.choose()
        self.take(given_at="2026-11-12T08:00")
        self.assertEqual(self.outs(), [("used", 0.12, "kg", "2026-11-12")])

    def test_moving_a_feeding_to_a_day_with_no_stock_is_refused_with_a_way_out(self):
        self.choose()
        entry, _ = self.take()
        with self.assertRaises(records.ValidationError) as caught:
            self.records.update(FEED, entry, {"given_at": "2026-11-05T08:00"})
        self.assertIn("Stock can't follow this change", caught.exception.problems["_stock"])
        self.take(entry, answer="skip", given_at="2026-11-05T08:00")
        self.assertEqual((self.outs(), self.left()), ([], 2))


class PageTests(StockTestCase):
    def form(self, **values):
        return {"pet": self.rex, "given_at": "2026-11-20T07:15", "kind": "bowl", "food": DOG_FOOD, "amount": "120",
                "unit": "g", "then": "done", **values}

    def answer(self, page: str, what: str) -> str:
        start = page.index(f'name="_stock" value="{what}:')
        return page[start + len('name="_stock" value="'):page.index('"', start + len('name="_stock" value="'))]

    def test_the_same_save_asks_first_and_takes_only_when_pressed(self):
        self.choose()
        client = self.client()
        asked = client.post(f"/t/{FEED}/new", data=dict(self.form(), _csrf=client.csrf), base_url=BASE)
        page = asked.get_data(as_text=True)
        self.assertEqual((asked.status_code, self.records.count(FEED)), (200, 0))
        self.assertIn("Nothing is saved yet.", page)
        self.assertIn("Take 0.12 kg off Example dry dog food in Stock?", page)
        self.assertIn("Save and take 0.12 kg from Stock", page)
        self.assertIn("Save without taking from Stock", page)
        self.assertNotIn("eaten", page.replace("not food eaten", "").replace("necessarily eaten", ""))
        value = self.answer(page, "take")
        body = dict(self.form(), _csrf=client.csrf, _stock=value)
        done = client.post(f"/t/{FEED}/new", data=body, base_url=BASE)
        self.assertEqual(done.status_code, 302)
        again = client.post(f"/t/{FEED}/new", data=body, base_url=BASE)  # a double press saves nothing more
        self.assertEqual(again.status_code, 302)
        self.assertEqual((self.records.count(FEED), self.left()), (1, 1.88))
        notice = client.get(done.headers["Location"], base_url=BASE).get_data(as_text=True)
        self.assertIn("Saved: 120 g put out for Rex. 0.12 kg taken off Example dry dog food (1.88 kg left).", notice)
        self.assertIn("Undo: put 0.12 kg back in Stock", notice)
        start = notice.index(f'action="/t/{FEED}/') + len('action="')
        href = notice[start:notice.index('"', start)]
        self.assertIn("/stock-undo/", href)
        first = client.post(href, data={"_csrf": client.csrf}, base_url=BASE)
        self.assertEqual(self.left(), 2)
        said = client.get(first.headers["Location"], base_url=BASE).get_data(as_text=True)
        self.assertIn("Saved. You put 0.12 kg back in Example dry dog food in Stock (Undo).", said)
        second = client.post(href, data={"_csrf": client.csrf}, base_url=BASE)
        self.assertEqual((second.status_code, self.left(), self.records.count(FEED)), (409, 2, 1))
        self.assertIn("That was already put back", second.get_data(as_text=True))

    def test_save_without_taking_saves_the_feeding_only(self):
        self.choose()
        client = self.client()
        page = client.post(f"/t/{FEED}/new", data=dict(self.form(), _csrf=client.csrf), base_url=BASE).get_data(as_text=True)
        client.post(f"/t/{FEED}/new", data=dict(self.form(), _csrf=client.csrf, _stock=self.answer(page, "skip")),
                    base_url=BASE)
        self.assertEqual((self.records.count(FEED), self.left()), (1, 2))

    def test_a_refused_unit_offers_only_saving_without_taking(self):
        self.choose()
        client = self.client()
        page = client.post(f"/t/{FEED}/new", data=dict(self.form(unit="scoop", amount="1"), _csrf=client.csrf),
                           base_url=BASE).get_data(as_text=True)
        self.assertIn("can&#39;t be converted exactly", page)
        self.assertNotIn('value="take:', page)
        self.assertIn('value="skip:', page)

    def test_a_changed_answer_is_asked_again(self):
        self.choose()
        client = self.client()
        page = client.post(f"/t/{FEED}/new", data=dict(self.form(), _csrf=client.csrf), base_url=BASE).get_data(as_text=True)
        stale = self.answer(page, "take")
        again = client.post(f"/t/{FEED}/new", data=dict(self.form(amount="200"), _csrf=client.csrf, _stock=stale),
                            base_url=BASE)
        self.assertEqual((again.status_code, self.records.count(FEED)), (200, 0))
        self.assertIn("Take 0.2 kg off", again.get_data(as_text=True))

    def test_editing_follows_and_restore_refusal_is_said_on_the_page(self):
        self.choose()
        entry, _ = self.take()
        client = self.client()
        reply = client.post(f"/t/{FEED}/{entry}", data=dict(self.form(amount="150"), _csrf=client.csrf), base_url=BASE)
        self.assertEqual(reply.status_code, 302)
        self.assertEqual(self.left(), 1.85)
        client.post(f"/t/{FEED}/{entry}/delete", data={"_csrf": client.csrf}, base_url=BASE)
        self.assertEqual(self.left(), 2)
        self.records.create(MOVES, {"item": self.bag, "reason": "used", "amount": 2})
        refused = client.post(f"/t/{FEED}/{entry}/restore", data={"_csrf": client.csrf}, base_url=BASE)
        self.assertEqual(refused.status_code, 409)
        self.assertIn("more than there is", refused.get_data(as_text=True))

    def test_an_edit_stock_cannot_follow_offers_to_put_it_back_instead(self):
        self.choose()
        entry, _ = self.take()
        client = self.client()
        body = dict(self.form(given_at="2026-11-05T08:00"), _csrf=client.csrf)
        refused = client.post(f"/t/{FEED}/{entry}", data=body, base_url=BASE)
        page = refused.get_data(as_text=True)
        self.assertEqual((refused.status_code, self.left()), (422, 1.88))
        self.assertIn("Stock can&#39;t follow this change.", page)
        self.assertIn("no batch of Example dry dog food had stock on 05/11/26", page)
        self.assertIn("Save, and put it back in Stock", page)
        done = client.post(f"/t/{FEED}/{entry}", data=dict(body, _stock=self.answer(page, "skip")), base_url=BASE)
        self.assertEqual(done.status_code, 302)
        self.assertEqual((self.left(), self.records.get(FEED, entry)["given_at"][:10]), (2, "2026-11-05"))
        said = client.get(done.headers["Location"], base_url=BASE).get_data(as_text=True)
        self.assertIn("you chose not to take it for this feeding", said)

    def test_the_stock_item_page_offers_the_choice_and_the_feeding_page_no_stock_button(self):
        client = self.client()
        item = self.page(f"/t/{ITEMS}/{self.bag}", client)
        self.assertIn(f"/t/{CHOICES}/new?item={self.bag}", item)
        self.assertIn("Take food put out from this item", item)
        self.choose()
        self.assertIn("Food put out taken from this item", self.page(f"/t/{ITEMS}/{self.bag}", client))
        entry = self.feed()
        self.assertNotIn(f"/t/{MOVES}/new?", self.page(f"/t/{FEED}/{entry}", client))


class DeclarationTests(StockTestCase):
    def test_the_takes_from_section_is_checked(self):
        folder = self.tmp / "check"
        shutil.copytree(ROOT / "modules" / "pet_feeding", folder / "pet_feeding")
        tables = folder / "pet_feeding" / "tables.toml"
        text = tables.read_text(encoding="utf-8")
        tables.write_text(text.replace('reason = "used"\n', 'reason = "used"\nsurprise = 1\n', 1), encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder / "pet_feeding")
        self.assertIn("takes_from: unknown setting 'surprise'", str(caught.exception))
        tables.write_text(text.replace('link = "stock_out"', 'link = "pet"', 1), encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder / "pet_feeding")
        self.assertIn("'link' must name a link column into another module's list", str(caught.exception))

    def test_a_reason_that_adds_is_refused_once_stock_is_loaded(self):
        found = {m.name: m for m in self.report.loaded}
        feeding = found["pet_feeding"]
        self.assertEqual(modules._cross_module_takes_from_problems(feeding, found), [])
        feeding.tables["servings"].takes_from["reason"] = "bought"
        try:
            self.assertIn("'reason' at one of its reasons that takes away",
                          modules._cross_module_takes_from_problems(feeding, found)[0])
        finally:
            feeding.tables["servings"].takes_from["reason"] = "used"

    def test_without_stock_the_feeding_log_works_and_never_asks(self):
        registry = {k: v for k, v in self.registry.items() if not k.startswith("stock__")}
        store = records.Records(self.conn, registry)
        self.assertIsNone(takes_from.parts(store, registry[FEED]))
