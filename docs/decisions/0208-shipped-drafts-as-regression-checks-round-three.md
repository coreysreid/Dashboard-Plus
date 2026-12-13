# 0208. Four more shipped drafts as regression checks: Week at a glance, Pet food from Stock, the pet weight rule and Money plans

- **Status:** Accepted
- **Date:** 2026-12-13
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0205 and 0206 (the same method), 0179 (Week at a glance), 0182 (Pet food from Stock), 0183 (the weight
  watch), 0154 with 0166 and 0187 (Money plans and costs)

## In plain words
Lane B wrote checks for four features before they were built. All four have shipped, some in a smaller form, so we went
through every check, found the test that proves it or wrote one, and fixed what was really wrong. Three things were
fixed. If a feeding moved to another pet, the Stock out still named the first pet. Pressing **Undo: put it back in
Stock** after the feeding had been deleted showed "Something went wrong" instead of saying it was already put back.
And once you pressed "Stop telling me about this one" on a weight line, correcting or deleting an earlier weigh-in of
the same run brought the line back as if it were new. Money plans and Week at a glance needed no fix. Where a draft and
a later decision disagree, the decision stands and the table says so. Five questions need User 1 and are listed at
the end; none was decided or built here.

## What we chose
1. **Fix 1: a feeding moved to another pet renames its Stock out.** `core/takes_from.py` `follow` now also acts when
   the pet changes, so "Food put out for Rex (120 g)" becomes "...for Luna (120 g)" in the same save. The history line
   "changed what is taken off ... from 0.12 kg to 0.12 kg" is no longer written when only the words changed.
2. **Fix 2: Undo after the feeding was deleted says so.** `takes_from.undo` read the feeding as if it were still there,
   so the page was a 404. It now finds nothing to put back and shows the plain "That was already put back, or the
   feeding changed since. Nothing was changed." (409), with Stock untouched.
3. **Fix 3: a stopped weight line stays stopped through a fixed earlier reading.** `core/weight_watch.py` names a
   crossing by its side, bound and first day. Fixing the date of, or deleting, the first weigh-in of the run moved that
   day and told the household again. A saved name for the same side and bound now still counts while the weigh-in just
   before the run is older than the saved first day (nothing went back inside in between). A real new crossing, after a
   reading back inside, or a changed bound, is still told again.
4. **Two new test files**, `tests/test_week_petfood_drafts_0208.py` (23 tests) and
   `tests/test_weight_money_drafts_0208.py` (18 tests). The three fixes each have a test that fails without it
   (checked by removing the fix).
5. **Nothing built.** No finished-recording mark, notification, quiet hours, rule builder, percent rule, helper change,
   Money paging, fuel units, accounts and consent, and no query ceiling raised.

### Every check, and where it stands

"Tested" names a test that already existed; "New" is a test in this decision's files (`wp` = the Week and Pet food
file, `wm` = the weight and Money file). File names drop `tests/` and `.py`. 0179, 0182, 0183 and 0154 name the
shipped decision.

**Week at a glance** (`workbench/drafts/week_at_a_glance/DESIGN.md`, "Checks" and "Rules"; shipped as 0179)

| # | Check or rule | Status | Proof or decision |
|---|---|---|---|
| 1 | Each day's counts equal Things to do plus the per-pet feeding and private calendars | Differs on purpose (0179, "What else we considered") | The card shows what is due, not done or recorded marks; its lines are the very ones Things to do has for the same seven days: new wp `test_the_due_lines_are_the_very_ones_things_to_do_has_for_the_same_seven_days` |
| 2 | A late routine appears once, on today, as "due since" | Tested and new | test_arrange_week_glance_0179 `test_a_late_date_is_shown_once_on_today_as_due_since`; new wp `test_a_late_job_is_on_today_once_even_on_a_sunday_start_household` |
| 3 | No private name, medicine or amount in the HTML | Tested; differs on purpose (0179 point 4) | `test_a_private_list_is_never_in_the_card_and_the_card_says_so`. No "2 doses recorded" count either: 0179 leaves private lists out entirely, with one sentence |
| 4 | At 320px no wider than the screen; each link has a full name | Tested | `test_the_card_has_a_name_and_wraps_at_phone_width`; every link is the record's own words; the browser check opens Home at that width |
| 5 | Dark mode and print keep every symbol; print opens "This week in words" | Tested; symbols differ on purpose (0179 point 6) | `test_there_is_a_text_version_that_prints_open`; the card is plain words with no symbols to keep |
| 6 | A week starting on Sunday starts the row on Sunday | Tested and new | `test_the_household_week_start_decides_where_next_week_begins`; new wp Sunday-start late job. The card groups "This week" and "Next week" by the week start; the row itself is today and six days (0179 point 2) |
| 7 | Routines only shows only routine marks; nothing dated shows no panel | Tested and new | `test_a_week_with_nothing_leaves_the_card_out`; new wp `test_a_household_with_one_part_switched_off_sees_only_the_rest_and_none_leaves_no_card` |
| 8 | Turning "Show this week on Home" off removes the panel and changes nothing else | Differs on purpose (0179 point 7) | There is no new setting; Arrange Home hides it: `test_it_can_be_moved_widened_hidden_and_shown_like_any_card`, `test_hiding_it_leaves_needs_attention_alone` |
| 9 | The words "missed" and "overdue" never appear | Tested and new | `test_empty_days_are_one_quiet_line_and_never_say_missed`; new wp `test_the_words_list_every_day_even_when_the_grid_shows_three_and_never_blame` |
| 10 | Five kinds of marks show two plus "+3" and all five in words | Differs on purpose (0179 point 5) | A day shows three lines, then "and N more", and the words list all: `test_more_than_three_on_a_day_says_how_many_more_and_the_words_list_all` |
| 11 | Week row starts on the household's first weekday; empty days are quiet | Tested | the week start test above; the "Nothing due" test |
| 12 | Private lists are left out with one sentence | Tested and new | `PRIVATE_NOTE` test; new wp `test_the_private_sentence_is_said_only_while_a_private_list_is_switched_on` |
| 13 | Every line links to its record | Tested and new | `test_each_line_links_to_its_own_record`; new wp `test_every_line_links_to_a_record_that_opens_and_the_words_name_the_same_lines` (a use-by line too) |
| 14 | A moved, corrected or deleted date follows at once | New | wp `test_a_corrected_date_moves_the_line_and_a_deleted_record_takes_it_away` |
| 15 | Empty-week sentence "Nothing recorded or due this week..." | Differs on purpose (0179 point 5) | Each empty day says "Nothing due"; a week with nothing leaves the card out |
| 16 | Each day name links to Things to do's Calendar; a Done and Recorded count | Differs on purpose (0179 "What else we considered") | Each line links to its record and the heading to This week; done things are 0179's open question 2 |

**Pet food from Stock** (`workbench/drafts/pet_food_stock/DESIGN.md`, "Checks" and the double-count traps; shipped as 0182)

| # | Check or rule | Status | Proof or decision |
|---|---|---|---|
| 1 | Off by default; a feeding named like a Stock item takes nothing | Tested | test_food_from_stock_0182 `test_nothing_is_chosen_at_first_and_a_feeding_of_the_same_name_takes_nothing` |
| 2 | Turning it on adds nothing for earlier feedings | New | wp `test_turning_it_on_adds_nothing_for_earlier_feedings` |
| 3 | 120 g on a kg item adds one 0.12 kg "used" on the day, with the note | Tested | `test_a_converted_unit_takes_the_exact_amount_on_the_feedings_day_with_a_note` |
| 4 | Edit, delete and Undo move the Stock out with the feeding; one history line each | Tested and new | `test_editing_the_amount_changes_its_own_stock_out_once`, `test_deleting_the_feeding_puts_it_back_and_restore_takes_it_again`, `test_undo_puts_it_back_once`; new wp: a changed day; a changed pet (fixed); edit then delete then restore takes the edited amount once, three times over; after Undo an edit, delete or restore takes nothing; Undo after delete (fixed) |
| 5 | Pressing Save twice takes nothing the second time | Tested and new | `test_a_second_press_of_the_same_save_does_nothing`, `test_the_same_save_asks_first_and_takes_only_when_pressed`; new wp: the same Save after the feeding was deleted does not bring it back; the same edit sent twice takes the difference once |
| 6 | A pouch (or any other unit) on a kg item takes nothing and says why | Tested and new | `test_a_unit_that_does_not_convert_exactly_is_refused_in_plain_words`; new wp `test_a_unit_that_is_not_the_stated_one_is_refused_in_words_and_takes_nothing` (pouch, ml, lb, scoop). The wording differs from the draft ("Not taken from Stock: this feeding is in scoop and ... counts in kg") |
| 7 | Going below zero or a day with no stock: saved, nothing taken, plain words | Tested and new | `test_a_day_before_any_stock_came_in_is_said_and_nothing_is_taken`; new wp `test_a_day_with_no_stock_and_an_amount_that_is_more_than_is_left_are_said_and_save_without_taking`. Differs in form: the question says so before saving and offers **Save without taking from Stock** (0182) |
| 8 | Bring in earlier feedings never takes from Stock and says so | New; wording differs | wp `test_bringing_in_earlier_feedings_never_takes_from_stock`. The check page does not say "Brought-in feedings are not taken off Stock" (question 1 below) |
| 9 | A helper's feeding accepted on Review shows a Stock line, then takes off like a person's | Differs on purpose (0182 open question 2) | wp `test_a_helpers_feeding_accepted_on_review_takes_nothing_off_stock_and_review_does_not_say_otherwise` records that accepting takes nothing and Review does not mention Stock. Not built: question for User 1 |
| 10 | No page says "eaten" or "ate" of a feeding | New | wp `test_no_page_says_a_pet_ate_or_that_food_was_eaten_except_to_say_it_is_not_known` (the feeding, its form, its list, the Stock item and Home; only "not food eaten" and "does not say how much your pet ate" remain) |
| 11 | The 14-day "about 9 days left" estimate | Differs on purpose (0182 open question 4) | Not built |
| 12 | Turning the link off keeps earlier movements and stops new ones | New; differs in one way | wp `test_removing_a_foods_choice_keeps_its_earlier_stock_out_and_a_new_feeding_takes_nothing`. After the choice is removed, editing an earlier feeding's amount or day still puts its Stock out back (it no longer fits a chosen food). Question for User 1 |
| 13 | A manual "used" Stock out of a linked item asks "Feedings already take this off" (traps 1 and 9) | Differs on purpose (0182 open question 3) | wp `test_a_manual_stock_out_of_a_linked_item_is_not_asked_about_yet` records it. Not built |
| 14 | A possible repeat names Stock (trap 4) | Differs on purpose (0182 downsides) | The repeat question is still asked only on Review |
| 15 | A stocktake after feedings records the difference only (trap 5); the next use takes from the earliest use-by batch (trap 6) | New | wp `test_the_next_use_comes_from_the_batch_with_the_earliest_use_by_and_a_stocktake_leaves_the_feedings` |
| 16 | Feeding the same food to two pets from one scoop; treats | Tested | Each feeding is its own entry with its own Stock out; the units and delete tests cover both |
| 17 | The household's own conversion ("one bag is 2,000 g") | Differs on purpose (0182 open question 1) | Only the same unit, g with kg and ml with litres |
| 18 | The Stock out carries a `serving` link; charts of eating are never offered (trap 10) | Differs on purpose (0182 "What else we considered") | The feeding keeps `stock_out`, filled only by the program: `test_nobody_can_type_or_send_the_link` |
| 19 | A feeding saved and the Stock out are one save | Tested | `test_a_second_press_of_the_same_save_does_nothing`; the take and the feeding are one transaction (0182) |

**The pet weight rule** (`workbench/drafts/rules_alerts/PLAN.md`, "Build order and checks"; shipped narrowly as the 0183 weight watch)

| # | Check or rule | Status | Proof or decision |
|---|---|---|---|
| 1 | A checked rule declaration with a saved choice, history and Undo | Differs on purpose (0183, "What we chose" 1 and 2) | The household's choice is four columns on the pet (history, export and Undo come with the record); the declaration is checked at load: the declaration is checked by `core/modules.py` when Pets loads |
| 2 | Accepted, undeleted rows only; exact kg and lb | Tested and new | `test_only_accepted_weigh_ins_count`, `test_the_conversion_is_exact_at_the_edge`; new wm `test_kg_and_lb_are_compared_exactly_and_a_weigh_in_with_no_unit_is_kg` (100 lb is exactly 45.359237 kg: on the bound is inside, a millionth over is not) |
| 3 | Two readings, "3 with a nearer", equal weight, percent over 25 to 35 days, a zero baseline | Differs on purpose (0183 "What else we considered") | The shipped rule has no pair and no window, only the latest reading against a fixed number; a percent rule is a question for User 1 |
| 4 | A newer reading is never paired with a convenient old one | New | wm `test_a_much_older_reading_is_never_paired_with_the_latest_to_make_a_line`: an old reading outside the bound never makes a line, and its date is never in the sentence |
| 5 | Same-day readings | New; differs in form | wm `test_two_readings_on_one_day_the_one_recorded_last_is_the_one_compared_and_it_is_named`. The draft waits and asks which to use; the shipped rule compares the one recorded last (question for User 1, as wording) |
| 6 | A corrected or deleted reading recalculates; Undo (Restore) of it | New | wm `test_a_corrected_weigh_in_changes_the_line_at_once_and_a_typo_in_the_date_is_followed`, `test_a_deleted_weigh_in_and_its_restore_are_followed`; Undo of Stop: `test_stopping_applies_to_this_episode_only_and_undo_puts_it_back` |
| 7 | One card per episode across reopening and restarts; Stop is for that episode | Tested and new | `test_one_line_for_a_crossing_however_many_weigh_ins_follow`, `test_a_later_weigh_in_inside_clears_it_and_a_new_crossing_is_a_new_episode`; new wm `test_reopening_and_restarting_show_one_line_for_one_crossing`, the Stop tests (fixed) |
| 8 | A corrected supporting value retracts, then restores, without phantom duplicates | New (fixed) | wm `test_a_stopped_line_stays_stopped_when_an_earlier_reading_of_the_same_run_is_corrected_or_deleted`, `test_a_stopped_line_is_not_kept_for_a_new_crossing_that_begins_later` |
| 9 | Module switched off: no card; back on, it returns | New | wm `test_the_part_switched_off_says_nothing_anywhere_and_switched_on_says_it_again` (Needs attention and Home) |
| 10 | Pause, resume and dismiss with distinct words | Differs on purpose (0183 point 9) | One Stop and Undo; there is no rule to pause |
| 11 | Privacy and sync of a private source | Tested | `test_the_line_is_on_needs_attention_and_home_and_is_not_a_private_list`; a helper cannot read the line (0183 point 8) |
| 12 | The card says "recorded", names both dates and units, no cause | Differs on purpose (0183 point 6) | One sentence of numbers; `test_no_line_gives_advice_or_a_conclusion` |
| 13 | A person chooses the percent and window; nothing prefilled | Differs on purpose (0183 point 1) | Nothing is prefilled; no percent or window exists |
| 14 | A missing weigh-in is not blame; insufficient history is quiet | Tested | `test_no_line_without_weigh_ins_or_without_bounds`, `test_nothing_is_said_when_no_weight_is_chosen` |
| 15 | Notification and quiet hours | Differs on purpose (0183 point 9) | Not built |

**Money plans** (`workbench/drafts/money_budgets/PLAN.md`, "Acceptance walks"; shipped as 0154, with 0166 and 0187)

| # | Walk | Status | Proof or decision |
|---|---|---|---|
| 1 | Groups and categories in regional words; rename a category and change country keeps keys; an overlapping parent and child is refused | Tested | test_money_plans `test_a_group_and_its_category_cannot_both_be_planned`, `test_only_money_out_groups_and_categories`; plans keep the category key, not its name |
| 2 | 210.00 out, 20.00 in apart, 190.00 left, one 50.00 move out; a second currency on its own page; Show; 320px; print | Tested | `test_lane_b_worked_example`, `test_one_currency_per_plan_never_converted`, `test_amounts_only_after_a_pressed_show`, `test_each_plan_value_keeps_its_column_name_on_a_phone_and_paper_drops_the_buttons`; new wm `test_an_account_in_another_currency_is_not_in_the_plan_or_its_carry` |
| 3 | Carry 190.00 into a 400.00 plan: 590.00; carry off: 400.00; overspend carries 0.00; end the plan: no later carry; a corrected 90.00 to 100.00 makes June's carry 180.00 | Tested and new | `test_carry_unused_amount_and_recalculate_after_a_correction`, `test_an_overspend_carries_nothing_and_an_ended_plan_stops`; new wm `test_a_corrected_past_entry_recalculates_its_own_month_and_the_next_whichever_way_it_is_corrected` (date to another month, category, direction, delete and restore) |
| 4a | A move is never spending, unsorted or a card payment | Tested and new | `test_lane_b_worked_example`; new wm `test_a_move_between_accounts_is_never_spending_never_unsorted_and_never_a_card_payment` (to savings and to a card, and a deleted move) |
| 4b | A refund-like Money in stays apart and is not taken off | Tested and new | `test_money_in_is_never_taken_off_money_out`; new wm `test_money_in_is_not_taken_off_what_a_month_passes_on` |
| 4c | An entry before the account's starting date is counted in its month, with the balance caveat | Tested and new | `test_an_entry_before_the_starting_date_counts_with_its_caveat`; new wm `test_an_entry_before_the_accounts_starting_date_counts_in_its_month_in_what_carries_and_says_so` (the account's balance is unchanged) |
| 4d | An unsorted payment stays outside plans; a Money out with an income category says "Outside this plan; check its category" | Tested and new | `test_what_is_left_outside_every_plan_is_said`; new wm `test_unsorted_and_income_category_entries_are_said_apart_and_never_counted_as_spending` (on the page) |
| 4e | A card payment typed as Money out is asked about | Differs on purpose (0154 point 5 and downsides) | Only Money in to a card or loan is flagged: "Check whether this payment is a move between your accounts"; a card payment typed as Money out in an everyday group is spending, as typed |
| 5 | A 1,200.00 May registration, 100.00 x 12; no balance, date or paid status invented; the payment counts once | Tested | `test_twelve_shares_with_carry_add_up_and_the_payment_counts_once`, `test_spread_rounds_up_to_the_cent`, `test_the_odd_cent_is_shown` |
| 6a | Delete and restore a transaction recalculates | Tested and new | `test_only_confirmed_undeleted_out_counts_once`; new wm delete and restore in the correction test; new wm `test_a_fuel_entry_counts_once_in_the_plan_and_once_in_the_cars_costs_and_money_in_and_moves_not_at_all` |
| 6b | Archive a used category; change a prior plan | Tested | `test_a_put_away_category_keeps_its_plan_readable`, `test_a_new_amount_from_a_month_keeps_earlier_months` |
| 6c | Mark a month complete, then add a late transaction; a partial member copy | Differs on purpose (0154 "Left for later") | Not built: question for User 1 and "when sharing arrives". Plans stay on this computer: `test_plans_start_only_on_this_computer_and_take_no_helper_suggestions` |
| 7 | 320px and keyboard read the same facts in a table without colour; a private plan never leaks | Tested | the data-label test; `test_amounts_only_after_a_pressed_show`; plans are `travels = "never"` |
| 8 | A vehicle's cost (0166) and its month by month view (0187) count Money out once, like the plan | New | wm `test_a_fuel_entry_counts_once_...`, `test_month_by_month_follows_a_corrected_date_as_the_plan_does`, `test_an_entry_with_no_category_is_in_the_cars_costs_but_outside_every_plan_and_said_so` |

## Questions for User 1
None of these was decided or built.
1. **"Finished recording this month" mark.** Should a month be markable as complete, with a reset when a bank file is
   brought in later, before any page says "under budget" or "all spending"? Today those words are never used (0154).
2. **Carryover and once-a-year costs.** Today carry is per plan and defaults to No; twelve shares only add up on the
   due month with carry on; a payment before the due month carries nothing negative. Is that how a household would
   expect a yearly bill to behave, or should a yearly cost have its own "set aside" shape?
3. **Helper's feeding on Review.** Should accepting a helper's feeding of a linked food offer the same "take from Stock"
   choice, as Lane B's trap 3 wanted? Today it never takes (0182 question 2). Also: should Bring in's check page say
   "Brought-in feedings are not taken off Stock"?
4. **A percent change in weight over about 30 days.** Lane B's 10 per cent over 25 to 35 days needs a way to choose the
   earlier reading and what to do with two readings on one day. Today only a fixed lower and upper number exist (0183).
5. **Wording differences between draft and shipped.** (a) Week at a glance says "Nothing due" and leaves the card out
   when the week is empty, where the draft said "Nothing recorded or due this week. Things to do shows later dates."
   (b) A refused unit says "Not taken from Stock: this feeding is in scoop and Example dry dog food counts in kg ..."
   where the draft said "Not taken from Stock: this food is fed in g." (c) Two weigh-ins on one day: the later one is
   used where the draft asks which to compare. (d) After a food's choice is removed, editing an earlier feeding puts
   its Stock out back; the draft kept earlier movements untouched. (e) The line on a weigh-in is "you chose" (0183
   question 5, still open).

## Why we chose it
- A pet's Stock out named the wrong pet, an Undo ended on an error page, and a stopped line came back after a typo was
  fixed. Each is something a household does within the first month of using the feature.
- Tests that name each check stop the shipped behaviour drifting from what Lane B and User 1 agreed, and the table
  shows which differences were chosen and which are still open.

## What else we considered
- **Keeping a stopped line by the pet and bound alone.** It would also hide a genuine second crossing. Using the
  reading before the run tells the two apart.
- **Making Undo after a delete a 404 by design.** A person pressing an old link sees "Something went wrong"; the
  plain sentence is the same one a second press already gets.
- **Building the draft's missing parts** (the Review line for helpers, the "Feedings already take this off" question,
  the month-complete mark, the percent rule): each is a feature and a question for User 1.

## What this costs us (the downsides)
- A stopped line now also ignores a correction that moves the run's first day, even one the household meant as a new
  start; the line returns on the next crossing back and out.
- The Stock out's words change when the pet changes, even for a household that edited the note by hand to say
  something else (a note changed by hand is left alone).
- Two more test files add about nine seconds to the suite.

## How hard it is to undo
Easy. Fix 1 is one name in the list of changed columns in `follow`; fix 2 is one argument in `undo`; fix 3 is
`_stopped` in `weight_watch.py`. Remove the tests with them. No stored data changed shape.

## We should revisit this if
- A household asks why a line came back after Stop, or why it did not come back after a real new weigh-in.
- Households move a feeding between pets often enough that the history line wants the pet named.
- User 1 answers any of the questions above.
