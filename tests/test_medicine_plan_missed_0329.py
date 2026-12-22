"""Tests for decision 0329: a planned dose marked Not needed this time or as missed only by a person's press, each with Undo, and a dose window set per plan, two hours to start."""
import io
import zipfile
from datetime import date, datetime

from dashboard import __version__
from dashboard.core import export, helpers, plans, records, sync_sharing
from support import ROOT
from test_module_medicine_doses import BASE, SECRET, TABLE
from test_module_medicine_plan import PLANS, PlanCase, body

MARKS = "medicine_plan__marks"
EIGHT, EVENING = "2026-11-20T08:00", "2026-11-20T20:00"  # the client's clock is 20 November, 12:00
BLAME = ("forgot", "failed", "late", "overdue", "should have", "streak", "skipped")


class MarkCase(PlanCase):
    def press(self, do, at=EIGHT, status=200, **data):
        reply = self.post(self.web, f"/daily/{TABLE}/plan", **{"subject": str(self.rosa), "day": at[:10],
                                                               "plan": str(self.plan_id), "at": at, "do": do, **data})
        self.assertEqual(reply.status_code, status)
        return reply.get_data(as_text=True)

    def marks(self):
        return [(r["planned_for"], r["mark"]) for r in self.conn.execute(
            f"SELECT planned_for, mark FROM {MARKS} WHERE deleted_at IS NULL ORDER BY id")]

    def states(self, first=date(2026, 11, 20), last=None, now=datetime(2026, 11, 20, 12, 0)):
        return {p.at.strftime("%d %H:%M"): p.state for p in plans.between(
            self.conn, self.registry, self.info, self.rosa, first, last or first, now)}


class MarkAndUndoTests(MarkCase):
    def test_mark_as_missed_then_undo(self):
        text = self.press("missed")
        self.assertIn("8:00 am is marked as missed. Undo is beside it.", text)
        self.assertRegex(body(text), r"8:00 am · [^<]*· Marked as missed")
        self.assertEqual(self.marks(), [(f"{EIGHT}:00", "missed")])
        self.assertIn('value="undo"', text)
        text = self.press("undo")
        self.assertIn("Undone. 8:00 am is no longer marked.", text)
        self.assertRegex(body(text), r"8:00 am · [^<]*· Not recorded yet")
        self.assertEqual(self.marks(), [])

    def test_not_needed_this_time_then_undo_even_before_the_time_has_come(self):
        self.assertRegex(body(self.press("not_needed", EVENING)), r"8:00 pm · [^<]*· Not needed this time")
        self.assertEqual(self.states(), {"20 08:00": "not_recorded", "20 20:00": "not_needed"})
        self.press("undo", EVENING)
        self.assertEqual(self.states()["20 20:00"], "planned")

    def test_a_time_still_to_come_cannot_be_marked_missed(self):
        shown = self.day("2026-11-20", show=True)
        self.assertEqual(shown.count('value="missed"'), 1)  # 8:00 am only
        self.assertEqual(shown.count('value="not_needed"'), 2)
        self.assertIn("That time has not come yet. Nothing was changed.", self.press("missed", EVENING, 409))
        self.assertEqual(self.marks(), [])

    def test_pressing_twice_keeps_one_and_the_other_mark_needs_undo_first(self):
        self.press("missed")
        self.press("missed")
        self.assertIn("Press Undo first to change it.", self.press("not_needed", status=409))
        self.assertEqual(self.marks(), [(f"{EIGHT}:00", "missed")])

    def test_a_recorded_dose_comes_first_and_has_nothing_to_mark(self):
        self.assertIn("A dose is recorded near that time", self.press("missed", "2026-11-19T08:00", 409))
        self.press("missed")
        self.dose(at="2026-11-20T09:00:00")  # found the pack after all
        self.assertEqual(self.states()["20 08:00"], "recorded")
        self.assertNotIn("Marked as missed", body(self.day("2026-11-20", show=True)))

    def test_only_this_persons_own_planned_times(self):
        self.press("missed", "2026-11-20T09:15", 409)
        self.press("missed", subject=str(self.sofia), status=409)
        self.press("anything", status=400)
        self.press("missed", at="not a time", status=400)
        with self.assertRaises(records.ValidationError) as caught:
            self.records.create(MARKS, {"plan": self.plan_id, "planned_for": "2026-11-20T09:15", "mark": "missed"})
        self.assertIn("planned_for", caught.exception.problems)
        self.assertEqual(self.marks(), [])

    def test_a_press_needs_the_session_check(self):
        reply = self.web.post(f"/daily/{TABLE}/plan", base_url=BASE, data={"do": "missed"})
        self.assertGreaterEqual(reply.status_code, 400)
        self.assertEqual(self.marks(), [])


class NeverByItselfTests(MarkCase):
    def test_no_page_and_no_passing_of_time_marks_anything(self):
        self.month(show=True)
        self.day("2026-11-20", show=True)
        self.assertEqual(self.marks(), [])
        later = self.states(date(2026, 11, 19), date(2026, 11, 21), now=datetime(2027, 6, 1))
        self.assertEqual(set(later.values()), {"recorded", "not_recorded"})

    def test_only_the_pressed_route_marks(self):
        for path in sorted((ROOT / "src").rglob("*.py")):
            if path.name != "daily_pages.py":
                self.assertNotIn("plans.mark(", path.read_text(encoding="utf-8"), path.name)


class WindowTests(MarkCase):
    def test_two_hours_to_start_and_for_a_plan_with_none(self):
        self.assertEqual(self.records.get(PLANS, self.plan_id)["window_hours"], 2)
        self.dose(at="2026-11-20T10:00:00")
        self.assertEqual(self.states()["20 08:00"], "recorded")
        self.records.update(PLANS, self.plan_id, {"window_hours": ""})  # as a plan written before 0329
        self.assertEqual(self.states()["20 08:00"], "recorded")

    def test_each_plan_has_its_own(self):
        other = self.records.create(PLANS, {"person": self.rosa, "medication": self.med2, "times": "8:30 am",
                                            "starts": "2026-11-20", "window_hours": "3"})
        self.records.update(PLANS, self.plan_id, {"window_hours": "0.5"})
        self.dose(at="2026-11-20T08:31:00")
        self.dose(self.med2, at="2026-11-20T11:30:00")
        self.assertEqual(self.states(), {"20 08:00": "not_recorded", "20 08:30": "recorded", "20 20:00": "planned"})
        self.records.update(PLANS, other, {"window_hours": "2.5"})
        self.assertEqual(self.states()["20 08:30"], "not_recorded")

    def test_still_to_come_lasts_as_long_as_the_window(self):
        self.records.update(PLANS, self.plan_id, {"window_hours": "5"})
        self.assertEqual(self.states()["20 08:00"], "planned")

    def test_the_form_offers_it_filled_in_and_refuses_nonsense(self):
        form = self.page(f"/t/{PLANS}/new", self.web)
        self.assertIn("Hours either side a dose counts", form)
        self.assertRegex(form, r'name="window_hours"[^>]*value="2"|value="2"[^>]*name="window_hours"')
        for wrong in ("0", "13", "-1"):
            self.refused(lambda: self.records.update(PLANS, self.plan_id, {"window_hours": wrong}), "window_hours")


class PrivacyAndWordsTests(MarkCase):
    def test_before_show_only_how_many_are_marked_never_which_way(self):
        self.press("missed")
        self.press("not_needed", EVENING)
        for text in (self.day("2026-11-20"), self.month()):
            self.assertIn("2 planned times, marked", text)
            for words in (SECRET, "Marked as missed", "Not needed this time", 'value="undo"', "8:00 am"):
                self.assertNotIn(words, body(text))
        self.assertIn("Marked as missed", self.month(show=True))
        for path in (f"/t/{MARKS}", "/", "/attention"):
            text = self.page(path, self.web)
            self.assertNotIn(SECRET, text, path)
            self.assertNotIn("8:00 am", body(text), path)

    def test_helpers_the_export_and_other_computers_get_nothing(self):
        self.press("missed")
        helper, key = helpers.issue(self.conn, self.data, "Care helper", "suggest",
                                    ["people", "medicine_doses", "medicine_plan"])
        self.assertNotIn(MARKS, helpers.allowed_registry(self.registry, helper))
        auth = {"Authorization": f"Bearer {key}"}
        self.assertEqual(self.web.get(f"/api/v1/tables/{MARKS}/records", base_url=BASE, headers=auth).status_code, 404)
        self.assertNotIn(MARKS, self.web.get("/api/v1/tables", base_url=BASE, headers=auth).get_data(as_text=True))
        with zipfile.ZipFile(io.BytesIO(export.build(self.conn, self.registry, __version__))) as archive:
            self.assertNotIn(f"{MARKS}.csv", archive.namelist())
            for name in archive.namelist():
                self.assertNotIn(EIGHT.encode(), archive.read(name), name)
        self.assertTrue(sync_sharing.kept_here(sync_sharing.list_default(self.registry[MARKS])))

    def test_the_words_never_blame(self):
        for text in (self.day("2026-11-20", show=True), self.press("missed"), self.press("undo"),
                     self.press("not_needed")):
            said = body(text).lower()
            for word in BLAME:
                self.assertNotRegex(said, rf"\b{word}\b")
        self.assertIn("It never says by itself that a dose was missed", text)
