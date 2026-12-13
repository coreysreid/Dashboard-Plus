"""Tests for decision 0205: Lane B's Mark done and shopping list drafts as regression checks: a backdated or corrected completion, Undo and every list agree on the day; the shopping list keeps each amount's unit on Review and leaves the rest to Stock."""
import re
from datetime import timedelta
from urllib.parse import urlparse

from test_module_home_care_mark_done import BASE as CARE_BASE, JOBS, WORK, MarkDoneBase
from test_receipt_shopping_0177 import ITEMS, MOVES, ShoppingTestCase
from dashboard.core import actions, calendars, checklist, evidence, proposals, shopping, unit_change, watch


class CompletionDays(MarkDoneBase):
    """Home care Mark done: the matrix asks for backdated correction, Undo and date and history agreement."""

    def undo_path(self, response):
        page = self.text(self.client.get(response.headers["Location"], base_url=CARE_BASE))
        return re.search(r'action="(/t/[^"]+/undo/[^"]+)"', page).group(1)

    def calendar_days(self):
        """Every day the Home care calendar marks done, over this month and last."""
        found = set()
        for back in (0, 40):
            day = self.today - timedelta(days=back)
            month = calendars.month(self.conn, self.registry, self.registry[WORK], day.year, day.month, self.today,
                                    "monday")
            found |= {d.day.isoformat() for week in month.weeks for d in week
                      if d.day and any(m.look == "done" for m in d.marks)}
        return found

    def done_days(self):
        """The days Things to do lists as done for the gutters."""
        return [d.on.isoformat() for d in checklist.done(self.conn, self.registry, self.today - timedelta(days=60),
                                                         self.today) if d.record_id == self.gutters]

    def agree(self, day):
        """Last done, Work done, the calendar and Things to do all say `day`, and nothing says another day."""
        self.assertEqual(self.jobrow()["last_done"], day)
        self.assertEqual([w["done_on"] for w in self.work()], [day])
        self.assertEqual(self.calendar_days(), {day})
        self.assertEqual(self.done_days(), [day])
        self.assertEqual(evidence.check(self.records, self.registry[JOBS], self.jobrow()), {})

    def test_a_backdated_completion_is_dated_its_own_day_everywhere(self):
        _, form = self.open_form()
        self.save(form, done_on=self.shown(self.day(-5)), next_choice="none")
        self.agree(self.day(-5))

    def test_undo_takes_the_day_off_every_list_and_the_same_day_can_be_marked_again(self):
        before = self.jobrow()
        _, form = self.open_form()
        response = self.save(form, done_on=self.shown(self.day(-5)), next_choice="date",
                             next_date=self.shown(self.day(60)))
        self.post(self.undo_path(response), {})
        self.assertEqual((self.jobrow()["last_done"], self.jobrow()["next_due"]),
                         (before["last_done"], before["next_due"]))
        self.assertEqual((self.work(), self.calendar_days(), self.done_days()), ([], set(), []))
        self.assertIn("Clean the gutters", self.due())
        _, form = self.open_form()  # the undone day is free again: no "already recorded" refusal
        self.assertEqual(self.save(form, done_on=self.shown(self.day(-5)), next_choice="none").status_code, 302)
        self.agree(self.day(-5))

    def test_correcting_the_work_done_date_moves_the_day_on_things_to_do_too(self):
        _, form = self.open_form()
        self.save(form, next_choice="none")
        entry = self.work()[0]["id"]
        self.records.update(WORK, entry, {"done_on": self.day(-2)})
        self.assertEqual(self.calendar_days(), {self.day(-2)})
        self.assertEqual(self.done_days(), [self.day(-2)])  # it said today, when no work was recorded today
        # Last done keeps what Mark done saved, and says calmly that no entry backs it (decision 0163).
        self.assertEqual(self.jobrow()["last_done"], self.day(0))
        self.assertIn("last_done", evidence.check(self.records, self.registry[JOBS], self.jobrow()))
        self.assertEqual(self.post(f"/t/{JOBS}/{self.gutters}/undo/{form['operation']}", {}).status_code, 409)

    def test_undo_of_an_earlier_completion_is_refused_once_a_later_one_is_saved(self):
        _, first = self.open_form()
        self.save(first, done_on=self.shown(self.day(-10)), next_choice="none")
        _, second = self.open_form()
        self.save(second, next_choice="none")
        self.assertEqual(self.calendar_days(), {self.day(-10), self.day(0)})
        self.assertEqual(self.post(f"/t/{JOBS}/{self.gutters}/undo/{first['operation']}", {}).status_code, 409)
        self.assertEqual(self.post(f"/t/{JOBS}/{self.gutters}/undo/{second['operation']}", {}).status_code, 302)
        self.agree(self.day(-10))


class ShoppingAgainstTheDraft(ShoppingTestCase):
    """Shopping list draft checks that decision 0177 kept, and the unit relabel it must not allow."""

    def sent(self, *names):
        self.post("/shopping/fill")
        for name in names:
            self.post(f"/shopping/{self.line_id(name)}/tick", picked="1")
        response = self.bring_in()
        return int(urlparse(response.headers["Location"]).fragment.removeprefix("batch-"))

    def test_a_unit_changed_while_waiting_on_review_never_relabels_the_amount(self):
        batch = self.sent("Rice")
        revision = unit_change.revision(self.store, self.registry[ITEMS], self.rice)
        unit_change.apply(self.store, ITEMS, self.rice, "g", "convert", revision, actions.new_operation(),
                          factor="1000")
        self.post(f"/review/batch/{batch}/accept-all")
        self.assertEqual(self.quantity(self.rice), 500)  # never 501.5, as if 1.5 kg were 1.5 g
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {MOVES}").fetchone()[0], 0)
        self.assertIn("the amount was written in kg, but the item is now counted in g. Reject it, and add it again "
                      "in g.",
                      self.conn.execute("SELECT reason FROM core__proposals").fetchone()[0])

    def test_a_unit_typed_over_after_an_import_waited_is_caught_too(self):
        item = self.store.create(ITEMS, {"name": "Flour", "unit": "kg"})  # no stock yet, so the unit can be typed over
        batch = proposals.stage_import(self.conn, "pantry.csv",
                                       [(2, MOVES, {"item": item, "reason": "bought", "amount": 2})])
        self.store.update(ITEMS, item, {"unit": "bags"})
        row = self.conn.execute("SELECT id FROM core__proposals WHERE batch_id = ?", (batch,)).fetchone()[0]
        with self.assertRaises(proposals.PlainError):
            proposals.accept(self.conn, self.registry, row)
        self.assertIn(self.quantity(item), (None, 0))
        self.store.update(ITEMS, item, {"unit": "kg"})  # changed back: the amount means what it said again
        proposals.accept(self.conn, self.registry, row)
        self.assertEqual(self.quantity(item), 2)

    def test_the_actual_amount_comes_home_and_an_item_still_low_stays_on_attention(self):  # checks 7 and 12
        batch = self.sent("Tinned tomatoes")
        self.post(f"/review/batch/{batch}/accept-all")
        self.assertEqual(self.quantity(self.tomatoes), 6)
        self.conn.execute(f"UPDATE {ITEMS} SET minimum = 8 WHERE id = ?", (self.tomatoes,))
        self.post("/shopping/fill")
        self.post(f"/shopping/{self.line_id('Tinned tomatoes')}/amount", amount="1")  # only 1 of the 2 came home
        self.post(f"/shopping/{self.line_id('Tinned tomatoes')}/tick", picked="1")
        response = self.bring_in()
        self.post(f"/review/batch/{int(urlparse(response.headers['Location']).fragment.removeprefix('batch-'))}"
                  f"/accept-all")
        self.assertEqual(self.quantity(self.tomatoes), 7)  # what came home, not what was planned
        self.assertIn("Tinned tomatoes", [i.name for i in watch.running_low(self.conn, self.registry)])
        self.assertEqual(shopping.fill_from_minimums(self.store)[0], ["Tinned tomatoes"])
        self.assertEqual(self.on_list()["Tinned tomatoes"].amount, "1")
        self.assertEqual(sorted(self.on_list()), ["Bottled water", "Rice", "Tinned tomatoes"])  # unticked stay

    def test_a_zero_amount_is_refused_and_the_line_keeps_its_amount(self):  # check 15
        self.post("/shopping/fill")
        self.assertEqual(self.post(f"/shopping/{self.line_id('Tinned tomatoes')}/amount", amount="0").status_code,
                         400)
        self.assertEqual(self.on_list()["Tinned tomatoes"].amount, "4")

    def test_water_comes_in_as_litres_and_the_list_never_changes_safe_to_drink(self):  # checks 8 and 16
        flushing = self.store.create(ITEMS, {"name": "Flushing water", "category": "water", "drinking": False,
                                             "unit": "litres", "quantity": 0, "minimum": 10})
        batch = self.sent("Bottled water", "Flushing water")
        self.post(f"/review/batch/{batch}/accept-all")
        self.assertEqual((self.quantity(self.water), self.quantity(flushing)), (12, 10))
        self.assertEqual([self.store.get(ITEMS, i)["drinking"] for i in (self.water, flushing)], [1, 0])
        self.assertEqual({r[0] for r in self.conn.execute(f"SELECT unit FROM {MOVES}")}, {"litres"})
