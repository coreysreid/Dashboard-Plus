# 0210. Four more shipped drafts as regression checks: Collections, Home inventory, Grab list and Receipt entry

- **Status:** Accepted
- **Date:** 2026-12-14
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0205, 0206, 0208 and 0209 (the same method), 0174 (Collections), 0175 (Home inventory), 0178 (Grab
  list), 0170 (Bring in a receipt) with 0097, 0105 and 0173 (receipts and helpers on Review), 0140 and 0141 (sharing
  choices, no fraud-grade details)

## In plain words
Lane B wrote checks for Collections, Home inventory, the Grab list and entering a receipt before they were built. All
four have shipped, so we went through every check, found the test that proves it or wrote one, and fixed what was
really wrong. Privacy came first. Before Show we read the whole of every page we could reach from Home, including its
title and hidden parts, and also the printed sheets, the export, helper reads and Home. We looked for every private
amount as typed, with a thousands comma and in cents. Nothing private was found, and no count or order gives away a
private value.

Two things were fixed:
- **A helper's change could put a sold item back to Owned with no way to clear the sale.** A helper may suggest changes
  to records (0173). When it suggested "Still have it?: Owned" for a sold item, Review asked "Do you want to clear them
  or keep them?" but only offered Save as entered (which keeps them) and Reject. Review now offers the same two buttons
  as the edit page: **Clear the sale date and price** and **Keep them saved**. Undo puts back the cleared date and price
  too.
- **A multibuy price such as "2 for $7.00" was read as part of the name.** "Milk 2L 2 for $7.00" became an item called
  "Milk 2 for" and so did not match the household's Milk, and a line that said only "2 FOR $7" became a good called
  "FOR". Now "2 for $7.00" is read as 2 at that price, like "2 @ $3.50", and a line with nothing else on it is shown and
  left out unless the household chooses to send it.

Nothing new was built. Six questions need User 1 and are listed at the end. None was decided here.

## What we chose
1. **Fix: Clear on Review for a "reverted" check.** `core/proposals_change.py` `accept_change` takes the person's
   pressed Clear (`clears`) and blanks that check's columns in the same save, using the edit form's own
   `confirm.apply_clears`. Before saving, it adds the cleared columns' saved values to the suggestion's `before_json`,
   so Undo on Review gives them back. `proposals.accept_counted` and the Review accept route pass `_clear` through.
   `review.html` shows the check's Clear button and uses its own "Keep them saved" words instead of Save as entered.
   It also says "Either way the earlier details stay in the record's history" instead of the odometer sentence. Any
   other check on Review is unchanged. A Clear sent for a change that is not Sold to Owned clears nothing.
2. **Fix: a multibuy price.** `core/receipt_intake.py` `_AT_PRICE` also reads "N for <price>" (with a count before
   "for" and a price after it) as N at that price. "Dog food for puppies" is still a name.
3. **Two new test files**, `tests/test_collections_inventory_drafts_0210.py` (17 tests) and
   `tests/test_grab_receipt_drafts_0210.py` (13 tests). Each fix has tests that failed before it was written (checked).
   The invented data is the Smith, Garcia and Taylor households and made-up rows, including 201 belongings under a
   nested place that is moved.
4. **Nothing built.** No Collections total, no clearing of a sold item's estimate, no private printed or exported
   inventory, no Pets or first aid kit links on the Grab list, no print-time choice, no source-change review, no
   "Check location" word, no receipt photo reading. Helpers see nothing new and get no new powers.

### Every check, and where it stands

"Tested" names a test that already existed. "New" is a test in this decision's files: `ci` is the Collections and
inventory file and `gr` is the Grab list and receipt file. `tc`, `thi`, `tg`, `tri` and `trr` are
`test_module_collections`, `test_module_home_inventory`, `test_module_grab_list`, `test_receipt_intake_0170` and
`test_receipt_review`.

**Collections** (`workbench/drafts/collections/ACCEPTANCE.md` and `NOTES.md`; shipped as 0174)

| # | Check | Status | Proof or decision |
|---|---|---|---|
| 1 | Loads beside Stock, its migration matches, the demo loads three items in one collection | Tested; the demo differs on purpose (0174) | tc `test_1_the_module_loads_and_its_first_migration_matches_its_tables`, `test_1_the_examples_carry_collection_rows` (the Smiths' three items stand in for `DEMO.toml`) |
| 2 | A first record needs only a name; no total or appraisal claim | Tested | tc `test_2_a_first_record_needs_only_a_name_and_no_total_or_appraisal_is_claimed` |
| 3 | An owned item with no value is findable; blank is unknown, never zero | Tested; the total is not built | tc `test_3_an_owned_item_with_no_value_stays_findable_and_the_blank_is_not_zero` |
| 4 | Sold with no date is refused by form, direct POST and import or Review, naming the date and no amount | Tested and new | tc `test_4_sold_needs_a_date_but_not_a_price_by_form_and_by_direct_post`; new ci `test_a_spreadsheet_and_a_helper_cannot_save_sold_without_a_date_and_say_no_amount` |
| 5 | Correcting a sale: the details stay visible and the person decides | Tested and new (fixed) | tc `test_5_*` (the edit page); new ci `test_a_helpers_change_back_to_owned_asks_on_review_and_offers_both_answers`, `test_clear_on_review_blanks_the_sale_date_and_price_and_undo_puts_them_back`, `test_keep_on_review_saves_owned_with_the_sale_details_still_there`, `test_a_clear_asked_for_on_another_change_clears_nothing` |
| 6 | A current value total, if added later | Not built (0174 open question; NOTES.md core work 2) | Question 1. New ci `test_marking_an_item_sold_keeps_its_private_estimate_and_nothing_shows_or_adds_it` shows no page adds or shows it |
| 7 | Money and notes closed on lists, records, search, Home and helpers; export omits; starts on this computer; reload closes Show | Tested and new | tc `test_7_*`, `test_sensitive_columns_are_private_and_start_on_this_computer`; new ci `test_before_show_no_page_reachable_from_home_holds_money_or_notes_in_any_written_form` (every page it can reach, in three written forms, and the title), `test_reload_after_show_closes_it_and_show_is_never_kept_by_the_browser`. There is no free-text search; the typing suggestions never offer a private field (`pages.suggest_names`) |
| 8 | The sheet prints name, condition, full place and status; A4 and Letter on paper | Tested and new; paper not checked | tc `test_8_the_sheet_prints_name_condition_full_place_and_status_without_money_or_notes`; new ci `test_the_sheet_prints_each_full_place_path_and_a_moved_shelf_its_new_one`. A printed A4 and Letter check of this sheet is not built; the household chooses not to print it (0174 downsides) |
| 9 | An owned item with no place asks; removing a place clears the link; a collection with items cannot be deleted | Tested | tc `test_9_an_owned_item_asks_where_it_is_but_sold_and_given_away_do_not` |
| 10 | Editing, deleting, restore and Undo keep the history | Tested and new | tc `test_10_edit_delete_and_restore_keep_one_history`, `test_5_undo_and_restore_put_a_corrected_sale_back_as_it_was`; new ci Undo of a cleared sale on Review |
| N1 | Sale reversal by every route, with Undo and restore | Tested and new (fixed) | As check 5. Imports and helpers only add records; a helper's change now asks on Review as the edit page does |
| N2 | A private collection total | Not built (NOTES.md blocks it until a decision) | Question 1 |
| N3 | A private export; names or places private until Show | Not built (waiting on User 1) | 0174 "revisit" |

**Home inventory** (`workbench/drafts/home_inventory/ACCEPTANCE.md` and `NOTES.md`; shipped as 0175)

| # | Check | Status | Proof or decision |
|---|---|---|---|
| 1 | A new household sees "Add one belonging, starting with a room you know well." | Tested | thi `test_module_loads_needs_only_stock_and_every_screen_opens` |
| 2 | A nested place shows its full path on the record and the claim list | Tested and new | thi `test_same_name_shelves_in_different_rooms_stay_apart_by_full_path`, `test_a_moved_place_shows_its_new_path`; new ci `test_the_record_page_and_the_list_show_the_full_path` |
| 3 | No room asks the Worth filling in question; a room still holding a belonging cannot be deleted | Tested and new | thi `test_a_missing_room_asks_the_specific_question`, `test_a_place_that_still_holds_a_belonging_cannot_be_deleted`; new ci `test_deleting_a_place_that_holds_a_belonging_is_refused_in_plain_words` |
| 4 | Two laptops with different serials stay two rows; a blank serial is allowed | Tested | thi `test_a_blank_serial_is_allowed_and_laptops_stay_separate_rows` |
| 5 | The list, helper read and export leave out serial, paid and evidence; the words are honest about names and rooms | Tested and new | thi `test_private_details_are_not_on_the_sheet_the_list_the_export_or_a_helper_read`; new ci `test_before_show_no_page_reachable_from_home_holds_a_serial_paid_or_evidence`, `test_the_form_says_names_and_places_reach_helpers_and_the_private_fields_do_not`. The Helpers page names only the module (question 6) |
| 6 | A complete claim sheet by full path, all rows, 201 belongings | Differs on purpose (0175) | The sheet groups by full path and prints every row with a count, and has no private column, so it needs no warning. thi `test_201_belongings_print_as_201_rows_with_a_count_and_no_cut`; new ci `test_201_belongings_under_a_nested_place_that_moves_all_print_under_their_new_full_paths` |
| 7 | No paid amount shows blank, never zero; paid is never called a value | New | ci `test_a_blank_paid_amount_stays_blank_and_is_never_called_a_value` |
| 8 | A changed room or cost shows on a fresh sheet; the export has the room, not the cost; printing changes nothing | New | ci `test_a_changed_room_and_cost_show_on_a_fresh_sheet_the_export_has_the_room_and_printing_writes_nothing` |
| 9 | Prints legibly; a page break never orphans a name; a PDF is sensitive | Tested in part | thi `test_each_group_has_a_heading_row_in_its_table_head_so_it_repeats_on_a_new_page`; the browser check opens the sheet at 320px. The app makes no PDF |
| 10 | Export omits private fields; a full private export needs consent; no other sheet carries the inventory | Tested and new; private export not built | thi as check 5; new ci `test_no_other_printed_sheet_of_the_smith_example_lists_a_belonging`. A backup is a copy of the whole database, so it keeps every field. Question 3 |

**Grab list** (`workbench/drafts/grab_list/ACCEPTANCE.md`, `FLOW.md` and `SHEET.md`; shipped as 0178)

| # | Check | Status | Proof or decision |
|---|---|---|---|
| 1 | Rows open Pets, Medical and Documents; a carrier opens People; a module off leaves a custom row | Tested in part; differs on purpose (0178) | Pets and first aid kit links are not built (0178). tg `test_a_row_links_to_a_stock_item_a_place_a_document_and_a_person`, `test_switching_documents_off_keeps_the_row_and_the_link_by_its_id`. A record page names a linked person but does not link to them, as every record page does (question 6) |
| 2 | The invented rows map to the shipped examples | New; Taylor and the Pets rows differ (0178) | gr `test_the_smith_and_garcia_rows_resolve_and_print_each_reviewed_full_path` (Car › Car boot, Hallway › Hall closet, Main bedroom › Under the bed; papers use the private place) |
| 3 | Full places, never by the last name alone; moving a room changes the path and flags the row | Tested and new; the flag is not built (0178) | tg `test_a_moved_place_prints_its_new_full_path_and_an_empty_sheet_says_so`; new gr `test_same_named_spots_in_two_rooms_print_by_full_path_and_a_moved_room_moves_its_rows` |
| 4 | The original's place, not a copy's; "Check location" when missing | New; suggestion and wording not built (0178) | gr `test_a_documents_copies_and_own_place_never_change_or_print_on_the_row`. The row has its own place; a blank prints blank (0178 question) |
| 5 | Adding a row changes no other record; nothing is required | Tested | tg `test_adding_a_row_changes_nothing_in_the_records_it_points_at`, `test_a_row_with_no_links_at_all_is_a_complete_row`. There is no Ready tick (0178) |
| 6 | No carrier says so and is counted; a carrier is a People link with nothing copied; a pet is never a carrier | Tested and new; the count is not built (0178) | tg `test_a_row_with_no_carrier_asks_who_would_take_it_and_a_carrier_stops_the_question`; new gr `test_a_carrier_is_a_link_to_a_person_and_never_copies_their_phone` |
| 7 | A moved kit, changed owner or moved paper asks for review | Not built (0178) | 0178 "What else we considered" |
| 8 | An item with batches in several places is never placed by guess | New; asking which batch is not built | gr `test_a_stock_item_with_batches_in_two_places_prints_only_the_rows_own_place` |
| 9 | A deleted target keeps the row in its own words | Tested; the "Linked record missing" words are not built (0178) | tg `test_deleting_a_stock_item_a_place_or_a_person_keeps_the_row_in_its_own_words`, `test_deleting_a_document_keeps_the_row_in_its_own_words_with_the_link_cleared` |
| 10 | Print privacy: private places, notes and linked private details stay off; nothing private in the title or address | Tested and new; the per-print choice is not built (question 4) | tg `test_a_private_place_and_private_notes_are_not_in_the_sheet_the_list_the_export_or_a_helper_read`, `test_a_linked_documents_own_place_and_notes_never_print_through_the_row`; new gr `test_no_page_print_export_or_helper_read_of_a_row_carries_a_linked_records_private_details` (a person's private detail and phone, a Stock in's private price, a paper's notes and place), `test_the_sheets_title_and_address_hold_no_private_words` |
| 11 | A4 and Letter; page 2 with a marker; household name and date on each page | Tested in part; marker and name not built (0178) | tg `test_every_row_prints_with_a_count_and_nothing_is_cut`; the browser check opens the sheet at 320px |
| 12 | Usable on paper; no route, warning service or "safe" claim | Tested and new | tg `test_the_sheet_says_what_the_household_wrote_and_claims_nothing_about_being_prepared`; gr title test (no links) |
| F | FLOW.md: groups, Take first, the "Three rows still need" prompt, a way-out link, a Review list action | Tested in part; the rest not built (0178) | tg `test_the_three_sections_keep_their_order_and_their_own_counts` |
| S | SHEET.md: heading words, tick boxes, "Location hidden on this copy", "3 rows need a place or carrier" | Tested in part; the rest not built (0178) | tg as check 12; the intro says private places are left off |

**Receipt entry** (`workbench/drafts/receipt_entry/`; typed receipts shipped as 0170, helper receipts on Review as 0097
and 0105)

| # | Check | Status | Proof or decision |
|---|---|---|---|
| U1 to U13 | UNMATCHED_LINES.md checks 1 to 13 | Tested | trr `UnmatchedLineTests`, each test marked with its check number (1 to 13); check 5's 320px step is in the browser check (Review keys); check 13's restore of an open group is not tested on its own |
| U10 | Totals, tax, coupons, payments and refunds are not goods, typed too | Tested and new | trr `test_totals_tax_and_payments_are_not_goods`; new gr `test_totals_coupons_discounts_and_refunds_never_reach_review_as_goods` |
| D1 to D14 | DUPLICATE_RECEIPT.md checks 1 to 14 | Tested, except 11 and 13 in part | trr `RepeatReceiptTests`, marked with check numbers 1 to 10, 12 and 14. Check 11: trr `test_the_import_page_offers_one_receipt_and_warns_early` (an import after a helper's receipt). Check 13: the guard reads the current rows each time and keeps no cache (trr `test_the_guard_runs_inside_the_write_transaction`, `test_an_undone_earlier_receipt_is_not_an_active_repeat`); a restore is not tested on its own |
| D2, D3 | A typed receipt and a helper's copy of it | New | gr `test_a_typed_receipt_after_a_helpers_copy_warns_on_the_check_page_and_waits_on_review`, `test_a_helpers_copy_after_a_typed_receipt_waits_and_names_the_typed_one` (question 5) |
| D12 | Nothing raw kept; export and helpers get no receipt words | Tested and new | trr `test_a_card_number_is_refused_and_nothing_raw_is_kept`; new gr `test_a_typed_receipts_lines_and_prices_stay_off_stock_the_export_and_every_helper` |
| F1 | The regional examples read as the draft says | New (fixed) | gr `test_a_multibuy_price_is_part_of_the_price_and_never_a_good_or_part_of_a_name`, `test_the_drafts_regional_lines_read_as_it_says_and_nothing_is_worked_out` |
| F2 | "2 FOR $7", a coupon and TOTAL make no Stock movement | New (fixed) | As F1 and U10 |
| F3 | 0.820 KG adds 0.82 kg only in kg; 12PK is one pack; 4 X is not multiplied | Tested and new | gr regional test; tri `test_nothing_is_guessed_that_the_line_does_not_say` |
| F4 | An unknown name and an incompatible unit wait for Change or Skip | Tested | tri `test_known_items_are_matched_by_name_and_unknown_ones_wait_for_a_choice`, `test_the_catalogue_is_offered_but_never_chosen`; trr `test_a_hint_in_another_unit_is_never_converted` |
| F5 | The same receipt twice is recognised | Tested | tri `test_the_same_receipt_twice_is_held_until_the_person_chooses` |
| F6 | Undo the whole receipt; a later edit asks first | Tested | tri `test_undo_takes_off_what_the_acceptance_added`; `test_review_undo_0164` `test_undo_is_refused_after_an_edit_and_keeps_the_edit` |
| F- | A photo, one "Add 12 items" button | Not built; differs on purpose (0170) | Photos are out of scope; each row is decided on Review |
| H1 | A look-only key cannot stage; no Stock access, no Stock; no private field in results | Tested | trr `test_only_a_helper_that_may_suggest_into_stock_can_send_one`; `test_helper_api` `test_a_look_only_helper_cannot_suggest` |
| H2 | 2 FOR $7, TOTAL and -$1.00 make no movement; 0.820 KG and 12PK are not converted | Tested and new | As U10, F1 and F3 |
| H3 | A retry is safe; a changed body is refused; a new item needs two decisions | Tested; differs on purpose (0097) | `test_helper_proposals` `test_a_retry_with_the_same_key_and_body_returns_the_first_answer`, `test_the_same_key_with_different_suggestions_is_refused`. Since 0097 a new item and its Stock in may be sent together and are added together, so one Review decision is enough |
| H4 | Reject adds nothing; a stale row stays with a reason; a turned-off key leaves rows waiting | Tested | `test_helper_review` `test_rejecting_adds_nothing`, `test_accept_all_with_one_stale_row_adds_the_rest_and_explains_the_one`; trr check 3 |

## Questions for User 1
None of these was decided or built.
1. **A Collections total.** (Answered by User 1: yes, built in decision 0267.) Should Collections ever show a total of the household's own estimates, only after Show,
   with the number of items that have no estimate beside it? Today nothing adds them up (still open from 0174).
2. **A sold item's estimate.** When an item is marked Sold, should its old "Your value now" be cleared, or only pointed
   out? Today it is kept, private, and never shown or added up anywhere.
3. **The inventory sheet.** Should the Home inventory sheet stay names, places, makes and dates only until you decide
   on a private printed version or a private export? Today it has no serial, price or evidence place.
4. **A Grab list row that points at a private paper or person.** On the printed list, should such a row ever show its
   private place after Show, or only a "kept private" marker? Today the row prints its own words, the linked record's
   details never print, and the private place is never printed.
5. **A receipt that comes in twice (typed and from a helper).** Should the warning stop Accept, as it does today until
   you choose Reject this copy or Keep this as another purchase, or only point it out?
6. **Smaller choices.** Should the Helpers page say beside Home inventory and Collections what a helper sees (names and
   places, never serials or prices)? Should a record page link a linked person or paper, so a Grab list carrier opens
   their page? Neither is built.

## Why we chose it
- A helper's change is the one way left to put a sale back without the edit page. 0174 promised that no save would
  leave sale details behind unseen, and Review asked the question but could not give one of the answers.
- Multibuy prices are common on shop receipts. A name with "2 for" in it never matches an item, so every such line
  needed a manual choice, and a line on its own looked like a good.
- Tests that name each check keep the shipped behaviour close to what Lane B and User 1 agreed, and the table shows
  which differences were chosen and which are still open.

## What else we considered
- **Refusing a helper's change from Sold to Owned.** This is simpler, but the helper may be right, and the person
  would have to make the change by hand.
- **Clearing automatically on Review.** This was refused in 0174 for the edit page for the same reason: it would erase a
  real sale.
- **Treating any line with "for" in it as a price.** This would break names like "Dog food for puppies". The rule
  needs a count before "for" and a price after it.
- **Building the drafts' missing parts** (a total, a private export, print-time choices, source review, Pets links,
  photo reading): each is a feature and a question for User 1.

## What this costs us (the downsides)
- A cleared sale on Review is written in history under the helper's change, with the person as the one who accepted,
  as every accepted change is. The cleared values are also kept on the suggestion so Undo can give them back.
- "N for" with a price after it is always read as a count at a price. A good whose name ends that way, such as
  "Bread 2 for 5.00", gets a count of 2. That is what the line says, and the person checks it.
- The sweep reads pages reachable from Home and the lists' own pages, not every address the app has. A page reached
  only by a form is checked by the earlier tests.
- Two more test files add about ten seconds to the suite.

## How hard it is to undo
Easy. Remove `clears` from `accept_change` and `accept_counted`, `_clear` from the Review route, and the two template
lines; then the Review row shows Save as entered again. Put back the old `_AT_PRICE`. Remove the tests with them. No
stored data changed shape.

## We should revisit this if
- A household clears a sale on Review and asks where it went (the history and Undo have it).
- Receipts in a household's shops print multibuys another way ("2/$7", "any 2 for").
- User 1 answers any of the questions above.
