# 0206. Four shipped drafts as regression checks: My views, helpers, spreadsheet import and restore

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0155, 0159, 0166 and 0187 (My views), 0066 to 0068, 0173 and 0191 (helpers), 0080, 0094 and 0180
  (spreadsheet import), 0078, 0079 and 0186 (export and restore)

## In plain words
Lane B wrote "acceptance checks" for four features before they were built. All four have shipped since, so we went
through every check, found the test that proves it or wrote one, and fixed what was really wrong. Two things were
fixed. Changing a panel of a private view no longer shows whose medicine or visits it is about: the choice is kept
but not named, the same way the view's own name is kept out of sight (0159). And a spreadsheet import now holds
back a name that appears twice in the same file, or that is already waiting on Review from an earlier import,
exactly as it already held back a name that was in the list: you tick "Add anyway" if you meant it. Restore was not
changed. Where a draft and a later decision disagree, the decision stands and the table says so. The rest needs
User 1 and is listed at the end.

## What we chose
1. **A private panel is changed without naming its record.** On Change panel, for a private list's table with a
   filter on a record (such as "Given to is …") or a private display about one person (the dose calendar or bars),
   the saved choice is shown as "Keep this panel's filter (not named here, because this list is private)" or "Keep
   the one this panel is about (not named here, because this view is private)", and is selected. Saving with it
   keeps the saved filter or record exactly, with its permanent ID. Choosing another one works as before. "Keep" means
   nothing on a new panel or a public list, and is refused there. Public panels are changed by name as before.
   (`web/my_views_pages.py`: `KEPT`, `_kept`, `_choice`, `save_panel`.)
2. **Import: a name used twice is held back.** The same-name check of 0094 (case and spaces ignored, the same
   parent for places) now also finds a name on an earlier ready row of the same file ("Already in this file on row
   2: Flour — adding this makes a second one.") and a name of the same list waiting on Review from an earlier import
   or a helper ("Already waiting on Review: Sugar — adding this makes a second one."). Such rows are not sent unless
   "Add anyway" is ticked, as before. The heading over these rows is now "Names already used". The waiting names are
   read only by the import's check, never by Review. (`core/csv_import.py`: `SameName.repeat`, `_waiting`.)
3. **Two new test files**, `tests/test_drafts_views_helpers_0206.py` and `tests/test_drafts_import_restore_0206.py`,
   for each criterion no earlier test proved. The table below names the proof for every criterion.

### Every criterion and where it stands

"Tested" names an existing test; "New" is a test in this decision's files (`views` = the views and helpers file,
`import` = the import and restore file). File names drop `tests/` and `.py`.

**My views** (`workbench/drafts/my_views/ACCEPTANCE.md`, SCREENS.md)

| # | Criterion | Status | Proof or decision |
|---|---|---|---|
| 1 | Arranged pet page and a custom page stored apart | New | views `test_a_view_and_an_arranged_record_page_are_stored_apart` |
| 2 | One to three panels; a fourth refused, nothing half-saved | Tested | test_my_views_0155 `test_at_most_three_panels_and_no_repeats` |
| 3 | Move, widen, hide, show, reset cards without scripts | Differs on purpose (0155) | Panels move earlier, later and are removed (tested in `test_create_add_a_chart_and_a_table_change_and_undo`); width, hide and reset of a view's panels are 0155's "later stages". Home cards: test_arrange_home_0153 |
| 4 | A fixed date range stays fixed; a relative one moves | Differs on purpose (0155) | No typed or fixed dates; only fixed day counts and declared periods that move with the household's day (`test_last_month_is_the_month_before_the_households_today`, `test_table_columns_filter_and_sort`) |
| 5 | Correct, delete, Undo a weight: the view agrees at once | New | views `test_a_corrected_deleted_and_restored_weigh_in_changes_the_view_at_once` |
| 6 | Part off then on; deleted or same-name subject never rebound | Tested and new | 0155 `test_a_switched_off_module_explains_itself_and_keeps_the_view`, `test_a_deleted_subject_explains_itself_and_never_shows_another_record`, `test_a_record_with_the_same_number_but_another_permanent_id_is_not_used`; new `test_a_part_switched_off_and_on_shows_the_same_record_again` |
| 7 | Older or unknown saved layout never guessed at | Tested | 0155 `test_a_view_saved_by_a_newer_program_is_not_guessed_at`, `test_a_column_or_choice_no_longer_declared_explains_itself`, `test_a_removed_declaration_is_not_a_switched_off_one` |
| 8 | 320px one column, no sideways scroll; wide uses the width | Tested | `tools/browser_check.py` (builds and opens a view at 320px; width sweep); 0201 accessibility sweep |
| 9 | Table: one list, chosen columns, one filter, one sort, checked each time | Tested | 0155 `test_table_columns_filter_and_sort`, `test_a_column_or_choice_no_longer_declared_explains_itself` |
| 10 | Arbitrary column, SQL, second filter, huge page size, wrong filter type refused | Tested and new | 0155 `test_only_offered_choices_are_kept`; new `test_a_private_or_unsafe_filter_or_sort_is_refused_and_nothing_is_saved` |
| 11 | No filter or sort on a private column, before or after Show | Tested and new | 0155 `test_a_private_column_is_a_show_button_and_never_in_the_page`; new test above (also: no link into a private list is ever a filter) |
| 12 | A private view names nothing on any surface, builder included | **Fixed** | Change panel named the filtered person or the subject. New `test_changing_a_private_table_never_names_the_record_its_filter_picks`, `test_changing_a_private_display_never_names_who_it_is_about`; earlier: 0155/0159 `test_private_view_uses_neutral_saved_title_on_every_read_page_and_print`, 0187 `test_a_helper_reads_no_view_its_name_or_its_amounts` |
| 13 | Show only by a checked POST; reload, address, bad token closed | Tested and new | 0155 `test_a_private_list_shows_a_count_until_a_pressed_show_never_cached_never_printed`, `test_forms_need_the_session_token`; new `test_show_only_by_a_pressed_button_with_the_session_check` |
| 14 | Public print has source and table; private print closed | Tested; part differs (0155) | 0155 test above (print style), 0166 `test_print_keeps_public_rows_and_the_panel_with_running_costs`. "Print these details" is 0155's later stage |
| 15 | A layout never travels with its records | New | views `test_a_view_never_travels_in_the_export_or_the_change_log` |
| 16 | Unknown not zero, empty not missed, units apart | Tested | Drawn by each source's own code: test_bar_charts, test_compare_food_weight_0151, 0166 `test_an_empty_period_says_so`, 0187 costs by month |
| 17 | No title or caption keeps an ID or account number | Tested; differs (0155) | The view's name is the one typed text and goes through 0141: `test_the_name_goes_through_the_fraud_guard_and_is_never_echoed`. Helpers and import cannot write a view (0187 helper test; import lists only declared lists) |
| 18 | Edit, remove from Home, delete and Undo change no record | Tested | 0155 `test_delete_and_undo_and_records_are_untouched`, `test_a_pinned_view_is_an_arrangeable_home_card_keyed_by_its_number` |
| S | SCREENS: an opaque random page ID in the address | Differs on purpose (0155) | The address uses the view's number; its key is random. Neither carries a name |

**Helpers** (`workbench/drafts/helpers/ACCEPTANCE.md`, REVIEW_WORDS.md)

| # | Criterion | Status | Proof or decision |
|---|---|---|---|
| 1 | Narrow grant; turned-off key fails; queue and history kept | Tested and new; part a question | test_helper_keys `test_turning_off_stops_the_key_and_keeps_the_history`, test_helper_review `test_turning_off_access_works_at_once_and_keeps_the_history`; new `test_a_turned_off_helpers_suggestions_still_wait_for_a_person_and_its_key_reads_nothing`. A grant narrower than a part is 0191's open question |
| 2 | Private fields never read or written without a grant | Tested | test_helper_api `test_a_record_never_includes_private_details_or_bookkeeping`, `test_a_private_detail_is_refused_without_repeating_it`; a private grant is 0191's open question |
| 3 | 51 rows or the 201st of a day refused | Tested | test_helper_proposals `test_fifty_one_entries_in_a_call_are_refused`, `test_the_two_hundred_and_first_suggestion_of_a_day_is_refused_without_a_partial_batch` |
| 4 | Same request key returns the first answer | Tested and new | `test_a_retry_with_the_same_key_and_body_returns_the_first_answer`; new `test_a_rejected_row_stays_rejected_on_a_retry_and_nothing_is_added_twice`; repeat receipts: test_receipt_review |
| 5 | "If you accept, it will say 6 tins"; batch accept skips rows needing a choice | Partly; a question | Accept all skips and explains rows that cannot be added (`test_accept_all_with_one_stale_row_adds_the_rest_and_explains_the_one`). The projected new amount is not shown: question below |
| 6 | Reject one, reject all; nothing changes; no reappearing | Tested and new | test_helper_review `test_rejecting_adds_nothing`, `test_reject_all_for_a_batch`; new retry test above |
| 7 | Change then accept | Question | Not built; listed by 0191 as needing User 1 |
| 8 | A stale proposal is refused, never applied as an old result | Tested | test_helper_proposals `test_a_stale_stock_out_stays_waiting_with_the_reason_and_writes_nothing`; test_helper_change_suggestions `test_a_record_changed_after_sending_offers_nothing_to_apply` |
| 9 | A helper cannot amend or undo | Tested; amend own waiting row is a question | test_helper_api `test_helpers_have_no_way_to_decide_or_change_anything_else`; 0191 open question |
| 10 | Accept 11 of 12; Undo exactly those, conflicts kept | Tested | test_review_undo_0164 (all), test_review_speedups `test_a_ticked_group_is_all_or_nothing` |
| 11 | Each step attributed; no other write route | Tested and new | test_review_speedups `test_a_press_is_in_the_history_with_who_and_when`; new turned-off test checks the record names the helper that suggested it |
| 12 | Loopback only; no outside contact implied | Tested | test_server `test_listens_on_this_computer_only`; 0082 words on every page |
| R | Review words, staged groups | Tested; Inbox and history filters differ | test_grouped_suggestions (staged new item with its Stock in: accept, reject and fail together), test_helper_review words. Inbox and a history page with filters are not built (DESIGN 8 later stage) |

**Spreadsheet import** (`workbench/drafts/csv_import/ACCEPTANCE.md`)

| # | Criterion | Status | Proof or decision |
|---|---|---|---|
| 1 | BOM, CRLF, quoted commas and lines; bad encoding refused | Tested | test_csv_import `test_utf8_with_a_bom_semicolons_and_crlf`, `test_a_broken_quote_is_reported_by_row`, `test_a_file_that_is_not_utf8_is_refused_without_changing_letters` |
| 2 | Map and re-map headers; nothing saved while mapping | Tested | `test_columns_are_matched_by_label_or_key_ignoring_case`, `test_changed_matches_are_checked_again_before_sending` |
| 3 | Choose "set current amounts" or "add as Stock in" | Differs on purpose (0180) | Import only adds new records and says so: `test_unused_columns_are_listed_by_heading_and_the_import_says_it_only_adds` |
| 4 | Household item and catalogue offered first | Differs on purpose (0094) | A name already in the list is held back with Add anyway (`test_a_name_already_in_the_list_is_flagged_and_skipped_unless_added_anyway`); no catalogue matching in import |
| 5 | Full place path; a bare shared name is unclear | Tested | `test_links_by_name_by_place_path_and_unknown_or_unclear_names` |
| 6 | A blank Safe to drink needs an answer | Tested | `test_the_same_checks_as_review_catch_a_missing_answer` |
| 7 | Dates by country; unclear dates asked; a bad date an error | Tested; differs (0180) | 0180 asks once per column, not per row: `test_an_all_ambiguous_column_asks_once_and_sends_nothing_until_answered` and the four tests after it; `test_a_bad_date_is_reported_with_its_row_and_nothing_is_staged` |
| 8 | Two identical rows flagged; blank and zero distinct | **Fixed** | New import `test_a_name_repeated_in_one_file_is_held_back_unless_added_anyway`, `test_the_same_name_under_another_place_is_not_a_repeat`. Units: import adds new items only, so no conversion arises |
| 9 | Counts agree; errors fixed or skipped before import | Tested | `test_the_example_goes_to_review_and_only_accept_adds_it` |
| 10 | All-or-nothing save with one batch ID | Differs on purpose (0080, 0101) | Ready rows wait on Review as one batch; Accept all goes group by group (test_review_speedups) |
| 11 | The same file twice warns; Undo only this import | **Fixed**; Undo tested | New import `test_the_same_file_twice_is_held_back_while_the_first_waits_on_review` (after Accept, 0094's check already caught it); Undo: test_review_undo_0164 |
| 12 | Limit message; file never kept; text is data | Tested | `test_a_file_over_the_limit_is_refused_plainly`, `test_the_file_is_not_written_anywhere`, `test_formula_looking_cells_are_kept_as_plain_text` |

**Restore and export** (`workbench/drafts/restore_export/` ACCEPTANCE.md, NEW_COMPUTER_DRILL.md, MY_COMPUTER_DIED.md)

| # | Criterion | Status | Proof or decision |
|---|---|---|---|
| 1 | Copies newest first with time, kind and both places | Tested | test_restore_copies_0186 `test_newest_first_in_the_households_date_order_with_size_and_check_in_words`; test_restore `test_list_preview_restore_and_undo_after_a_restart` |
| 2 | A disconnected drive's copy is not called usable | Question | Restore is User 1's open question; no change |
| 3 | Preview counts; preview changes nothing | Tested | 0186 `test_counts_in_this_copy_beside_now`, `test_looking_at_copies_never_changes_them` |
| 4 | Damaged or cut copy refused; a good one still offered | Tested and new | test_restore `test_a_damaged_backup_is_refused_and_nothing_changes`, `test_a_damaged_copy_offers_no_restore_button`; new `test_a_damaged_copy_beside_it_offers_no_restore_and_the_good_one_still_does` |
| 5 | Restore into a new folder and choose when to switch | Differs on purpose (0079) | 0079 swaps in place with a checked before-restore copy and Undo |
| 6 | A failed copy changes nothing | Tested | `test_failed_staging_leaves_no_trace`, `test_a_failed_swap_leaves_the_records_in_use` |
| 7, 8 | Switch and Undo, twice | Tested; differs (0079) | `test_undo_puts_back_the_records_from_before_the_restore`; one Undo of the last restore (0079) |
| 9 | Export opens elsewhere, Unicode, line breaks | Tested | test_export (all) |
| 10 | Private details in the export with a warning | Differs on purpose (0078); question | Private details are left out (`test_private_values_are_nowhere_in_the_zip_and_named_by_label_only`). A consented private export is User 1's open question: not built |
| 11 | An incomplete export says so | Tested in part | The export is one zip built in memory from one moment (`test_the_export_is_one_consistent_moment_and_leaves_no_open_transaction`); a partly written folder cannot happen |
| 12 | Empty tables and attachments | Tested; attachments not built | `test_a_table_with_no_records_still_has_its_headings`. There are no attachments yet |
| D | New-computer drill: restore before setup; private details come; helper keys do not; Undo | New | import `test_a_carried_backup_is_restored_before_setup_and_undo_returns_to_the_empty_start`; older copies: test_restore `test_an_older_backup_is_brought_up_to_date_on_a_copy`; newer refused: `test_a_backup_from_a_newer_version_is_refused` |
| D1-D7 | Drill findings: no way in from setup, renamed copy invisible, "Made" is file time, "0 (different)", no backups folder, Mac second-copy folder, settings come too | Questions | Each changes what restore shows or lists: below |

## Questions for User 1
1. **Restore (open question, nothing changed):** should the setup page offer "Moving from another computer?
   Restore a backup instead"; should a renamed backup file (`daily-… (1).db`) be listed; should the copy's time be
   read from inside it rather than the file's time; and should an empty new computer drop the "0 (different)"
   column? Each is in Lane B's drill (findings 1 to 5, 7).
2. **The Mac second copy** goes to a Linux-style hidden folder (`~/.local/share/dashboard-plus/backups`). Moving it to
   Application Support would leave earlier second copies unlisted, so it needs your choice with the restore question.
3. **Review:** show the new amount a Stock suggestion would give ("If you accept, it will say 6 tins"), and add
   "Change then accept"? Both were asked in 0191.
4. **My views:** print a view's private details after a separate confirmation, and arrange a view's panels by width?
   Both are 0155's later stages.
5. **Export:** the private export with explicit consent (already open).

## Why we chose it
- A private view's name was already hidden on the Change page (0159), but the panel's own Change page still said
  "Given to is" the person, which is the very thing the closed view keeps back.
- Two rows called Flour in one file make two Flour items once both are accepted, the problem 0094 already stops when
  Flour is in the list. The same is true of an import sent twice before the first was accepted.
- Tests that name each criterion stop the shipped behaviour drifting from what Lane B and User 1 agreed.

## What else we considered
- **Leaving the filter unselected on a private Change page:** saving would then quietly drop the filter.
- **Showing the record after a Show on the Change page:** a new Show flow for a form; "Keep" is simpler.
- **Warning on Review instead of in the import:** Review already warns once the first copy is accepted; holding the
  repeat back before it is sent matches 0094.
- **Changing restore to match the drill:** User 1 has an open question on restore, so only tests were added.

## What this costs us (the downsides)
- To change a private panel's record or filter to another one, the household picks it from the full list again; the
  page does not say which one is in use.
- An import of a name that a helper has suggested and is still waiting is held back too, which may surprise someone
  who meant both; Add anyway sends it.
- One more query when an import is checked (the names waiting on Review for that list).
- The import heading reads "Names already used" instead of "Already in your list".

## How hard it is to undo
Easy. The Change page part is a few lines in `my_views_pages.py`; the import part is `SameName.repeat` and
`_waiting` in `csv_import.py` and one heading. No stored data changed shape.

## We should revisit this if
- Households say they cannot tell which person a private panel is about when changing it.
- Households import the same names on purpose (several "Spare battery" items) and find Add anyway a nuisance.
