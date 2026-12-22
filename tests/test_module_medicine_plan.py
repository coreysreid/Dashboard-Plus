"""Tests for the medicine plan (decision 0184): planned times beside recorded doses as "Not recorded yet", never missed, closed until Show, optional.

A synthetic plan for Rosa Garcia (8:00 am and 8:00 pm, from 19 to 21 November) is read on the Dose calendar and its day page. The dose on 19 November is
recorded at 8:10 am, so it meets the morning time; every other time is planned or not recorded yet. No page may call a time missed, late or overdue."""
import io
from datetime import date, datetime
import re
import zipfile

from support import ROOT
from dashboard import __version__
from dashboard.core import export, helpers, plans, proposals, records
from test_module_medicine_doses import AMOUNT, BASE, SECRET, TABLE, DoseTestCase

PLANS = "medicine_plan__plans"
CAL = f"/calendar/{TABLE}"
DENIALS = ("It does not mean anything was missed.", "It never says by itself that a dose was missed",  # the app's own reassurance
           "Mark as missed", 'value="missed"')  # the button a person may press (decision 0329)


class PlanCase(DoseTestCase):
    MODULES = ("people", "medicine_doses", "medicine_plan")

    def setUp(self):
        super().setUp()
        self.plan_id = self.records.create(PLANS, {"person": self.rosa, "medication": self.med, "times": "8:00 am, 8:00 pm",
                                                   "starts": "2026-11-19", "ends": "2026-11-21", "amount": "1.5",
                                                   "unit": "spoonful"})
        self.dose(at="2026-11-19T08:10:00")  # meets the 8:00 am time on 19 November
        self.web = self.client()  # 20 November, 12:00 in Sydney

    def shown(self, path, **data):
        reply = self.post(self.web, path, **data)
        self.assertEqual(reply.status_code, 200, path)
        return reply.get_data(as_text=True)

    def month(self, show=False):
        if show:
            return self.shown(CAL, subject=str(self.rosa), month="2026-11")
        return self.page(f"{CAL}?subject={self.rosa}&month=2026-11", self.web)

    def day(self, day, show=False):
        if show:
            return self.shown(f"/daily/{TABLE}", subject=str(self.rosa), day=day)
        return self.page(f"/daily/{TABLE}?subject={self.rosa}&day={day}", self.web)


def body(text):
    """The page's own words, not its style sheet (which names every look and word the program knows)."""
    return text[text.index("<main"):text.index("</main>")]


class PlanOnTheCalendarTests(PlanCase):
    def test_planned_times_sit_beside_recorded_doses_and_say_not_recorded_yet(self):
        text = self.month()
        self.assertIn('class="cal-chip cal-planned"', text)
        self.assertIn("Planned in this person&#39;s medication plan", text)
        self.assertIn("1 dose recorded; 1 planned time, not recorded yet", text)  # 19 Nov: morning met, evening not
        self.assertIn("1 planned time, not recorded yet; 1 planned time, still to come", text)  # 20 Nov: 8 am passed, 8 pm ahead
        self.assertIn("2 planned times, still to come", text)  # 21 Nov
        self.assertIn(f"/daily/{TABLE}?subject={self.rosa}&amp;day=2026-11-21", text)  # a planned-only day has its day page
        shown = self.month(show=True)
        self.assertRegex(shown, r"8:00 pm · Zebra sentinel medicine 41 \(Medication detail #\d+\) · 1\.5 spoonfuls · Not recorded yet")
        self.assertRegex(shown, r"8:00 pm · Zebra sentinel medicine 41 \(Medication detail #\d+\) · 1\.5 spoonfuls · planned")
        self.assertIn("for the planned 8:00 am", shown)  # the dose that met the morning time says so

    def test_the_day_page_lists_planned_times_after_show_and_counts_before(self):
        before = self.day("2026-11-20")
        self.assertIn("1 planned time, not recorded yet", before)
        self.assertIn("1 planned time, still to come", before)
        self.assertIn(plans.EXPLAIN, before)
        for words in (SECRET, "spoonful", "8:00", "1.5"):
            self.assertNotIn(words, body(before))
        self.assertIn("Show details", before)  # a day with only planned times can still be shown
        after = self.day("2026-11-20", show=True)
        self.assertRegex(after, r"8:00 am · Zebra sentinel medicine 41 \(Medication detail #\d+\) · 1\.5 spoonfuls · Not recorded yet")
        self.assertRegex(after, r"8:00 pm · Zebra sentinel medicine 41 \(Medication detail #\d+\) · 1\.5 spoonfuls · planned")
        met = self.day("2026-11-19", show=True)
        self.assertRegex(met, r"8:00 am · Zebra sentinel medicine 41 \(Medication detail #\d+\) · 1\.5 spoonfuls · recorded at 8:10 am")

    def test_the_end_date_is_respected_and_the_days_of_the_week_too(self):
        text = self.month()
        self.assertNotIn(f"day=2026-11-22", text)  # after Until: nothing planned, no day link
        self.records.update(PLANS, self.plan_id, {"ends": "", "days": "Mon, Fri"})  # open ended, Mondays and Fridays
        text = self.month()
        self.assertIn(f"day=2026-11-23", text)  # Monday 23 Nov
        self.assertNotIn(f"day=2026-11-22", text)
        self.assertNotIn(f"day=2026-11-24", text)  # a Tuesday
        self.assertIn(f"day=2026-11-20", text)  # a Friday

    def test_an_unreadable_time_or_day_is_refused_so_a_plan_never_silently_shows_nothing(self):
        for field, value in (("times", "morning"), ("times", "25:00"), ("times", "13 pm"), ("days", "Someday")):
            values = {"person": self.rosa, "medication": self.med, "times": "8:00 am", "starts": "2026-11-19", field: value}
            with self.assertRaises(records.ValidationError) as caught:
                self.records.create(PLANS, values)
            self.assertIn(field, caught.exception.problems)
        self.assertEqual(plans.parse_times("08:00, 8:00 pm, 20:30"), [(8, 0), (20, 0), (20, 30)])
        self.assertEqual(plans.parse_days("Mon, wed and Friday"), {0, 2, 4})
        with self.assertRaises(records.ValidationError):  # Until may not come before From
            self.records.create(PLANS, {"person": self.rosa, "medication": self.med, "times": "8:00 am",
                                        "starts": "2026-11-19", "ends": "2026-11-18"})

    def test_a_dose_near_a_time_meets_it_and_one_dose_meets_only_one_time(self):
        ids = {"person": self.rosa, "medication": self.med, "starts": "2026-11-21"}
        self.records.update(PLANS, self.plan_id, {"starts": "2026-11-01", "ends": "2026-11-18"})  # retire the first plan
        self.records.create(PLANS, {**ids, "times": "8:00 am, 9:00 am"})
        self.dose(at="2026-11-21T10:30:00")  # 2 hours 30 from 8, 1 hour 30 from 9: meets 9:00 only
        day = date(2026, 11, 21)
        found = plans.between(self.conn, self.registry, self.info, self.rosa, day, day, datetime(2026, 11, 22, 12, 0))
        self.assertEqual([p.state for p in found], ["not_recorded", "recorded"])

    def test_no_page_for_this_feature_says_missed_late_overdue_or_skipped(self):
        for text in (self.month(), self.month(show=True), self.day("2026-11-20"), self.day("2026-11-20", show=True),
                     self.day("2026-11-19", show=True), self.page(f"/t/{PLANS}", self.web),
                     self.page(f"/t/{PLANS}/new", self.web)):
            text = body(text)
            for phrase in DENIALS:
                text = text.replace(phrase, "")
            for word in ("missed", "overdue", "skipped", "forgot", "behind", "streak"):
                self.assertNotIn(word, text.lower())
            self.assertIsNone(re.search(r"\blate\b", text.lower()))
        self.assertIn("Not recorded yet", self.day("2026-11-20", show=True))

    def test_a_household_with_no_plan_sees_nothing_new(self):
        self.records.delete(PLANS, self.plan_id)
        for text in (self.month(), self.month(show=True), self.day("2026-11-19"), self.day("2026-11-19", show=True)):
            for words in ("cal-planned", "planned time", "Planned", "Not recorded yet", "Planned times"):
                self.assertNotIn(words, body(text))


class PlanPrivacyTests(PlanCase):
    def test_a_plan_is_closed_until_show_wherever_doses_are(self):
        for path in (f"/t/{PLANS}", f"/t/{PLANS}/{self.plan_id}", f"/t/{PLANS}?show=1", f"/t/{PLANS}/{self.plan_id}?show=1",
                     "/", "/attention", "/to-do", "/settings", "/settings/export", f"/t/people__people/{self.rosa}",
                     f"{CAL}?subject={self.rosa}&month=2026-11&show=1", f"/daily/{TABLE}?subject={self.rosa}&day=2026-11-20&show=1"):
            response = self.web.get(path, base_url=BASE)
            if response.status_code == 404:
                continue
            text = response.get_data(as_text=True)
            text = text[text.index("<main"):text.index("</main>")] if "<main" in text else text
            for words in (SECRET, "spoonful", "8:00 pm", "8:00 am", "Mon, Fri"):
                self.assertNotIn(words, text, f"{path}: {words}")
        listed = self.page(f"/t/{PLANS}", self.web)
        self.assertIn("Private history — press Show to see it.", listed)
        self.page(f"/t/{PLANS}/rows?offset=0", self.web, status=404)
        self.page(f"/t/{PLANS}/suggest?column=times&q=8", self.web, status=404)
        self.assertEqual(self.web.post(f"/t/{PLANS}/show", base_url=BASE).status_code, 400)  # no session check: refused
        self.assertEqual(self.post(self.web, f"/t/{PLANS}/show").status_code, 200)

    def test_it_stays_on_this_computer_until_the_household_answers(self):
        from dashboard.core import sync, sync_sharing
        self.assertTrue(self.info.table.health and self.registry[PLANS].table.health)
        self.assertEqual([c for c in sync.changes(self.conn) if c["table_name"] == PLANS], [])
        self.assertTrue(sync_sharing.kept_here(sync_sharing.list_default(self.registry[PLANS])))

    def test_a_helper_cannot_see_or_suggest_a_plan(self):
        helper, key = helpers.issue(self.conn, self.data, "Care helper", "suggest",
                                    ["people", "medicine_doses", "medicine_plan"])
        self.assertNotIn(PLANS, helpers.allowed_registry(self.registry, helper))
        with self.assertRaises(proposals.ProposalError) as caught:
            proposals.submit(self.conn, self.registry, helper, {"request_key": "p1", "why": "From the pack",
                             "entries": [{"table": PLANS, "values": {"person": self.rosa, "medication": self.med,
                                                                      "times": "8:00 am", "starts": "2026-11-19"}}]})
        self.assertEqual(caught.exception.code, "not_found")
        auth = {"Authorization": f"Bearer {key}"}
        self.assertNotIn(PLANS, self.web.get("/api/v1/tables", base_url=BASE, headers=auth).get_data(as_text=True))
        self.assertEqual(self.web.get(f"/api/v1/tables/{PLANS}/records", base_url=BASE, headers=auth).status_code, 404)
        self.assertNotIn("Medicine plan", self.web.get("/api/v1/guide", base_url=BASE, headers=auth).get_data(as_text=True))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 0)

    def test_the_ordinary_export_leaves_plans_out(self):
        data = export.build(self.conn, self.registry, __version__)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = archive.namelist()
            everything = b"".join(archive.read(n) for n in names).decode("utf-8", "replace")
        self.assertNotIn(f"{PLANS}.csv", names)
        for words in (SECRET, "spoonful", "8:00 pm"):
            self.assertNotIn(words, everything)
        self.assertIn("Medicine plans", everything)  # named as a list left out, with no row in it

    def test_a_spreadsheet_import_is_refused(self):
        from dashboard.core import csv_import
        self.assertIn("filled in on its own screens only", csv_import.why_not_table(self.registry[PLANS]))
