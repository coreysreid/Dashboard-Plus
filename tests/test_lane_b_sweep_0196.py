"""Tests for decision 0196: Lane B's last open findings fixed (bar count words, timeline marks, earlier-time links, Bring in medicine choices and written dates)."""
import re

from support import ROOT, TempDirTestCase
from test_bring_in_history import DOSE_CSV, DOSES, INFO, BringInTestCase, plain
from dashboard.core import csv_bring_in, csv_import, dates, records, startup
from dashboard.web import bar_pages, timeline_pages

LONG = ("Invented tablet 5 mg each morning with breakfast, kept in the blue box on the top shelf of the hall "
        "cupboard")  # an invented medication detail, longer than 60 characters


class CountWordsTests(TempDirTestCase):
    def test_a_count_of_things_done_says_recorded_as_done(self):
        routine = {"entry": ["time done", "times done"]}
        self.assertEqual(bar_pages._recorded(3, routine), "3 times recorded as done")
        self.assertEqual(bar_pages._recorded(1, {"entry": ["service done", "services done"]}),
                         "1 service recorded as done")
        self.assertEqual(bar_pages._recorded(3, {"entry": ["work done", "work done"]}), "3 work done recorded")
        self.assertEqual(bar_pages._recorded(2, {"entry": ["feeding", "feedings"]}), "2 feedings recorded")

    def test_the_timeline_says_its_marks_only_help_the_eye(self):
        self.assertIn("Each line says what it is; the marks only help the eye.", timeline_pages.CAVEAT)
        template = (ROOT / "src/dashboard/web/templates/_timeline.html").read_text(encoding="utf-8")
        self.assertIn("{{ tl.caveat }}", template)

    def test_the_done_day_explanation_is_plain(self):
        source = (ROOT / "src/dashboard/web/bar_pages.py").read_text(encoding="utf-8")
        self.assertIn("Each bar counts the days something was marked done. Undone presses and days you took off "
                      '"\n                       "the calendar are not counted.', source)
        self.assertNotIn("earlier ones from each one's history", source)


class EarlierTimeLinkTests(TempDirTestCase):
    def test_home_care_and_medical_say_an_earlier_time(self):
        report = startup.prepare(self.tmp / "data", ROOT / "modules")
        registry = records.build_registry(report.loaded)
        jobs = next(a for a in registry["home_care__jobs"].table.actions if a.get("adds"))
        kits = next(a for a in registry["medical__kits"].table.actions if a.get("adds"))
        self.assertIsNone(jobs["adds"]["add_button"])  # the normal add words, with a note beside it (decision 0380)
        self.assertEqual(jobs["adds"]["add_note"], "Does not change the job dates.")
        self.assertEqual(kits["adds"]["add_note"], "Does not change the kit dates.")
        self.assertIn("Add another entry if you need another note.", jobs["messages"]["same_day"])
        self.assertIn("Add another kit check if you need another note.", kits["messages"]["same_day"])
        for name in ("home_care", "medical"):
            text = (ROOT / "modules" / name / "tables.toml").read_text(encoding="utf-8")
            self.assertNotIn("Add an older", text)


class MedicineChoiceTests(BringInTestCase):
    def test_a_long_medicine_shows_its_first_60_characters_and_no_record_number(self):
        first = self.store.create(INFO, {"person": self.rosa, "kind": "medication", "detail": LONG})
        second = self.store.create(INFO, {"person": self.rosa, "kind": "medication", "detail": LONG + " too"})
        text = DOSE_CSV + "15/02/26,9:00 am,Rosa Garcia,Mystery pill,1,tablet,\n"
        _reply, page = self.check(DOSES, text)
        block = re.search(r'<select id="pick_.*?</select>', page, re.S).group(0)
        cut = LONG[:csv_bring_in.CHOICE_LENGTH].rstrip() + "…"
        self.assertIn(f'value="{first}"', block)
        self.assertIn(f'value="{second}"', block)
        self.assertIn(f"{cut} (1 of 2)", plain(block))
        self.assertIn(f"{cut} (2 of 2)", plain(block))
        self.assertNotIn("(#", plain(block))
        self.assertNotIn(LONG, plain(block))
        self.assertIn("Invented eye drops", plain(block))  # a short detail is shown whole, with no number


class WrittenDateTests(TempDirTestCase):
    def test_a_month_name_is_read_whatever_the_households_order(self):
        self.assertEqual(dates.written("15 Aug 2026"), ("2026-08-15", ""))  # needs no household order
        self.assertEqual(dates.written("Tue 4 Nov 2025"), ("2025-11-04", ""))
        self.assertEqual(dates.written("August 15, 2026 7:00 am"), ("2026-08-15", "7:00 am"))
        self.assertIsNone(dates.written("31 Feb 2026"))  # never rolled over
        self.assertIsNone(dates.written("15 Ma 2026"))  # March or May: not guessed
        self.assertIsNone(dates.written("8/11/26"))

    def test_a_date_with_no_year_is_said_so(self):
        for text in ("8/11", "Tue 4 Nov", "4 Nov", "Nov 4"):
            self.assertTrue(dates.has_no_year(text), text)
        for text in ("8/11/26", "15 Aug 2026", "2026-11-08"):
            self.assertFalse(dates.has_no_year(text), text)

    def test_spreadsheet_and_bring_in_paths_use_them(self):
        report = startup.prepare(self.tmp / "data", ROOT / "modules")
        registry = records.build_registry(report.loaded)
        info = registry["stock__lots"]
        column = next(c for c in info.table.columns.values() if c.type == "date")
        self.assertEqual(csv_import.convert(None, None, info, column, "15 Aug 2026", dates.DAY_FIRST), "2026-08-15")
        with self.assertRaises(ValueError) as caught:
            csv_import.convert(None, None, info, column, "8/11", dates.DAY_FIRST)
        self.assertEqual(str(caught.exception), "has no year: “8/11”. Write it like 20/05/27.")
        self.assertEqual(csv_bring_in.parse_when("15 Aug 2026 7:00 am", "", dates.DAY_FIRST), "2026-08-15T07:00")
        self.assertEqual(csv_bring_in.parse_when("Aug 15, 2026", "19:30", dates.MONTH_FIRST), "2026-08-15T19:30")
        for text in ("8/11 7:00 am", "Tue 4 Nov 7:00 am", "4 Nov 7:00"):
            with self.assertRaises(ValueError) as caught:
                csv_bring_in.parse_when(text, "", dates.DAY_FIRST)
            self.assertIn("has no year", str(caught.exception), text)
        with self.assertRaises(ValueError) as caught:
            csv_bring_in.parse_when("soon", "", dates.DAY_FIRST)
        self.assertIn("must be a date and time like", str(caught.exception))


class MoneyPlanPaperTests(TempDirTestCase):
    def test_the_plan_prints_in_paper_type_with_a_smaller_chart_and_no_controls(self):
        page = (ROOT / "src/dashboard/web/templates/ledger_plan.html").read_text(encoding="utf-8")
        rules = page[page.index("@media print {"):page.index("</style>")]
        self.assertIn("header, .plan-tools, .cal-nav { display: none; }", rules)  # decision 0159 kept
        for rule in ("body { font-size: 10pt; line-height: 1.3; }", ".chart-svg { max-width: 20rem; }",
                     "[data-outside], [data-coverage] { break-inside: avoid; }"):
            self.assertIn(rule, rules)
        check = (ROOT / "tools/browser_check.js").read_text(encoding="utf-8")
        self.assertIn("The shown Money plan should print on one ${format} page", check)
