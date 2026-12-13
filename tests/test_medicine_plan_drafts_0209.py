"""Tests for decision 0209 (part 1): Lane B's medicine plan draft as regression checks: a dose meets one planned time on every page, the two-hour edge, two doses near one time, a daylight-saving day, earlier days kept, closed until Show in the whole page, helpers and imports refused, and no blame words."""
import io
import re
import zipfile
from datetime import date, datetime

from dashboard import __version__
from dashboard.core import export, helpers, plans
from test_module_medicine_doses import BASE, INFO, SECRET, TABLE
from test_module_medicine_plan import CAL, DENIALS, PLANS, PlanCase, body

PEOPLE = "people__people"
TIMES_WORDS = ("8:00 am", "8:00 pm", "Mon, Fri", "spoonful", "1.5 spoon")  # the plan's own words, private until Show


def no_style(text: str) -> str:
    """The whole page, head, attributes and all, without its style sheet (which names every look the program has)."""
    return re.sub(r"<style.*?</style>", "", text, flags=re.S)


def blameless(text: str) -> str:
    text = text.lower()
    for phrase in DENIALS + ("A late task shows once",):  # the app's own reassurances, and Things to do's own help
        text = text.replace(phrase.lower(), "")
    return text


class OneDoseOneTimeTests(PlanCase):
    """Checks 1 to 3: a dose of the same medicine within two hours meets the nearest planned time, and only one."""

    def states(self, first, last, now=datetime(2026, 11, 25, 12, 0)):
        found = plans.between(self.conn, self.registry, self.info, self.rosa, first, last, now)
        return [(p.at.strftime("%d %H:%M"), p.state) for p in found]

    def night_plan(self):
        self.records.update(PLANS, self.plan_id, {"starts": "2026-11-10", "ends": "2026-11-11",
                                                  "times": "10:00 pm, 12:00 am"})
        return self.dose(at="2026-11-10T23:30:00")  # half an hour before midnight, 90 minutes after 10:00 pm

    def test_a_dose_near_midnight_meets_one_time_whichever_page_reads_it(self):
        self.night_plan()
        whole = self.states(date(2026, 11, 10), date(2026, 11, 11))
        self.assertEqual(whole, [("10 00:00", "not_recorded"), ("10 22:00", "not_recorded"),
                                 ("11 00:00", "recorded"), ("11 22:00", "not_recorded")])
        one_day = self.states(date(2026, 11, 10), date(2026, 11, 10)) + self.states(date(2026, 11, 11),
                                                                                   date(2026, 11, 11))
        self.assertEqual(one_day, whole)  # the day page reads each day as the calendar does
        self.assertEqual(sum(1 for _, state in one_day if state == "recorded"), 1)

    def test_the_day_page_and_the_calendar_say_the_same_for_a_dose_near_midnight(self):
        self.night_plan()
        day = self.day("2026-11-10", show=True)
        self.assertRegex(day, r"10:00 pm · Zebra sentinel medicine 41 \(Medication detail #\d+\) · 1\.5 spoonfuls · "
                              r"Not recorded yet")
        self.assertNotIn("recorded at 11:30 pm", day)
        self.assertIn("recorded at 11:30 pm", self.day("2026-11-11", show=True))
        before = self.day("2026-11-10")
        self.assertIn("2 planned times, not recorded yet", before)
        month = self.month()
        self.assertIn("1 dose recorded; 2 planned times, not recorded yet", month)  # 10 Nov, as the day page says

    def test_two_hours_either_side_meets_and_a_minute_more_does_not(self):
        self.records.update(PLANS, self.plan_id, {"starts": "2026-11-12", "ends": "2026-11-13", "times": "8:00 am"})
        self.dose(at="2026-11-12T10:00:00")  # exactly two hours after
        self.dose(at="2026-11-13T10:01:00")  # two hours and a minute after
        self.assertEqual(self.states(date(2026, 11, 12), date(2026, 11, 13)),
                         [("12 08:00", "recorded"), ("13 08:00", "not_recorded")])
        self.dose(at="2026-11-13T06:00:00")  # two hours before
        self.assertEqual(self.states(date(2026, 11, 13), date(2026, 11, 13)), [("13 08:00", "recorded")])
        self.assertEqual(plans.WINDOW_MINUTES, 120)

    def test_two_doses_near_one_time_one_meets_it_and_the_other_is_an_ordinary_dose(self):
        self.records.update(PLANS, self.plan_id, {"starts": "2026-11-14", "ends": "2026-11-14", "times": "8:00 am"})
        self.dose(at="2026-11-14T08:20:00")
        self.dose(at="2026-11-14T08:05:00")  # nearer: this one meets 8:00 am
        found = plans.between(self.conn, self.registry, self.info, self.rosa, date(2026, 11, 14), date(2026, 11, 14),
                              datetime(2026, 11, 20))
        self.assertEqual([(p.state, p.dose_at.strftime("%H:%M")) for p in found], [("recorded", "08:05")])
        shown = self.shown(CAL, subject=str(self.rosa), month="2026-11")
        self.assertEqual(body(shown).count("for the planned 8:00 am"), 1)  # the 8:05 am dose; the 8:20 am is plain
        day = self.day("2026-11-14", show=True)
        self.assertIn("recorded at 8:05 am", day)
        for word in ("extra", "double", "twice", "too many", "repeat"):
            self.assertNotIn(word, blameless(body(day)), word)

    def test_a_deleted_dose_gives_the_time_back_and_its_restore_meets_it_again(self):
        entry = self.dose(at="2026-11-20T08:30:00")
        today = date(2026, 11, 20)
        noon = datetime(2026, 11, 20, 12, 0)
        self.assertEqual(self.states(today, today, noon), [("20 08:00", "recorded"), ("20 20:00", "planned")])
        self.records.delete(TABLE, entry)
        self.assertEqual(self.states(today, today, noon), [("20 08:00", "not_recorded"), ("20 20:00", "planned")])
        self.records.restore(TABLE, entry)
        self.assertEqual(self.states(today, today, noon)[0], ("20 08:00", "recorded"))

    def test_a_dose_of_another_medicine_or_another_person_meets_nothing(self):
        self.dose(med=self.med2, at="2026-11-20T08:00:00")
        self.dose(who=self.sofia, med=self.sofia_med, at="2026-11-20T08:00:00")
        today = date(2026, 11, 20)
        self.assertEqual(self.states(today, today, datetime(2026, 11, 20, 12, 0))[0], ("20 08:00", "not_recorded"))


class DaylightSavingTests(PlanCase):
    """Check 7: the household's own clock (0110), so a planned 8:00 am is 8:00 am on the day the clocks change."""

    def test_on_both_days_the_clocks_change_8_am_stays_8_am_and_a_dose_at_8_05_meets_it(self):
        for start, offset in (("2026-10-04", "+11:00"), ("2026-04-05", "+10:00")):  # Sydney: forward, then back
            self.records.update(PLANS, self.plan_id, {"starts": start, "ends": start, "times": "8:00 am"})
            typed = self.dose(at=f"{start}T08:05:00")  # typed on the form: the household's clock
            day = date.fromisoformat(start)
            (only,) = plans.between(self.conn, self.registry, self.info, self.rosa, day, day, datetime(2026, 12, 1))
            self.assertEqual((only.at.hour, only.at.minute, only.state, only.dose_id), (8, 0, "recorded", typed))
            shown = self.day(start, show=True)
            self.assertRegex(shown, r"8:00 am · Zebra sentinel medicine 41 \(Medication detail #\d+\) · 1\.5 spoonfuls · "
                                    r"recorded at 8:05 am")
            self.records.delete(TABLE, typed)
            sent = self.dose(at=f"{start}T08:05:00{offset}")  # sent with its offset by another device: the same moment
            (only,) = plans.between(self.conn, self.registry, self.info, self.rosa, day, day, datetime(2026, 12, 1))
            self.assertEqual((only.at.hour, only.state, only.dose_id), (8, "recorded", sent))
            self.records.delete(TABLE, sent)
        utc = self.dose(at="2026-10-03T21:05:00Z")  # 8:05 am on 4 October in Sydney, already summer time
        (only,) = plans.between(self.conn, self.registry, self.info, self.rosa, date(2026, 4, 5), date(2026, 4, 5),
                                datetime(2026, 12, 1))
        self.assertEqual(only.state, "not_recorded")  # the April plan is not met by an October dose
        self.records.update(PLANS, self.plan_id, {"starts": "2026-10-04", "ends": "2026-10-04"})
        (only,) = plans.between(self.conn, self.registry, self.info, self.rosa, date(2026, 10, 4), date(2026, 10, 4),
                                datetime(2026, 12, 1))
        self.assertEqual((only.state, only.dose_id), ("recorded", utc))


class EarlierDaysTests(PlanCase):
    """Checks 6 and 10: ending a plan and writing a new one keeps earlier days; editing one in place does not (0184)."""

    def words(self, day):
        return self.day(day, show=True)

    def test_ending_a_plan_and_writing_a_new_one_keeps_the_earlier_days_as_they_were(self):
        self.records.update(PLANS, self.plan_id, {"ends": "2026-11-19"})
        self.records.create(PLANS, {"person": self.rosa, "medication": self.med, "times": "9:00 am",
                                    "starts": "2026-11-20"})
        earlier = self.words("2026-11-19")
        self.assertRegex(earlier, r"8:00 am · Zebra sentinel medicine 41 .*recorded at 8:10 am")
        self.assertRegex(earlier, r"8:00 pm · Zebra sentinel medicine 41 .*Not recorded yet")
        self.assertNotIn("9:00 am", body(earlier))
        later = self.words("2026-11-21")
        self.assertIn("9:00 am", later)
        self.assertNotIn("8:00 pm", body(later))

    def test_a_plan_that_starts_later_adds_nothing_to_earlier_days(self):
        before = [body(self.day(d, show=True)) for d in ("2026-11-18", "2026-11-19", "2026-11-20", "2026-11-23")]
        self.records.create(PLANS, {"person": self.rosa, "medication": self.med2, "times": "7:00 am",
                                    "starts": "2026-11-24"})
        after = [body(self.day(d, show=True)) for d in ("2026-11-18", "2026-11-19", "2026-11-20", "2026-11-23")]
        self.assertEqual(after, before)
        self.assertIn("day=2026-11-24", self.month())

    def test_an_ended_plan_keeps_its_past_marks_and_adds_nothing_after(self):
        self.assertIn("2 planned times, still to come", self.month())  # 21 Nov, the last day
        self.records.update(PLANS, self.plan_id, {"ends": "2026-11-20"})
        text = self.month()
        self.assertIn("1 dose recorded; 1 planned time, not recorded yet", text)  # 19 Nov kept
        self.assertNotIn("day=2026-11-21", text)

    def test_changing_a_plans_times_in_place_changes_earlier_days_too_as_0184_chose(self):
        self.records.update(PLANS, self.plan_id, {"times": "9:00 am"})
        earlier = self.words("2026-11-19")
        self.assertIn("9:00 am", earlier)  # 0184 downsides and open question 4: there are no dated versions of a plan
        self.assertNotIn("8:00 pm · Zebra", earlier)


class WholePagePrivacyTests(PlanCase):
    """Checks 4, 8 and 9: the whole page, not only its main part, before Show; helpers and imports refused."""

    def setUp(self):
        super().setUp()
        self.records.update(PLANS, self.plan_id, {"days": "Mon, Fri, Thu, Sat"})

    def before_show_pages(self):
        rosa = self.rosa
        return [f"{CAL}?subject={rosa}&month=2026-11", f"{CAL}?subject={rosa}&month=2026-11&print=1",
                f"/daily/{TABLE}?subject={rosa}&day=2026-11-20", f"/daily/{TABLE}?subject={rosa}&day=2026-11-19",
                f"/daily/{TABLE}?subject={rosa}&day=2026-11-21&print=1",
                f"/t/{PLANS}", f"/t/{PLANS}/{self.plan_id}", f"/t/{PEOPLE}/{rosa}", f"/timeline/{PEOPLE}/{rosa}",
                f"/t/{INFO}/{self.med}", f"/t/{TABLE}", "/", "/attention", "/to-do", "/to-do/week", "/review",
                "/settings/export"]

    def test_before_show_no_page_holds_the_medicine_a_time_the_days_or_the_amount_anywhere_in_its_html(self):
        self.page(f"/daily/{TABLE}/sheet?subject={self.rosa}", self.web, status=404)  # a private log has no sheet
        for path in self.before_show_pages():
            text = no_style(self.page(path, self.web))
            for words in (SECRET,) + TIMES_WORDS:
                self.assertNotIn(words, text, (path, words))
            title = re.search(r"<title>(.*?)</title>", text, re.S).group(1)
            for words in ("Zebra", "8:00", "spoonful", "Not recorded yet", "planned"):
                self.assertNotIn(words, title, path)

    def test_no_page_export_or_helper_reply_says_missed_late_or_overdue(self):
        helper, key = helpers.issue(self.conn, self.data, "Care helper", "suggest",
                                    ["people", "medicine_doses", "medicine_plan"])
        auth = {"Authorization": f"Bearer {key}"}
        texts = [self.page(p, self.web) for p in self.before_show_pages()]
        texts += [self.shown(CAL, subject=str(self.rosa), month="2026-11"),
                  self.shown(f"/daily/{TABLE}", subject=str(self.rosa), day="2026-11-20"),
                  self.page(f"/t/{PLANS}/new", self.web)]
        texts += [self.web.get(p, base_url=BASE, headers=auth).get_data(as_text=True)
                  for p in ("/api/v1/tables", "/api/v1/guide", "/api/v1/attention", f"/api/v1/tables/{PLANS}/records")]
        with zipfile.ZipFile(io.BytesIO(export.build(self.conn, self.registry, __version__))) as archive:
            texts += [archive.read(n).decode("utf-8", "replace") for n in archive.namelist()]
        for text in texts:
            words = blameless(no_style(text))
            for word in ("missed", "overdue", "skipped"):
                self.assertNotIn(word, words)
            self.assertIsNone(re.search(r"\blate\b", words))

    def test_a_helper_key_gets_nothing_and_import_and_bring_in_refuse_the_plans(self):
        _, key = helpers.issue(self.conn, self.data, "Care helper", "suggest", ["people", "medicine_doses",
                                                                                "medicine_plan"])
        auth = {"Authorization": f"Bearer {key}"}
        self.assertEqual(self.web.get(f"/api/v1/tables/{PLANS}/records/{self.plan_id}", base_url=BASE,
                                      headers=auth).status_code, 404)
        sent = self.web.post("/api/v1/proposals", base_url=BASE, headers=auth, json={
            "request_key": "p9", "why": "From the pack", "entries": [{"table": PLANS, "values": {
                "person": self.rosa, "medication": self.med, "times": "8:00 am", "starts": "2026-11-19"}}]})
        self.assertEqual(sent.status_code, 404)
        self.assertNotIn(SECRET, sent.get_data(as_text=True))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 0)
        choose = self.page("/settings/import", self.web)
        self.assertNotIn(f'value="{PLANS}"', choose)
        self.assertIn("Medicine plans is filled in on its own screens only", choose)
        upload = self.web.post("/settings/import", base_url=BASE, content_type="multipart/form-data", data={
            "_csrf": self.web.csrf, "table": PLANS,
            "file": (io.BytesIO(b"person,times,starts\n1,8:00 am,2026-11-19\n"), "plan.csv")})
        self.assertEqual(upload.status_code, 400)
        self.assertIn("Choose the list to import into.", upload.get_data(as_text=True))
        self.page(f"/bring-in/{PLANS}", self.web, status=404)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {PLANS}").fetchone()[0], 1)

    def test_the_ordinary_export_names_the_plans_as_left_out_and_holds_none_of_their_words(self):
        with zipfile.ZipFile(io.BytesIO(export.build(self.conn, self.registry, __version__))) as archive:
            names = archive.namelist()
            text = "\n".join(archive.read(n).decode("utf-8", "replace") for n in names)
        self.assertFalse([n for n in names if PLANS in n])
        self.assertIn("Medicine plans", text)
        for words in (SECRET, "8:00 am", "Mon, Fri", "spoonful"):
            self.assertNotIn(words, text)


class ScreenReaderTests(PlanCase):
    """Check 11: every planned time is said in words with its time and medicine; the ◇ is only decoration."""

    def test_each_planned_line_says_its_time_and_medicine_in_words_and_the_mark_is_hidden_from_screen_readers(self):
        day = body(self.day("2026-11-20", show=True))
        lines = re.findall(r"<li>(.*?)</li>", day[day.index("data-plan"):], re.S)
        planned = [l for l in lines if "cal-planned" in l]
        self.assertEqual(len(planned), 2)
        for line in planned:
            self.assertIn('aria-hidden="true"', line)
            self.assertRegex(re.sub(r"<[^>]+>", "", line), r"\d:00 [ap]m · Zebra sentinel medicine 41")
        month = self.month()
        self.assertRegex(month, r'class="vh">[^<]*20[^<]*: 1 planned time, not recorded yet; 1 planned time, still to come<')
