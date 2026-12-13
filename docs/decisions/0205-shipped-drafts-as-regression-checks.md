# 0205. Four shipped drafts as regression checks: stock batches, stocktake, Mark done, shopping list

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **From:** Lane B's drafts `workbench/drafts/stock_lots/`, `stocktake_corrections/`, `home_care_mark_done/` and
  `shopping_list/`, and their rows in `workbench/integration_ready/drafts/PROMOTION_MATRIX.md`

## In plain words
Four of Lane B's designs have shipped, so their checklists became a test of what shipped. Every check was matched
to a test that already proves it, or a new test was written. Three real mistakes turned up and are fixed:

1. **Stock history could say something was used before it came in.** Moving a Stock in to a later day, deleting it
   or turning it into a Stock out was allowed even when an earlier use had taken from that batch. Now it is refused
   with "stock from this batch was used on 02/10/26, and nothing else in the batch came in by then. Change that Stock
   out's day or batch first." A deleted use can't be brought back to a day before its batch's stock came in either.
2. **A unit changed while shopping waited on Review relabelled the amount.** 1.5 kg of rice on Review became
   1.5 g once the household changed rice to grams. Now the row stays on Review with "the amount was written in kg,
   but the item is now counted in g. Reject it, and add it again in g." The same holds for a typed receipt, a
   helper's suggestion or an imported file.
3. **Things to do kept the wrong day after a Work done entry was corrected.** After Mark done, changing the Work
   done entry's date moved it on the calendar but Things to do still listed the old day. Now both follow the entry.

Where a draft and a later shipped decision disagree, the decision stands and the difference is listed below.
Three things need User 1's answer and were not built.

## What we chose
- **Tests in two new files:** `tests/test_stock_drafts_0205.py` (stock lots and stocktake: dates on five pages
  in four countries, history in order, corrections undone once, units kept with a count and on Review) and
  `tests/test_care_shopping_drafts_0205.py` (Mark done: a backdated completion, Undo and a corrected entry agree on
  Last done, Work done, the calendar and Things to do; shopping: what came home, still low, zero amounts, water and
  the unit on Review). Six of the new tests fail without the fixes.
- **Fix 1** (`core/records.py`): before a Stock in with a batch changes its day, amount, reason or batch, or is
  deleted by itself, the Stock outs on that batch that had stock by their day are noted; after the change, inside
  the same save, each must still have it, or nothing is saved. Restoring a deleted Stock out checks its day as a new
  one would. This uses decision 0160's rule (`dated_by`, an amount typed in counts for any day), so a use that was
  already out of order before stays editable, and deleting the whole item still works.
- **Fix 2** (`core/proposals.py`): on Accept, a waiting row for a list that keeps its unit (Stock in and out) is
  compared with its item's history: if the item's unit changed after the row was put on Review (Change unit, or a
  unit typed over before any stock), and it is not back to the same unit, the row is refused with the reason kept on
  it. Nothing is converted for the household. A unit typed with a new entry is still ignored, as 0163 chose.
- **Fix 3** (`core/checklist.py`): a completion that added an entry (Mark done, Record a check, Record it given) is
  listed on the entry's own date as it is now, read in one query per list.

### Every check, and where it stands

"Already tested" names the test that proves it; "new test" is in one of the two new files; "differs" names the
shipped decision that chose otherwise.

**Stock lots** (`stock_lots/ACCEPTANCE.md`, `SHIPPED_FOLLOWUP.md`, the matrix row)

| Check | Status |
|---|---|
| 1 A stocktake sets the counted amount | Differs on purpose (0070): **Count this batch** on one batch, saved as the difference; no count on the item total. Tested in `test_stocktake_corrections.py` |
| 2 A weekly shop adds a batch; matching batch only by choice | Already tested: `test_stock_in_starts_a_new_batch_and_the_item_adds_them_up`, `test_which_batch_knows_each_batchs_item_and_says_what_blank_does`. The "Added 10 tins…" line differs (0053/0057 wording) |
| 3 Oldest known date first; undated never outranks | Already tested: `test_using_some_takes_from_the_earliest_use_by_first`, `test_an_undated_batch_is_not_used_before_a_dated_one`. One reviewed split across batches differs (0053 asks batch by batch): question 2 |
| 4 Never below zero; never another item's batch | Already tested: `test_using_more_than_the_first_batch_asks_to_go_batch_by_batch`, `test_a_chosen_batch_must_be_the_items_own`, `test_without_scripts_a_batch_of_another_item_is_still_refused`. Words differ |
| 5 Throwing out keeps history | Already tested: `test_throwing_out_an_expired_batch_keeps_its_history_and_stops_the_warning` |
| 6 Needs attention per batch | Already tested: `test_needs_attention_speaks_about_each_batch` ("(in 30 days)" wording, 0053) |
| 7 Running low uses the total | Already tested: `test_running_low_compares_the_total_with_keep_at_least` |
| 8 AU, UK, NZ day first on five pages | Parser already tested (`test_dates.py`); five pages: **new test** `test_every_place_shows_the_use_by_date_the_households_way_and_the_stored_date_never_moves` |
| 9 US month first; country changes only how it shows | Parser already tested; pages and the stored date: same **new test** |
| 10 ISO and two-digit years | Already tested: `test_the_international_order_is_understood_everywhere`, `test_two_digit_years_are_this_century_and_four_digits_still_work` |
| 11 Impossible dates never roll over | Already tested: `test_impossible_dates_are_refused_never_rolled_over`, `test_an_impossible_date_saves_nothing_and_keeps_what_was_typed` |
| 12 Old single-date items become one batch | Already tested: `UpgradeTests.test_existing_items_become_one_batch_each` |
| 13 Water and units | Already tested: `test_only_drinking_water_counts_towards_days_of_water`, `test_water_in_bottles_is_not_counted_as_litres` |
| Matrix: chronology defect (PR #281 review) | 0160's guard already tested in `test_stock_batches.py`; **fixed** for an edited, deleted or changed Stock in and a restored use; **new tests** in `HistoryInOrder` |
| Matrix: unit relabel defect (PR #281 review) | 0163 already tested in `test_stock_unit_history_0163.py`; **fixed** on Review; **new tests** `test_a_count_after_a_unit_change_is_in_the_new_unit_and_older_entries_keep_theirs`, `test_a_unit_changed_while_waiting_on_review_never_relabels_the_amount`, `test_a_unit_typed_over_after_an_import_waited_is_caught_too` |

**Stocktake corrections** (`stocktake_corrections/ACCEPTANCE.md`, `SCREENS.md`)

| Check | Status |
|---|---|
| 1 Exact batch, no item-total count | Already tested: `test_count_this_batch_shows_the_exact_batch` |
| 2 Increase | Already tested: `test_counting_more_saves_the_difference_once`, `test_review_then_save_a_higher_count` |
| 3 Decrease, never Used or Thrown away | Already tested: `test_counting_fewer_takes_away_only_the_difference`, `test_review_a_lower_count_and_dates_the_us_way`. No waste summary exists to leave it out of (0070) |
| 4 No difference saves nothing | Already tested: `test_counting_what_is_recorded_saves_nothing` |
| 5 Zero keeps the batch as history | Already tested: `test_counting_zero_keeps_the_batch_as_history_and_stops_its_warning` |
| 6 Invalid counts change nothing | Already tested: `test_a_count_that_cannot_be_read_changes_nothing`, `test_a_correction_must_name_one_of_the_items_batches`, `test_an_undated_batch_can_be_counted_without_a_date` |
| 7 Out-of-date review; two clicks | Already tested: `test_a_count_reviewed_before_another_change_is_refused`, `test_saving_the_same_count_twice_makes_one_correction` |
| 8 History, never "Bought" | Already tested: `test_history_shows_the_count_before_and_after`. A signed "−2" in the list differs (0070 shows the reason and a positive amount) |
| 9 Undo once, restore once, never below zero | Already tested: `test_deleting_and_restoring_a_correction_applies_it_once`, `test_an_undo_that_would_go_below_zero_is_refused`; **new test** for a second delete and restore |
| 10 Later use; editing changes only the difference | Already tested: `test_later_use_and_editing_the_correction_change_only_by_the_difference` |
| 11 Count day in the household's order; use-by unchanged | Already tested: `test_review_a_lower_count_and_dates_the_us_way`, `test_a_correction_keeps_the_batchs_own_use_by_date`; **new test**: a lower count can't be moved before its batch came in |
| 12 Old direct edits are not turned into corrections | Already tested: `test_a_direct_batch_edit_is_not_turned_into_a_correction` |
| Matrix: no second stocktake model | Kept: nothing new was installed |

**Home care Mark done** (`home_care_mark_done/ACCEPTANCE.md`, `FLOW.md`): checks 1 to 16 are each already tested,
one test per check, `test_1_…` to `test_16_…` in `tests/test_module_home_care_mark_done.py`. The matrix asks
for backdated correction, Undo and date and history agreement: **new tests** in `CompletionDays` (a backdated Done
on is the day everywhere; Undo takes it off every list and frees the day; an earlier Undo is refused after a later
completion), and **fixed**: a corrected Work done date now moves on Things to do too. Last done keeps what Mark done
saved and shows "Not confirmed" (decision 0163): differs on purpose, it never rewrites a job date by itself.

**Shopping list** (`shopping_list/ACCEPTANCE.md`, `FLOW.md`, against decision 0177)

| Check | Status |
|---|---|
| 1 Threshold, no minimum, negatives | Already tested: `test_low_items_are_added_with_the_amount_that_reaches_the_minimum_in_their_own_unit`, `test_nothing_low_says_so`, `test_a_line_in_own_words_is_kept_and_cannot_hold_a_card_number` |
| 2 Fractions, not packs | Already tested: the same first test (1.5 kg) and `test_change_remove_and_put_back` |
| 3 Aisles | Differs (0177: by Stock category; its open question 2) |
| 4 Nothing low; a one-off line | Already tested: `test_nothing_low_says_so`, `test_a_line_in_own_words_is_kept_and_cannot_hold_a_card_number` |
| 5 Edited amount kept beside the new shortfall | Already tested: `test_an_edited_amount_is_kept_and_the_new_shortfall_shown_beside_it` |
| 6 Ticking is planning | Already tested: `test_tick_and_untick_change_only_the_list`. "Could not find it" differs: an unticked line simply stays (0177) |
| 7 Only what came home, the actual amount | Already tested: `test_only_ticked_lines_go_to_review_and_stock_waits_for_accept_then_undo`; actual amount: **new test** `test_the_actual_amount_comes_home_and_an_item_still_low_stays_on_attention` |
| 8 Water in litres once | **New test** `test_water_comes_in_as_litres_and_the_list_never_changes_safe_to_drink`. Bottles to litres differs (0177 question 5) |
| 9 Two dates and places | Differs (0177 downside; its question 3) |
| 10 One trip, saved once | Already tested: `test_a_second_press_sends_nothing_twice`. The trip commit is the Review batch (0177) |
| 11 Undo safely | Already tested: the first BringingIn test and `tests/test_review_undo_0164.py` |
| 12 Still low after a partial shop | **New test** (same as 7) |
| 13 Add to a recorded batch | Differs (0177 question 3) |
| 14 Split and roll back | Differs (0177 question 3) |
| 15 Zero, partial, restart | Zero: **new test** `test_a_zero_amount_is_refused_and_the_line_keeps_its_amount`; partial and restart already tested above |
| 16 Batch effects and Safe to drink | **New test** (same as 8); each accepted Stock in starts its own batch (0177) |
| Unit changed while on Review | **Fixed**; **new test** `test_a_unit_changed_while_waiting_on_review_never_relabels_the_amount` |

## Why we chose it
- The drafts are the clearest written statement of what a household expects, so they make good regression checks.
- Each fix stops a record from saying something untrue (a use before a purchase, 1.5 g for 1.5 kg, a done day with
  no work). Each is small and reuses an existing rule: 0160's "had stock by that day", 0163's saved unit, and the
  entry an action already added.

## What else we considered
- **Re-checking every saved Stock out on any Stock in change**: simpler, but would refuse edits on uses saved out of
  order before 0160 (decision 0160 point 4). Only uses that were in order before are protected.
- **Converting a waiting amount to the new unit**: would guess a conversion, which 0163 rules out.
- **Moving Last done when a Work done date is corrected**: decision 0163 chose to say "Not confirmed" instead.

## What this costs us (the downsides)
- A Stock in edit or delete now reads the batch's other entries; for a batch with many uses this is a few more reads.
- A row put on Review before a unit change must be rejected and added again by hand. Accept reads the item's
  history once per row; fine for a household's Review list.
- Things to do reads one more query per list that has form actions.
- Restoring a deleted use is refused when its batch's stock moved later since; the household adds a new entry.

## How hard it is to undo
Easy. Remove `_outs_with_stock`, `_check_outs_keep_stock` and `_check_restored_out_had_stock` and their calls in
`records.py`, `_check_unit_when_staged` in `proposals.py`, and the dated lookup in `checklist.done`. No data or migration is involved.

## We should revisit this if
- Households ask why a Stock in can't move, when a use was really dated wrong: then offer to fix the use from the
  message.

## Open questions for User 1
1. **Stock dated in the future:** Stock in and out accept a day after today, so a purchase typed for next year
   counts in the amount on hand now, and a use today can't take from it. Mark done and the shopping list refuse a
   future day. Should Stock in and out refuse it too?
2. **Using across two batches in one step:** the stock lots draft (check 3) and Lane B's follow-up ask for one
   reviewed split ("2 from the May batch, 1 from November"). Today a use larger than the first batch is refused
   and recorded batch by batch (0053). Is that enough?
3. **Backdating a count:** Count this batch is always dated today; the date can be changed afterwards on Stock in
   and out. Should the count form ask for the day?
