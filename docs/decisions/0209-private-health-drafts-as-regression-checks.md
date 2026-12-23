# 0209. The two private health drafts as regression checks: Medicine plan and Doctor and other visits

- **Status:** Accepted (open question 4, Go back by as a private reminder, was answered and built in 0350)
- **Date:** 2026-12-13
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0205, 0206 and 0208 (the same method), 0184 (Medicine plan), 0181 (Doctor and other visits), 0140 and
  0145 (sharing choices, health lists ask first), 0141 (no fraud-grade details)

## In plain words
Lane B wrote checks for the Medicine plan and for Doctor and other visits before they were built. Both have shipped,
the plan in a smaller form, so we went through every check, found the test that proves it or wrote one, and fixed
what was really wrong. Privacy came first. We read the whole of every page, including its title and hidden labels, before
Show, and found nothing private. We also checked helpers, imports, the export and the sharing question. One thing was
fixed. A dose given late in the evening could count for a planned time on the day page and also for the next morning's
planned time on the calendar, so the two pages disagreed and one dose counted for two planned times. Now every page reads the days
either side, and a dose counts for one planned time wherever you look. Nothing new was built: no Home count, no reminder for
Go back by, no "Not needed this time". Five questions need User 1 and are listed at the end. None was decided here.

## What we chose
1. **Fix: a dose meets one planned time on every page.** `core/plans.py` `between` matched doses to planned times only
   within the days a page asked for. The day page asks for one day and the calendar asks for a month, so a dose at 11:30 pm
   with planned times of 10:00 pm and midnight met 10:00 pm on that day's page and midnight on the calendar (and on the
   next day's page). `between` now also reads two days either side (`AROUND_DAYS`) and then leaves them out, so which time a dose meets never
   depends on the page. It makes the same number of database queries as before.
2. **Two new test files**, `tests/test_medicine_plan_drafts_0209.py` (16 tests) and
   `tests/test_person_visits_drafts_0209.py` (10 tests). The fix has two tests that fail without it (checked before
   the fix was written).
3. **Nothing built.** No Home count, no "Not needed this time", no paused plan, no dated versions of a plan, no
   reminder or closing for Go back by, no missed-dose idea, no advice. Helper powers, private grants, private export,
   restore, consent and accounts are unchanged.

### Every check, and where it stands

"Tested" names a test that already existed; "New" is a test in this decision's files (`mp` = the Medicine plan file,
`pv` = the visits file). `tmp` is `test_module_medicine_plan` and `tpv` is `test_module_person_visits`.

**Medicine plan** (`workbench/drafts/medication_plan/PLAN.md`, "Checks"; shipped as 0184)

| # | Check | Status | Proof or decision |
|---|---|---|---|
| 1 | 8:00 am and 8:00 pm, a dose at 8:10 am: 1 recorded and 1 planned, nothing named before Show | Tested | tmp `test_planned_times_sit_beside_recorded_doses_and_say_not_recorded_yet` |
| 2 | A dose at 10:30 am meets 8:00 am; one at 11:00 am does not | Tested and new; the draft's numbers differ (0184 point 4) | 10:30 am is two and a half hours after 8:00 am, outside the draft's own two hours. Shipped: two hours either side, so 10:00 am meets and 10:01 am does not: new mp `test_two_hours_either_side_meets_and_a_minute_more_does_not`; tmp `test_a_dose_near_a_time_meets_it_and_one_dose_meets_only_one_time` |
| 3 | Two doses near one time: one meets it, the other stays an ordinary dose, never "extra" | New (fixed) | mp `test_two_doses_near_one_time_one_meets_it_and_the_other_is_an_ordinary_dose`, `test_a_dose_near_midnight_meets_one_time_whichever_page_reads_it`, `test_the_day_page_and_the_calendar_say_the_same_for_a_dose_near_midnight`, `test_a_deleted_dose_gives_the_time_back_and_its_restore_meets_it_again`, `test_a_dose_of_another_medicine_or_another_person_meets_nothing` |
| 4 | No page, export, sheet or helper reply says "missed", "late" or "overdue" | Tested and new | tmp `test_no_page_for_this_feature_says_missed_late_overdue_or_skipped`; new mp `test_no_page_export_or_helper_reply_says_missed_late_or_overdue` (whole HTML of every page, after Show too, the export and four helper replies; only the app's own "does not mean anything was missed" is allowed) |
| 5 | "Not needed this time" writes history, adds no dose, and Undo brings "Not recorded yet" back | Not built (0184) | 0184 downsides and open question 3 |
| 6 | Changing a plan's times changes only later days | Differs on purpose (0184 downsides, open question 4) | Editing a plan in place changes earlier days too: mp `test_changing_a_plans_times_in_place_changes_earlier_days_too_as_0184_chose`. The way 0184 gives, an end date and then a new plan, keeps them: new mp `test_ending_a_plan_and_writing_a_new_one_keeps_the_earlier_days_as_they_were`, `test_a_plan_that_starts_later_adds_nothing_to_earlier_days` |
| 7 | On a daylight-saving day 8:00 am is still 8:00 am | New | mp `test_on_both_days_the_clocks_change_8_am_stays_8_am_and_a_dose_at_8_05_meets_it` (Sydney in October and April, a dose typed on the form, one sent with its offset and one in UTC) |
| 8 | Before Show the calendar's HTML has no medicine, planned time or amount | Tested and new | tmp `test_a_plan_is_closed_until_show_wherever_doses_are` (the page's main part); new mp `test_before_show_no_page_holds_the_medicine_a_time_the_days_or_the_amount_anywhere_in_its_html` (the whole HTML and the title of the calendar, the day page, both printed, the plan's own pages, the person's page and timeline, Home, Needs attention, Things to do, Review and Export; a private log has no printed sheet) |
| 9 | A helper key cannot read or suggest plans (404 and refused); Import to Review refuses the table | Tested and new | tmp `test_a_helper_cannot_see_or_suggest_a_plan`, `test_a_spreadsheet_import_is_refused`; new mp `test_a_helper_key_gets_nothing_and_import_and_bring_in_refuse_the_plans` (a record's address is 404, a suggestion is 404, the import page names it as refused and a sent file is 400, Bring in is 404) |
| 10 | A paused or ended plan adds nothing new; past days keep their marks | Tested and new; pause differs on purpose (0184 point 1) | There is no Paused field: Until ends a plan. tmp `test_the_end_date_is_respected_and_the_days_of_the_week_too`; new mp `test_an_ended_plan_keeps_its_past_marks_and_adds_nothing_after` |
| 11 | At 320px the day page's two buttons wrap and are labelled with their time and medicine | Tested and new; the buttons are not built (0184) | The browser check opens the Dose calendar with a plan at 320px (`checkMedicinePlan`); new mp `test_each_planned_line_says_its_time_and_medicine_in_words_and_the_mark_is_hidden_from_screen_readers` (each line says its time and medicine in words, the ◇ is hidden, each calendar day has its counts in a screen-reader label) |
| 12 | The Home count is off by default and names nobody | Not built (0184) | 0184 open question 6 |
| - | The ordinary export leaves plans out | Tested and new | tmp `test_the_ordinary_export_leaves_plans_out`; new mp `test_the_ordinary_export_names_the_plans_as_left_out_and_holds_none_of_their_words` |
| - | Plans stay on this computer until the household answers | Tested | tmp `test_it_stays_on_this_computer_until_the_household_answers` |

**Doctor and other visits** (`workbench/drafts/person_visits/ACCEPTANCE.md` and `NOTES.md`; shipped as 0181)

| # | Check | Status | Proof or decision |
|---|---|---|---|
| 1 | Loads beside People; two example visits, one with a clinician and a later Go back by; the migration makes only the visits table | Tested and new | tpv `test_the_module_loads_as_a_private_health_list_that_needs_people`; new pv `test_the_garcia_example_has_two_visits_and_one_has_a_go_back_by_date`, `test_the_migration_creates_only_the_visits_table_and_a_second_start_keeps_every_row` |
| 2 | Before Show the person's page has a count only; nothing private in text, attributes, links, title or labels | Tested and new | tpv `test_every_page_before_show_holds_none_of_the_private_words`; new pv `test_before_show_no_surface_holds_the_kind_reason_notes_clinician_or_go_back_by` |
| 3 | Show reveals the kind on the timeline and the reason on the visit; a reload closes them | Tested and new | tpv `test_the_person_timeline_says_only_how_many_until_show_then_the_kind_but_never_the_reason`, `test_the_visits_own_words_wait_behind_show_and_reload_closes_them`; new pv `test_after_show_on_the_timeline_only_the_kind_appears_and_other_surfaces_stay_closed` |
| 4 | Home, Needs attention, Things to do, sheets, export and helper search hold nothing, before and after Show | Tested and new | tpv `test_a_helper_cannot_see_or_suggest_visits_even_when_given_the_module`, `test_the_ordinary_export_leaves_visits_out_and_says_so`; new pv the before-Show test (every Things to do page, every sheet, printed pages), `test_a_helper_key_finds_nothing_of_a_visit_anywhere_it_can_read`, `test_a_spreadsheet_import_and_bring_in_refuse_visits` |
| 5 | Add a visit from Person A's page: chosen already, optional fields blank, usable at 320px | Tested | tpv `test_a_persons_page_offers_add_a_visit_and_the_form_has_that_person_chosen`, `test_saving_from_that_form_adds_the_visit_for_that_person_and_goes_back_to_them`; the browser check adds a visit from Rosa's page at 320px |
| 6 | Deleting the person is refused; deleting the clinician clears "Who they saw" | Tested | tpv `test_deleting_a_person_who_has_visits_is_refused_and_a_clinician_just_clears` |
| 7 | Unanswered, nothing travels, including a visit added later | Tested and new | tpv `test_the_list_stays_on_this_computer_until_the_household_answers`; new pv `test_keep_them_here_sends_nothing_now_or_for_a_visit_added_later`. Pairing is not built (0145), so "after pairing starts" is checked on the change log and the first full copy |
| 8 | Keep them here, Share them declined, then confirmed; the page names Visits; Undo asks again | New | pv `test_share_them_asks_first_a_decline_changes_nothing_a_yes_sends_and_undo_asks_again`; the rule for every health list is in test_health_lists_ask_first_0145 |
| 9 | With the list shared and the reason kept here, the record is whole or the choice is refused | Tested | tpv `test_a_record_whose_required_reason_stays_here_travels_with_the_reason_named_as_withheld`, `test_sharing_but_not_the_private_details_keeps_reason_and_notes_here_and_the_record_stays_whole`. The receiving computer is not built (0181 question) |
| 10 | A full card or ID number in Why or Notes is refused in 0141's words; a short reason saves; nothing promises to find every result | New | pv `test_a_full_card_number_or_health_card_number_is_refused_and_an_ordinary_reason_saves` |
| 11 | A past Go back by and a later visit: the date stays, no reminder, no blame, nothing closed | Tested and new | tpv `test_a_follow_up_date_is_saved_as_a_date_and_creates_no_reminder_or_gap`, `test_a_later_visit_changes_nothing_about_an_earlier_follow_up`; new pv `test_a_past_go_back_by_stays_on_its_visit_and_a_later_visit_closes_nothing_and_nothing_blames` (the later visit changed, deleted and restored; Things to do read at its real address) |
| 12 | Loading a second time keeps every row; no People or core table is changed | New | pv `test_the_migration_creates_only_the_visits_table_and_a_second_start_keeps_every_row` |

## Questions for User 1
None of these was decided or built.
1. **Still open from 0184:** a plan for pets' treatments; whether the module should start switched off for a new
   household; whether changing a plan's times should leave earlier days showing the old times (dated versions), or
   "end this plan and write a new one" is enough; and whether to have a "Not needed this time" button with Undo.
2. **Still open from 0181:** when a visit's reason is kept on one computer, should the others show "Reason kept on
   another computer" or not show the visit; should a clinic or doctor in People get a page listing the visits where
   they were seen; and should Visits be shared by default or always asked first.
3. **The Home count for planned doses.** Do you want an optional count on Home ("Medicine plan: 1 planned time not
   recorded yet today"), naming nobody and off by default? Today there is none.
4. **Go back by as a private reminder.** Should it ever remind anyone, for example a private line on Needs attention
   a few days before, with a dismiss that is remembered? Today it is a saved date only, and a later visit never closes it.
5. **The two-hour window.** Should the household choose it, per plan, instead of the fixed two hours either side?
6. **A visit's reason.** Should "Why, in your words" stay required, or become optional?

## Why we chose it
- A planned time is a private health detail, and a page that disagrees with another about whether a dose was given is
  the kind of thing a carer notices and stops trusting. Evening and bedtime doses are common, so it would happen.
- Tests that name each check stop the shipped behaviour drifting from what Lane B and User 1 agreed, and the table
  shows which differences were chosen and which are still open.

## What else we considered
- **Matching each day on its own.** This would be simpler, but a dose near midnight would sometimes meet nothing at all.
  Reading the days around gives the same answer everywhere.
- **Reading the whole plan from its first day.** This always gives one answer, but a page would get slower as the plan gets
  older. Two days either side covers the two-hour window with plenty of margin.
- **Building the draft's missing parts** (the Home count, "Not needed this time", Pause, dated plans, a Go back by
  reminder): each is a feature and a question for User 1.

## What this costs us (the downsides)
- Each page that shows a plan now reads four more days of doses and planned times. It still makes the same number of
  queries, and the speed gate (0207) still passes.
- The matching is still "nearest first" over the days read. A plan with many times a day and many doses could in theory pair
  differently at the far edge of the days read. Two days either side makes this very unlikely.
- Two more test files add about four seconds to the suite.

## How hard it is to undo
Easy. The fix is `AROUND_DAYS` and three lines in `between` in `core/plans.py`; remove the midnight tests with it. No
stored data changed shape.

## We should revisit this if
- A household asks why a dose is shown against a different time than they expected.
- User 1 answers any of the questions above.
