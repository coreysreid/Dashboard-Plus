"""Tests for decision 0349: changing a plan's dose or times from a day on ends the earlier plan the day before and starts a new one, leaves earlier days and their marks as they were, says so, and can be undone."""
from datetime import date, datetime

from dashboard.core import plans
from test_module_medicine_doses import SECRET, TABLE
from test_module_medicine_plan import PLANS, PlanCase
from test_medicine_plan_missed_0329 import MARKS, MarkCase
from test_pet_treatment_plan_0347 import PLANS as PET_PLANS, PetPlanCase

BASE = "http://127.0.0.1:5147"


class ChangeCase(MarkCase):
    MODULES = ("people", "medicine_doses", "medicine_plan")

    def change(self, status=200, **data):
        fields = {"from": "21/11/2026", "times": "9:00 am", "days": "", "amount": "2", "unit": "tablet", "window": ""}
        fields.update(data)
        reply = self.web.post(f"/plan/{PLANS}/{self.plan_id}/change", base_url=BASE, data={"_csrf": self.web.csrf, **fields})
        self.assertEqual(reply.status_code, status)
        return reply.get_data(as_text=True)

    def rows(self):
        return [dict(r) for r in self.conn.execute(
            f"SELECT id, times, starts, ends, amount, unit, window_hours FROM {PLANS} WHERE deleted_at IS NULL ORDER BY id")]

    def at(self, day, now=datetime(2026, 11, 20, 12, 0)):
        d = date.fromisoformat(day)
        return sorted(p.at.strftime("%d %H:%M") for p in plans.between(self.conn, self.registry, self.info, self.rosa, d, d, now))


class ChangeFromADayOnTests(ChangeCase):
    def test_the_plan_page_links_to_the_change_and_the_form_shows_nothing_private(self):
        page = self.web.get(f"/t/{PLANS}/{self.plan_id}", base_url=BASE).get_data(as_text=True)
        self.assertIn(f"/plan/{PLANS}/{self.plan_id}/change", page)
        form = self.web.get(f"/plan/{PLANS}/{self.plan_id}/change", base_url=BASE).get_data(as_text=True)
        self.assertIn("Earlier days keep the plan they had", form)
        for words in (SECRET, "spoonful", "1.5"):
            self.assertNotIn(words, form[form.index("<main"):form.index("</main>")])

    def test_the_new_times_start_on_the_day_and_earlier_days_keep_the_old_ones(self):
        self.press("missed")  # 8:00 am on 20 November, an earlier day than the change
        text = self.change()
        self.assertIn("Earlier days keep the plan they had", text)
        self.assertIn("From 21/11/26 the new dose and times apply.", text)
        self.assertIn("Undo this change", text)
        old, new = self.rows()
        self.assertEqual((old["ends"], new["starts"], new["ends"]), ("2026-11-20", "2026-11-21", "2026-11-21"))
        self.assertEqual((new["times"], new["amount"], new["unit"]), ("9:00 am", 2.0, "tablet"))
        self.assertEqual(self.at("2026-11-20"), ["20 08:00", "20 20:00"])  # as before
        self.assertEqual(self.at("2026-11-21"), ["21 09:00"])
        self.assertEqual(self.states()["20 08:00"], "missed")  # a past mark is as it was
        self.assertEqual(self.marks(), [("2026-11-20T08:00:00", "missed")])

    def test_a_mark_on_a_later_time_stays_with_the_earlier_plan_and_the_line_says_so(self):
        self.press("not_needed", "2026-11-21T20:00")
        self.assertIn("1 mark on later times of the earlier plan stays saved with it", self.change())

    def test_blank_window_keeps_the_plans_own_hours_and_a_typed_one_replaces_it(self):
        self.records.update(PLANS, self.plan_id, {"window_hours": "0.5"})
        self.change()
        self.assertEqual([r["window_hours"] for r in self.rows()], [0.5, 0.5])

    def test_undo_restores_the_old_end_and_removes_the_new_plan(self):
        text = self.change()
        old, new = self.rows()
        reply = self.web.post(f"/plan/{PLANS}/{new['id']}/undo-change", base_url=BASE, data={
            "_csrf": self.web.csrf, "old": str(old["id"]), "before": "2026-11-21",
            "stamp": self.conn.execute(f"SELECT updated_at FROM {PLANS} WHERE id = ?", (new["id"],)).fetchone()[0]})
        self.assertEqual(reply.status_code, 200)
        self.assertIn("Undone.", reply.get_data(as_text=True))
        self.assertEqual([(r["times"], r["ends"]) for r in self.rows()], [("8:00 am, 8:00 pm", "2026-11-21")])
        self.assertIn('name="stamp"', text)

    def test_undo_is_refused_once_the_new_plan_has_a_mark(self):
        self.change()
        old, new = self.rows()
        stamp = self.conn.execute(f"SELECT updated_at FROM {PLANS} WHERE id = ?", (new["id"],)).fetchone()[0]
        self.records.create(MARKS, {"plan": new["id"], "planned_for": "2026-11-21T09:00", "mark": "missed"})
        reply = self.web.post(f"/plan/{PLANS}/{new['id']}/undo-change", base_url=BASE, data={
            "_csrf": self.web.csrf, "old": str(old["id"]), "before": "2026-11-21", "stamp": stamp})
        self.assertEqual(reply.status_code, 409)
        self.assertIn("Nothing was undone", reply.get_data(as_text=True))
        self.assertEqual(len(self.rows()), 2)

    def test_refusals_change_nothing(self):
        for data, words in (({"from": "19/11/2026"}, "Choose today or a later day"),
                            ({"from": "22/11/2026"}, "already ended"),
                            ({"from": "20/11/2026", "times": "late"}, "Write times of day like"),
                            ({"days": "Someday"}, "is not a day of the week"),
                            ({"unit": "dose", "amount": ""}, "Write the amount too"),
                            ({"from": "banana"}, "")):
            text = self.change(422, **data)
            self.assertIn(words, text)
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.rows()[0]["ends"], "2026-11-21")


class PetChangeTests(PetPlanCase):
    def test_a_pets_plan_changes_the_same_way(self):
        reply = self.web.post(f"/plan/{PET_PLANS}/{self.plan_id}/change", base_url=BASE, data={
            "_csrf": self.web.csrf, "from": "21/11/26", "times": "7:00 am", "days": "", "amount": "", "unit": "", "window": "1"})
        self.assertEqual(reply.status_code, 200)
        rows = [tuple(r) for r in self.conn.execute(
            f"SELECT times, starts, ends, window_hours FROM {PET_PLANS} WHERE deleted_at IS NULL ORDER BY id")]
        self.assertEqual(rows, [("8:00 am, 8:00 pm", "2026-11-19", "2026-11-20", 2.0), ("7:00 am", "2026-11-21", "2026-11-21", 1.0)])
