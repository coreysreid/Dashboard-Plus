"""Tests for decision 0208 (part 1): Lane B's Week at a glance and Pet food from Stock drafts as regression checks, for the checks no earlier test proved: lines that move, vanish and link; one Stock out per feeding through edits, a changed pet, delete, restore, Undo and a second press; refused units and empty days in words; helpers and Bring in never taking stock."""
import io
import re
from datetime import date, timedelta
from html import unescape
from test_arrange_week_glance_0179 import ROUTINES, WeekGlanceCase
from test_bar_charts import BASE as WEEK_BASE
from test_module_pet_feeding import BASE
from test_food_from_stock_0182 import CHOICES, DOG_FOOD, FEED, ITEMS, MOVES, StockTestCase
from dashboard.core import actions, checklist, settings, takes_from


def plain(page: str) -> str:
    main = page.split("<main>", 1)[1].split("</main>", 1)[0] if "<main>" in page else page
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'")


class WeekLinesTests(WeekGlanceCase):
    """Week at a glance DESIGN checks 2, 7, 9 and the "every line links to its record" rule (decision 0179)."""

    def test_a_corrected_date_moves_the_line_and_a_deleted_record_takes_it_away(self):
        self.store.update(ROUTINES, self.bins, {"next_due": "2026-11-25"})
        html = self.card()
        wed = html[html.index("Wed 25 Nov"):html.index("Thu 26 Nov")]
        self.assertIn("Put the bins out", wed)
        sun = html[html.index("Sun 22 Nov"):html.index("Mon 23 Nov")]
        self.assertNotIn("Put the bins out", sun)
        self.store.delete(ROUTINES, self.bins)
        self.assertNotIn("Put the bins out", self.card())
        self.store.restore(ROUTINES, self.bins)
        self.assertIn("Put the bins out", self.card())

    def test_every_line_links_to_a_record_that_opens_and_the_words_name_the_same_lines(self):
        item = self.store.create("stock__items", {"name": "Example tinned beans", "quantity": 3, "minimum": 1})
        self.store.create("stock__lots", {"item": item, "quantity": 3, "expires": "2026-11-25"})
        html = self.card()
        grid, words = html.split('<details class="week-words"', 1)
        links = re.findall(r'<a href="(/t/[^"]+)"', grid)
        self.assertEqual(len(links), 4)  # one per line, and none is without its own record
        self.assertEqual(len(set(links)), 4)
        self.assertEqual(re.findall(r'<a href="(/t/[^"]+)"', words), [])  # the words are plain sentences
        for line in ("Put the bins out", "Wash the sheets", "Flea drops", "tinned beans"):
            self.assertIn(line, words)
        for href in links:
            self.assertEqual(self.web.get(href, base_url=WEEK_BASE).status_code, 200, href)

    def test_a_household_with_one_part_switched_off_sees_only_the_rest_and_none_leaves_no_card(self):
        self.conn.execute("UPDATE core__modules SET enabled = 0 WHERE name = 'routines'")
        html = self.card()
        self.assertNotIn("Put the bins out", html)
        self.assertIn("Flea drops", html)
        self.conn.execute("UPDATE core__modules SET enabled = 0 WHERE name = 'pets'")
        self.assertNotIn('data-card="week-glance"', self.page("/", self.web))

    def test_the_private_sentence_is_said_only_while_a_private_list_is_switched_on(self):
        self.assertIn(self.PRIVATE, self.card())
        self.conn.execute("UPDATE core__modules SET enabled = 0 WHERE name = 'medicine_doses'")
        self.assertNotIn(self.PRIVATE, self.card())

    PRIVATE = "Private lists, such as medicine doses, are not listed here."

    def test_the_words_list_every_day_even_when_the_grid_shows_three_and_never_blame(self):
        words = self.card()
        words = words[words.index("This week in words"):]
        self.assertEqual(len(re.findall(r"<strong>\w+ \d+ \w+ 2026", words)), 7)
        self.assertIn("Wash the sheets: due since 17/11/26.", words)
        for blame in ("missed", "overdue", "late", "behind", "failed"):
            self.assertNotIn(blame, words.lower())

    def test_the_due_lines_are_the_very_ones_things_to_do_has_for_the_same_seven_days(self):
        today = date(2026, 11, 20)
        tasks = checklist.tasks(self.conn, self.registry, "week", today, checklist.week_start(self.conn),
                                until=today + timedelta(days=6))
        wanted = sorted(f"/t/{task.source.info.name}/{task.row['id']}" for task in tasks)
        grid = self.card().split('<details class="week-words"', 1)[0]
        self.assertEqual(sorted(re.findall(r'<a href="(/t/[^"]+)"', grid)), wanted)
        self.assertEqual(len(wanted), 3)

    def test_a_late_job_is_on_today_once_even_on_a_sunday_start_household(self):
        settings.put(self.conn, checklist.WEEK_START_KEY, "sunday")
        html = self.card()
        self.assertEqual(html.count("Wash the sheets"), 2)  # today in the grid, and in the words


class PetFoodStockTests(StockTestCase):
    """Pet food from Stock DESIGN checks 2, 4, 5, 7, 9 and 12, and the double-count traps 2, 5, 6 and 7 (decision 0182)."""

    def setUp(self):
        super().setUp()
        self.item_choice = self.choose()

    def test_turning_it_on_adds_nothing_for_earlier_feedings(self):
        self.records.delete(CHOICES, self.item_choice)
        earlier = self.feed()
        self.choose()
        self.assertEqual((self.outs(), self.left()), ([], 2))
        self.assertIsNone(self.records.get(FEED, earlier)["stock_out"])
        self.records.update(FEED, earlier, {"notes": "A note only"})
        self.assertEqual((self.outs(), self.left()), ([], 2))

    def test_a_changed_day_moves_its_own_stock_out_once_and_a_second_edit_changes_nothing(self):
        entry, _ = self.take()
        self.records.update(FEED, entry, {"given_at": "2026-11-18T07:15"})
        self.records.update(FEED, entry, {"given_at": "2026-11-18T07:15"})
        self.assertEqual((self.outs(), self.left()), ([("used", 0.12, "kg", "2026-11-18")], 1.88))

    def test_a_changed_pet_is_followed_in_the_stock_notes(self):
        entry, _ = self.take()
        self.records.update(FEED, entry, {"pet": self.luna})
        move = self.records.get(FEED, entry)["stock_out"]
        self.assertEqual(self.records.get(MOVES, move)["notes"], "Food put out for Luna (120 g)")
        self.assertEqual((len(self.outs()), self.left()), (1, 1.88))
        self.assertNotIn("from 0.12 kg to 0.12 kg", takes_from.latest_words(self.records, self.info, entry) or "")

    def test_edit_then_delete_then_restore_takes_the_edited_amount_exactly_once(self):
        entry, _ = self.take()
        self.records.update(FEED, entry, {"amount": 200})
        self.records.delete(FEED, entry)
        self.assertEqual((self.outs(), self.left()), ([], 2))
        for _ in range(3):  # however often it goes and comes back, Stock is taken from once, never twice
            self.records.restore(FEED, entry)
            self.assertEqual((self.outs(), self.left()), ([("used", 0.2, "kg", "2026-11-20")], 1.8))
            self.records.delete(FEED, entry)
            self.assertEqual((self.outs(), self.left()), ([], 2))

    def test_after_undo_nothing_is_taken_again_by_an_edit_delete_or_restore(self):
        op = actions.new_operation()
        entry, _ = self.take(op=op)
        takes_from.undo(self.records, self.info, entry, op)
        self.assertEqual(self.left(), 2)
        self.records.update(FEED, entry, {"amount": 50})
        self.records.delete(FEED, entry)
        self.records.restore(FEED, entry)
        self.assertEqual((self.outs(), self.left()), ([], 2))
        again, saved = self.take(op=op)  # the same Save pressed once more still does nothing
        self.assertEqual((again, saved, self.left()), (entry, False, 2))

    def test_a_second_press_after_the_feeding_was_deleted_does_not_bring_it_back(self):
        op = actions.new_operation()
        entry, _ = self.take(op=op)
        self.records.delete(FEED, entry)
        again, saved = self.take(op=op)
        self.assertEqual((again, saved, self.left(), self.outs()), (entry, False, 2, []))

    def test_pressing_the_same_edit_twice_takes_the_difference_once(self):
        entry, _ = self.take()
        client = self.client()
        body = {"pet": self.rex, "given_at": "2026-11-20T07:15", "kind": "bowl", "food": DOG_FOOD, "amount": "150",
                "unit": "g", "then": "done", "_csrf": client.csrf}
        for _ in range(2):
            self.assertEqual(client.post(f"/t/{FEED}/{entry}", data=body, base_url=BASE).status_code, 302)
        self.assertEqual((self.outs(), self.left()), ([("used", 0.15, "kg", "2026-11-20")], 1.85))

    def test_undo_pressed_after_the_feeding_was_deleted_says_so_in_plain_words(self):
        client = self.client()
        form = {"pet": self.rex, "given_at": "2026-11-20T07:15", "kind": "bowl", "food": DOG_FOOD, "amount": "120",
                "unit": "g", "then": "done", "_csrf": client.csrf}
        page = client.post(f"/t/{FEED}/new", data=form, base_url=BASE).get_data(as_text=True)
        start = page.index('name="_stock" value="take:') + len('name="_stock" value="')
        done = client.post(f"/t/{FEED}/new", data=dict(form, _stock=page[start:page.index('"', start)]), base_url=BASE)
        notice = client.get(done.headers["Location"], base_url=BASE).get_data(as_text=True)
        href = re.search(r'action="(/t/[^"]+/stock-undo/[^"]+)"', notice).group(1)
        entry = self.conn.execute(f"SELECT id FROM {FEED}").fetchone()[0]
        client.post(f"/t/{FEED}/{entry}/delete", data={"_csrf": client.csrf}, base_url=BASE)
        reply = client.post(href, data={"_csrf": client.csrf}, base_url=BASE)
        self.assertEqual((reply.status_code, self.left()), (409, 2))
        self.assertIn("That was already put back", reply.get_data(as_text=True))
        self.assertNotIn("Something went wrong", reply.get_data(as_text=True))

    def test_a_unit_that_is_not_the_stated_one_is_refused_in_words_and_takes_nothing(self):
        for unit, amount in (("pouch", 1), ("ml", 100), ("scoop", 2)):
            found = self.plan(unit=unit, amount=amount)
            self.assertEqual(found.state, takes_from.REFUSED, unit)
            self.assertIn(f"this feeding is in {unit}", found.words)
            self.assertIn("counts in kg", found.words)
            self.assertIn("nothing is guessed", found.words)
            self.assertIn("choose the same unit", found.words)
        self.assertEqual(self.plan(unit="lb", amount=1).state, takes_from.READY)  # a standard unit now (0383)
        entry = self.feed(unit="pouch", amount=1)
        self.assertEqual((self.left(), self.records.get(FEED, entry)["stock_out"]), (2, None))

    def test_a_day_with_no_stock_and_an_amount_that_is_more_than_is_left_are_said_and_save_without_taking(self):
        none_yet = self.plan(given_at="2026-11-05T08:00")
        self.assertEqual(none_yet.state, takes_from.REFUSED)
        self.assertIn("no batch of Example dry dog food had stock on 05/11/26", none_yet.words)
        too_much = self.plan(amount=5000)
        self.assertIn("5 kg is more than Stock says is left of Example dry dog food. Count it in Stock first.", too_much.words)
        empty = self.records.create(ITEMS, {"name": "Example cat kibble", "category": "pet", "unit": "kg"})
        self.choose("Example cat kibble", empty)
        self.assertIn("none of Example cat kibble is recorded in Stock yet", self.plan(food="Example cat kibble").words)
        client = self.client()  # the feeding itself is still saved, with nothing taken
        form = {"pet": self.rex, "given_at": "2026-11-20T07:15", "kind": "bowl", "food": DOG_FOOD, "amount": "5000",
                "unit": "g", "then": "done", "_csrf": client.csrf}
        asked = client.post(f"/t/{FEED}/new", data=form, base_url=BASE).get_data(as_text=True)
        self.assertNotIn('value="take:', asked)
        start = asked.index('name="_stock" value="skip:') + len('name="_stock" value="')
        client.post(f"/t/{FEED}/new", data=dict(form, _stock=asked[start:asked.index('"', start)]), base_url=BASE)
        self.assertEqual((self.records.count(FEED), self.left()), (1, 2))

    def test_the_next_use_comes_from_the_batch_with_the_earliest_use_by_and_a_stocktake_leaves_the_feedings(self):
        bag = self.records.create(ITEMS, {"name": "Example batches", "category": "pet", "unit": "kg"})
        for expires in ("2027-06-01", "2027-01-01"):
            self.records.create(MOVES, {"item": bag, "reason": "bought", "amount": 1, "happened_on": "2026-11-10",
                                        "expires": expires})
        self.choose("Example batches", bag)
        entry, _ = self.take(food="Example batches", amount=500)
        lots = [tuple(r) for r in self.conn.execute("SELECT quantity, expires FROM stock__lots WHERE item = ? ORDER BY id", (bag,))]
        self.assertEqual(lots, [(1.0, "2027-06-01"), (0.5, "2027-01-01")])
        lot = self.conn.execute("SELECT id FROM stock__lots WHERE item = ? ORDER BY id DESC", (bag,)).fetchone()[0]
        self.records.create(MOVES, {"item": bag, "lot": lot, "reason": "counted_less", "amount": 0.1,
                                    "happened_on": "2026-11-21"})
        self.assertEqual(self.outs(bag), [("used", 0.5, "kg", "2026-11-20")])  # the stocktake adds its own line only
        self.assertIsNotNone(self.records.get(FEED, entry)["stock_out"])

    def test_removing_a_foods_choice_keeps_its_earlier_stock_out_and_a_new_feeding_takes_nothing(self):
        self.take()
        self.records.delete(CHOICES, self.item_choice)
        self.assertEqual((self.outs(), self.left()), ([("used", 0.12, "kg", "2026-11-20")], 1.88))
        after = self.feed(amount=50)
        self.assertEqual((self.records.get(FEED, after)["stock_out"], self.left()), (None, 1.88))

    def test_a_manual_stock_out_of_a_linked_item_is_not_asked_about_yet(self):
        self.take()
        self.records.create(MOVES, {"item": self.bag, "reason": "used", "amount": 0.3, "happened_on": "2026-11-20"})
        self.assertEqual(self.left(), 1.58)  # Lane B's trap 1 and 9 questions are not built: 0182 question 3


class PetFoodNeverTakesTests(StockTestCase):
    """Pet food from Stock DESIGN checks 7, 8 and 10 and traps 2 and 3: Bring in and helpers never take stock; no page says eaten."""

    def setUp(self):
        super().setUp()
        self.choose()

    def fields(self, page: str) -> dict:
        """The hidden fields and chosen options of a Bring in page, as a browser would send them back."""
        found = {k: unescape(v) for k, v in re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', page)}
        found.pop("_csrf", None)
        for name in re.findall(r'<select id="((?:match|pick)_\w+)"', page):
            block = re.search(rf'<select id="{name}".*?</select>', page, re.S).group(0)
            chosen = re.search(r'<option value="([\w@]*)" selected', block)
            found[name] = chosen.group(1) if chosen else ""
        return found

    def test_a_helpers_feeding_accepted_on_review_takes_nothing_off_stock_and_review_does_not_say_otherwise(self):
        helper, _key = self.helper()
        self.suggest(helper, {})
        client = self.client()
        proposal = self.conn.execute("SELECT id FROM core__proposals").fetchone()[0]
        review = plain(self.page("/review", client))
        self.assertIn("Rex", review)
        self.assertNotRegex(review, r"(?i)taken? .* off .*stock|accepting takes")
        client.post(f"/review/{proposal}/accept", data={"_csrf": client.csrf}, base_url=BASE)
        entry = self.conn.execute(f"SELECT id FROM {FEED}").fetchone()[0]  # accepted: the feeding is recorded
        self.assertEqual((self.outs(), self.left()), ([], 2))  # and nothing is taken (0182 question 2)
        self.assertIsNone(self.records.get(FEED, entry)["stock_out"])

    def test_bringing_in_earlier_feedings_never_takes_from_stock(self):
        client = self.client()
        text = "Pet,When,Food,Amount,Unit\nRex,2026-11-12 07:30,Example dry dog food,120,g\n"
        sent = client.post(f"/bring-in/{FEED}/read", base_url=BASE, content_type="multipart/form-data",
                           data={"_csrf": client.csrf, "shown": "1", "file": (io.BytesIO(text.encode("utf-8")), "old.csv")})
        checked = client.post(f"/bring-in/{FEED}/check", base_url=BASE,
                              data=dict(self.fields(sent.get_data(as_text=True)), _csrf=client.csrf))
        page = checked.get_data(as_text=True)
        self.assertIn("1 feeding to bring in", plain(page))
        client.post(f"/bring-in/{FEED}/add", data=dict(self.fields(page), _csrf=client.csrf), base_url=BASE)
        self.assertEqual(self.records.count(FEED), 1)
        self.assertEqual((self.outs(), self.left()), ([], 2))

    def test_no_page_says_a_pet_ate_or_that_food_was_eaten_except_to_say_it_is_not_known(self):
        entry, _ = self.take()
        client = self.client()
        for path in (f"/t/{FEED}/{entry}", f"/t/{ITEMS}/{self.bag}", f"/t/{FEED}/new", f"/t/{FEED}", "/"):
            said = plain(self.page(path, client))
            for allowed in ("not food eaten", "necessarily eaten", "does not say how much your pet ate",
                            "does not say what Rex ate"):
                said = said.replace(allowed, "")
            for word in re.findall(r"\b(?:ate|eaten|consumed|intake)\b", said, re.I):
                self.fail(f"{word!r} appears on {path}: {said[max(said.find(word) - 60, 0):said.find(word) + 60]}")
