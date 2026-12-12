# 0196. Every Lane B finding swept: what was fixed, what is fixed now, what waits for User 1

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **Acts on:** every dated report in `workbench/reports/` and every line of "Messages to Lane A" in
  `workbench/STATUS.md`, read after Lane B was archived (10 December 2026)

## In plain words
Lane B is archived, so its findings were read one last time, all of them, and checked against today's program. Most
were fixed by earlier decisions. Seven small ones were still open and are fixed now: a Money plan prints on one page
with its "Outside these plans" words; bar charts say "3 times recorded as done" and explain done days in plain words;
the timeline says its marks only help the eye; Home care and First aid say "Add an earlier time it was done" and "Add
an earlier kit check"; Bring in earlier entries shows a long medicine as its first 60 characters with no record number;
and a spreadsheet date written "15 Aug 2026" is read, while "8/11" is told plainly that it has no year. The rest need
User 1 to choose, because they touch the privacy rules, could change or lose records, or are product choices.

## What we chose
1. **Checked, not assumed.** Each finding was checked in today's code and the later decisions in
   [INDEX.md](INDEX.md). The six examples in the brief were all already fixed (0159, 0167, 0168), except one part of
   the Money plan finding: the shown Smith plan still printed on two A4 pages, with "Outside these plans" alone on the
   second. That is fixed now.
2. **Small, clear and still open: fixed, each with a test** (`tests/test_lane_b_sweep_0196.py`, plus the browser
   check for the paper Money plan):
   - **Money plan on paper** (`ledger_plan.html`): paper type (10pt), a smaller chart (20rem) and tighter table cells
     in print only, as Month by month's printable view (0190). The browser check now prints the shown Smith plan at
     320px and fails unless it has no buttons, month links or menu and is one A4 and one Letter page.
   - **Bar count words** (`bar_pages._recorded`): a count of things done says "3 times recorded as done", "1 service
     recorded as done", "2 jobs recorded as done". Words the same for one and many ("work done") are unchanged.
   - **Done-day sentence:** "Each bar counts the days something was marked done. Undone presses and days you took
     off the calendar are not counted." (Lane B's words.) What is counted is unchanged.
   - **Timeline marks:** the timeline's opening line ends "Each line says what it is; the marks only help the eye."
   - **Earlier-time links:** Home care's "Add an older Work done entry" is now "Add an earlier time it was done (does
     not change the job dates)", and Medical's "Add an older kit check" is "Add an earlier kit check (...)", in the
     link and in the same-day message, as Pets and Routines already say.
   - **Medicine choice in Bring in earlier entries** (`csv_bring_in.Names`): a private detail on the choice list (only
     after Show) is its first 60 characters ending "…", with no "(#3)". Two that start the same are "(1 of 2)" and
     "(2 of 2)", the words already used for people (0142).
   - **Written dates in spreadsheets** (`dates.written`, `dates.has_no_year`): Import from a spreadsheet and Bring in
     earlier entries read "15 Aug 2026", "Tue 4 Nov 2025" and "August 15, 2026" (a four-digit year is needed; a
     month's name cannot be read the wrong way round). "8/11", "4 Nov" and "Tue 4 Nov" say "has no year: “8/11”.
     Write it like 20/05/27." instead of the general date message. Typed dates on forms are unchanged.
3. **The decision list's line limit** in `tools/check_indexes.py` goes from 200 to 300 lines: this record's row was
   the 201st, and the decisions index has one row per decision by design (as 0041 did for the tests index).
4. **Nothing about privacy rules changed and nothing was deleted.** Findings that need either are listed for User 1.

## Every finding

Status words: **Fixed earlier** (the decision and its test), **Fixed now** (this decision), **Closed by a decision**
(a choice already made, not a fault), **Needs User 1** (privacy rule, could change or lose records, or a product
choice), **Left open** (minor words; the reason is given).

### Dated reports (`workbench/reports/`)

| Source | Finding | Status | Test or evidence |
|---|---|---|---|
| 2026-11-09-m1-check | J1 first step, J5 home summary | Fixed earlier (M1 release checks pull request) | `docs/releases/M1.md` |
| 2026-11-09-module-wording | Sheet and module words | Fixed earlier (adopted, see the Requests table) | module labels |
| 2026-11-13-product-swot | Water basis on Home; second backup shown | Fixed earlier (0046) | `tests/test_module_stock.py` (water basis) |
| 2026-11-13-product-swot | Hands-on M1 checks | Needs User 1 (hands-on) | `docs/releases/M1.md` |
| 2026-11-16-ux-check | Flushing water counted; long item dropdown; ISO dates | Fixed earlier (drinking water only, 0048 picking, 0052 dates) | `tests/test_dates.py`, `tests/test_module_stock.py` |
| 2026-11-17-accessibility | Six findings (announcements, borders, errors, sheet width, link names, groups) | Fixed earlier (#55, #63; STATUS "Fixed by Lane A") | `tests/test_polish_0127.py`, browser check 320px sweep |
| 2026-11-17-medical-dates-ux | Car kit answers "kit at home"; wrong-order date | Fixed earlier (0051 where kept, 0165 kit place question; 0052 date hint) | `tests/test_review_leftovers_0165.py`, `tests/test_dates.py` |
| 2026-11-17-nested-places-ux | Picker loses parent; path in two columns | Fixed earlier (0049 full paths) | `tests/test_module_stock.py` (place paths) |
| 2026-11-17-picking-water-ux | Custom water counts; non-litre units; catalogue gaps | Fixed earlier (drinking water flag, units; catalogue rounds) | stock water tests |
| 2026-11-17-print-check, 2026-11-18-print-check | All sheets fit one page | No fault found | browser check emergency sheet step |
| 2026-11-17-sensitive-detail-audit, 2026-11-18-sensitive-detail-recheck | Closed cell sent value; edit form and private sheet reveal; `?show=1` bypass; code in `how_to_find` printed | Fixed earlier (0059, 0071, 0077) | `tests/test_module_people.py`, `tests/test_module_home_layout.py` |
| same two reports | Deleted private values stay in audit and backups | Needs User 1 (erasing history could lose records; `workbench/drafts/private_erase/`) | — |
| same | Future gap wording could put a private field on Home | Fixed earlier (0059 private fields never in gaps) | `tests/test_module_people.py` |
| 2026-11-17 and 11-18 translation-readiness (+ inventories) | Strings to extract before translation | Needs User 1 (whether and when to translate) | — |
| 2026-11-17 and 11-18 wording-consistency (+ inventories) | Nine, then twelve exact replacements | Fixed earlier (adopted; STATUS line "Current wording pass") | module labels |
| 2026-11-18-current-build-ux | Private sheet link skips warning; code printed; "1 tubes" | Fixed earlier (0071, 0077, units) | `tests/test_units.py`, `tests/test_module_people.py` |
| 2026-11-19-agent-api-abuse-recheck | Case 11 caps under simultaneous requests; case 21 version as page | Fixed earlier (0088) | `tests/test_helper_proposals.py` |
| same | Case 14 needs the connector | Fixed earlier (0083) | `tests/test_mcp_connector.py` |
| 2026-11-19-agent-api-skeleton-ux | Make a key twice gives two keys | Fixed earlier (0087) | `tests/test_helper_review.py` |
| 2026-11-19-batch14-household-ux | "1 tins" on the count review | Fixed earlier (0088) | `tests/test_stocktake_corrections.py` |
| 2026-11-19-new-screens-wording | 15 replacements | Fixed earlier (adopted with 0088 to 0098) | screen tests |
| 2026-11-20-batch18-ux | No copy place from the form; unclear dates look ready; Documents notes | Fixed earlier (0098) | `tests/test_money_bank_file.py`, import tests |
| 2026-11-20-helper-address-rotation-run | Run held | No fault found (0092, 0093) | `tests/test_helper_address.py`, `tests/test_helper_key_rotation.py` |
| 2026-11-20-mcp-connector-acceptance | Client key storage and model behaviour unverified; oversized answer probe | Needs User 1 (a real assistant app test; nothing to change in code) | connector tests held |
| 2026-11-20-not-a-vault-wording | Ten replacements | Fixed earlier (0141, 0146 words on setup, Important documents and Help) | `tests/test_help_pages_0189.py` |
| 2026-11-20-restore-export-import-ux | Same-name items; unclear dates; skipped place; foreign place hint | Fixed earlier (0094, 0180) | `tests/test_csv_import.py` |
| 2026-11-20-sharing-option-a-ready-check | Shared-folder sync not ready | Closed by a decision (0089: main and members) | — |
| 2026-11-20-wine-final-check | Example expectation in check 14 | Fixed earlier (0095) | `tests/test_module_wine.py` |
| 2026-11-21-drills-ux | Drills held at 320px | No fault found (0108) | browser check drills step |
| 2026-11-21-mac-preview-readthrough | Seven read-me and README lines | Fixed earlier (0106, 0127, 0144) | `tests/test_polish_0127.py` |
| same | Signed and notarised Mac app | Needs User 1 (publishing, Apple account) | — |
| 2026-11-21-receipt-group-review | Group button words; unit at decision; broad success line | Fixed earlier (0105, 0127) | `tests/test_receipt_review.py` |
| 2026-11-21-routine-checklists-ux | This year wider than 320px; Garden Mark done without Undo | Fixed earlier (0113, 0127) | `tests/test_polish_0127.py`, browser check |
| 2026-11-27-bar-charts-check | Opens on an empty subject; Work done says "times done"; waiting row says "Nothing recorded"; back links | Fixed earlier (0142) | `tests/test_lane_b_batch22_fixes.py` |
| same | "3 times done recorded"; technical done-day sentence | **Fixed now** | `tests/test_lane_b_sweep_0196.py`, `tests/test_bar_charts.py`, `tests/test_done_history.py` |
| same | `?by=day` ignored silently | No change needed (Lane B: acceptable) | — |
| 2026-11-27-be-a-helper | Date order in guide; codes and medicines in notes accepted | Fixed earlier (0143) | `tests/test_lane_b_batch23_privacy.py` |
| 2026-11-27-bring-in-messy-trackers | Blank date crash; units in amounts; future date; unit capitals; "Bring in 0"; trailing " · " | Fixed earlier (0144) | `tests/test_lane_b_batch23_fixes.py` |
| same | Medicine choice shows whole detail and "(#3)" | **Fixed now** | `tests/test_lane_b_sweep_0196.py` |
| same | Month-name dates refused; no-year help | **Fixed now** | `tests/test_lane_b_sweep_0196.py` |
| same | "Food for rows without one"; narrower "Given to"; guessing a "Dog" or "Patient" heading | Needs User 1 (product choice: new Bring in features) | — |
| same | Ready rows show 24-hour time | Fixed earlier (0144, the household's time style) | `tests/test_lane_b_batch23_fixes.py` |
| 2026-11-27-calendars-check | Day list not printed; "Given to #4"; due words; spoken day names | Fixed earlier (0142) | `tests/test_lane_b_batch22_fixes.py` |
| 2026-11-27-private-lists-leak-audit | Medicine typed as a Stock item; "Given to #4" | Fixed earlier (0142 hint and Person 1) | `tests/test_lane_b_batch22_fixes.py` |
| same | Private emergency sheet print has no reminder | Fixed earlier (the sheet's intro and "This sheet includes private details" print on it) | `modules/people/sheets.toml`, `sheet.html` |
| same | A sharing choice for Stock First aid items | Needs User 1 (privacy and sharing rule, 0140) | — |
| 2026-11-27-read-me-check | "Nothing is sent anywhere", Unblock tip and more | Fixed earlier (0144) | `tests/test_lane_b_batch23_fixes.py` |
| 2026-11-27-rewalk-after-tidy | Cursor in first field; focus after Not a done day; card headings; history lines; calendar words; focus ring; skip link | Fixed earlier (0144) | `tests/test_lane_b_batch23_fixes.py` |
| 2026-11-27-sharing-choices-check | Medicines start Shared; no jump list; "(private) (private)"; "Usual" for details | Fixed earlier (0145, jump list and summary on the page) | `tests/test_health_lists_ask_first_0145.py` |
| same | Confirmation names fields ("Which Stock in, Date the money came back") | **Left open:** needs new words for each list's details in every module; not a fault | — |
| 2026-11-27-spending-check | No defect; a price stays where typed once members exist | Needs User 1 (member sync rules, 0089) | — |
| 2026-11-27-store-what-must-not-be-stored | Card spacing; bank, password and ID words in notes; false alarms (IMEI, "Who to ask" phone); last-4 wording; CVV in where-kept | Fixed earlier (0143) | `tests/test_lane_b_batch23_privacy.py` |
| 2026-11-27-timeline-check | Dose timeline print; same-day weigh-ins; feeding with no amount; possessives | Fixed earlier (0142) | `tests/test_lane_b_batch22_fixes.py` |
| same | Marks change meaning, no legend | **Fixed now** (one line: marks only help the eye) | `tests/test_lane_b_sweep_0196.py` |
| 2026-11-27-words-audit | Import and Bring in words; "Show more"; "Late"; Readiness heading; Mark done; Open to update; Keep reminders; empty states' stray space | Fixed earlier (0144) | `tests/test_lane_b_batch23_fixes.py` |
| same | "Add an older Work done entry" | **Fixed now** (with Medical's "older kit check") | `tests/test_lane_b_sweep_0196.py`, `tests/test_module_home_care_mark_done.py` |
| same | "Add to work done" form heading; empty states said several ways | **Left open:** "Add to <list>" and "Nothing here yet" are the one pattern every list uses; changing it is a wording pass over every list | — |
| 2026-11-28-money-stage1-rewalk | Money back reads as ordinary Money in | Fixed earlier (0161 month page words) | `tests/test_money_back_links_0161.py` |
| 2026-11-28-privacy-notice-0146-check | Review omits the notice beside a receipt line | Fixed earlier (0152) | `tests/test_lane_b_batch23_privacy.py` |
| 2026-11-29-arrange-home | Hidden Needs attention line at the end of a phone page | Fixed earlier (0159) | `tests/test_arrange_home_0153.py::test_hiding_needs_attention_warns_and_keeps_it_one_link_away` |
| 2026-11-29-health-sharing-ask-first | "Everything is as usual" while health lists wait | Fixed earlier (0152) | `tests/test_health_lists_ask_first_0145.py` |
| 2026-11-29-money-budgets | Plan table at 320px loses column names | Fixed earlier (0159) | `tests/test_money_plans.py::test_each_plan_value_keeps_its_column_name_on_a_phone_and_paper_drops_the_buttons`, browser check |
| same | Print shows controls | Fixed earlier (0159) | same test |
| same | Short second printed page | **Fixed now** | browser check (one A4 and one Letter page), `tests/test_lane_b_sweep_0196.py` |
| 2026-11-29-read-first-pages | Phone actions delay facts; spare column at 1280px | Fixed earlier (0156, 0168) | `tests/test_record_read_first_fit.py` |
| 2026-11-29-repository-privacy-sweep | A possible personal name in old commit messages and one PR body | Needs User 1 (rewriting history) | — |
| 2026-11-30-my-views | Private view's typed name before Show | Fixed earlier (0159) | `tests/test_my_views_sources_0166.py` |
| same | Car costs and household due month had no source | Fixed earlier (0166, 0187) | `tests/test_my_views_month_by_month_0187.py` |
| 2026-11-30-privacy-decisions-0145-0155 | Short account number and dropped heading in bank files; view title | Fixed earlier (0159, 0167) | `tests/test_money_fixes_0167.py` |
| 2026-12-01-current-app-intent-review | Gap 1 bank-file privacy | Fixed earlier (0159, 0167) | `tests/test_money_fixes_0167.py` |
| same | Gap 2 hands-on Windows and USB checks | Needs User 1 (hands-on) | `workbench/drafts/user1_test/RUN.md` |
| same | Gap 3 typed receipt into Stock | Fixed earlier (0170) | `tests/test_receipt_intake_0170.py` |
| same | Gap 4 a private export beyond Money | Needs User 1 (privacy: a downloaded copy of private lists) | 0172 did Money |
| same | Gap 5 ask and remember why | Fixed earlier (0171) | `tests/test_question_loop_0171.py` |
| same | Gap 6 Vision's non-goal words | Fixed earlier (commit "Vision: separate today's local-only release ...") | `docs/VISION.md` Non-goals |
| 2026-12-02-remote-site-planning-review | Usable or only recorded; how long; dependencies; resupply; who; freshness; exercised; own variables | Needs User 1 (product direction); stage A built (0176) | `tests/test_module_site_capabilities.py` |
| 2026-12-05-helper-money-recheck | Money-only suggest helper's generic line; empty access loses NEVER section | Fixed earlier (0167) | `tests/test_money_fixes_0167.py` (`test_a_money_only_suggest_helper_...`, `test_a_helper_whose_parts_are_switched_off_...`) |
| 2026-12-05-money-import-privacy-recheck | Joined labels; `Account#` heading; IBAN pieces in bank files | Fixed earlier (0167) | `tests/test_money_fixes_0167.py` |
| same | IBAN pieces and short labelled numbers in typed notes | Needs User 1 (0167 open question; privacy rule) | — |
| 2026-12-05-record-summary-rewalk | Due today below the phone fold; own date crowded out by many linked dates | Fixed earlier (0168) | `tests/test_record_summary_fixes_0168.py::test_the_own_date_stays_watched_with_nine_ten_and_more_linked_dates`, browser check |
| module_review_2026_12_01 | Actions 1 to 8 (bank files, Readiness answers, Stock units and chronology, water place, contact phones, completion evidence, older meanings, helper odometer) | Fixed earlier (0159, 0160, 0162, 0163, 0164, 0167) | `tests/test_kept_meaning_0162.py`, `tests/test_completion_evidence_0163.py`, `tests/test_review_undo_0164.py`, `tests/test_stock_batches.py` |
| same | Smaller module findings | Fixed earlier (0165) | `tests/test_review_leftovers_0165.py` |
| same, `links/` | Money to Bills links; Vehicle kit to Medical kit; Garden harvest to Stock | Needs User 1 (product choices) | — |
| same, `links/` | Refund links; food put out from Stock | Fixed earlier (0161, 0182) | `tests/test_money_back_links_0161.py` |
| 0160's note | Stock history before the first recorded amount (opening balance, backdated corrections) | Needs User 1 (could change saved amounts) | — |
| Evidence folders (`arrange_home_2026_11_29/`, `bring_in_2026_11_27/`, `money_budgets_2026_11_29/`, `my_views_2026_11_29/`, `read_first_2026_11_29/`, `record_summary_2026_12_05/`, `ux_2026_11_18/`, `ux_2026_11_19/`) | Screenshots and PDFs for the reports above | Covered by the report rows | — |

### Messages to Lane A (`workbench/STATUS.md`)

| Source (STATUS line) | Finding or handoff | Status | Test or evidence |
|---|---|---|---|
| Batch 27 item 156 | Money import privacy | Fixed earlier (0167) | `tests/test_money_fixes_0167.py` |
| Batch 27 item 157 | Record summaries | Fixed earlier (0168) | `tests/test_record_summary_fixes_0168.py` |
| Batch 27 item 158 | Helpers and Money guide gaps | Fixed earlier (0167) | `tests/test_money_fixes_0167.py` |
| Batch 27 item 159 | Pending endpoints, linked Stock price, later purchase | Fixed earlier (0167) | `test_a_money_in_or_out_still_waiting_on_review_cannot_be_linked`, `test_a_later_purchase_is_not_offered_and_is_refused_calmly` |
| Batch 27 item 160 | Private Money export words and contract | Fixed earlier (0172) | `tests/test_money_year_0172.py` |
| Batch 27 item 161 | Pictograms in place | Fixed earlier (0169) | `tests/test_module_icons_0169.py` |
| Batch 27 item 162 | Phone-view security review | Needs User 1 (an independent reviewer before any remote build) | — |
| Batch 27 item 163, batch 25 item 143, batch 18 item 81, batch 14 item 59, batch 12 item 41 | User 1's one-hour Windows test | Needs User 1 (hands-on) | `workbench/drafts/user1_test/` |
| Batch 28 items 164 to 170 | Accounts, roles, consent screens, ledger, agents, migration | Needs User 1 (privacy and consent model; migration could change records) | — |
| Helper Review check | Odometer check on a helper's suggestion | Fixed earlier (0162, 0164) | `tests/test_review_undo_0164.py` |
| Batch 26 item 148 | Hidden Needs attention far down a phone page | Fixed earlier (0159) | `tests/test_arrange_home_0153.py` |
| Batch 26 item 149 | Money plans at 320px and in print | Fixed earlier (0159); second page **fixed now** | `tests/test_money_plans.py`, browser check |
| Batch 26 item 150 | Private view title; sources for car costs and due month | Fixed earlier (0159, 0166, 0187) | `tests/test_my_views_sources_0166.py` |
| Batch 26 item 151 | Linked money back | Fixed earlier (0161) | `tests/test_money_back_links_0161.py` |
| Batch 26 item 152 | Drawn pictograms | Fixed earlier (0169) | `tests/test_module_icons_0169.py` |
| Batch 26 item 153 | A year in Money | Fixed earlier (0172) | `tests/test_money_year_0172.py` |
| Batch 26 item 154, batch 24 item 127, batch 19 item 87, batch 17 item 73 | Phone view and phone apps | Needs User 1 (remote access; 0089 direction, security gate) | — |
| Batch 26 item 155 | Privacy sweep of 0145 to 0155 | Fixed earlier (0159, 0167) | `tests/test_money_fixes_0167.py` |
| Current-app intent review; 1 December module review; 2 December remote-site review | See the report rows above | As above | As above |
| Site capabilities handoff | Module, migration and checks | Fixed earlier (0176) | `tests/test_module_site_capabilities.py` |
| Friday integration review (#284) and Security, function and draft handoff | Ranked privacy issues and patches | Fixed earlier (0159, 0160, 0163) | `tests/test_stock_batches.py`, `tests/test_money_fixes_0167.py` |
| Stock chronology, water wording, contact callability, Garden done date proposals | Four patches | Fixed earlier (0160) | `tests/test_stock_batches.py` and 0160's tests |
| Batch 25 item 145 | Possible personal name in commit messages | Needs User 1 (rewriting history) | — |
| Batch 25 item 146 | Read-first pages on a phone | Fixed earlier (0156, 0168) | `tests/test_record_read_first_fit.py` |
| Batch 25 item 147 | My pages plan | Fixed earlier (0155) | `tests/test_my_views_0155.py` |
| Batch 25 items 138, 139, 140 | Money walks, bank files, budgets | Fixed earlier (0150, 0154, 0161) | `tests/test_money_bank_file.py`, `tests/test_money_plans.py` |
| Batch 25 item 141 | Privacy notice on Review | Fixed earlier (0152) | `tests/test_lane_b_batch23_privacy.py` |
| Batch 25 item 142 | Health sharing words | Fixed earlier (0152) | `tests/test_health_lists_ask_first_0145.py` |
| Batch 25 item 144 | A helper suggesting Money from a receipt | Needs User 1 (Money takes no helper suggestions, 0158) | — |
| Batch 24 items 130 to 136 | Finance, categories, comparisons, My views, graphics, rules, Inbox | Fixed earlier (0147, 0150, 0151, 0155, 0169, 0170, 0183); a photo Inbox needs User 1 | module tests |
| Batch 24 items 128, 129 | Mac and Windows releases | Needs User 1 (publishing outside the repository) | — |
| Batch 24 item 137 | The next three months | Needs User 1 (order of work) | — |
| Batch 22 items 106 to 110 | Calendars, bars, leak audit, timeline, Spent per month | Fixed earlier (0142); legend, count words and done-day sentence **fixed now** | `tests/test_lane_b_batch22_fixes.py`, `tests/test_lane_b_sweep_0196.py` |
| Batch 22 item 111, batch 21 item 101 | Australian state and Queensland rows | Closed by a decision (0193: national packs only); state rows need User 1 | `tests/test_sheets_country_packs_0193.py` |
| Batch 23 item 112 | Re-walk after tidy | Fixed earlier (0144) | `tests/test_lane_b_batch23_fixes.py` |
| Batch 23 item 113 | Bring in messy trackers | Fixed earlier (0144); medicine choice and written dates **fixed now**; new features need User 1 | `tests/test_lane_b_sweep_0196.py` |
| Batch 23 items 114, 116 | Helper and fraud-grade checks | Fixed earlier (0143) | `tests/test_lane_b_batch23_privacy.py` |
| Batch 23 item 115 | Sharing choices | Fixed earlier (0145) | `tests/test_health_lists_ask_first_0145.py` |
| Batch 23 items 117 to 121, 125 | Guide, visits, medicine plan, pet food from Stock, week at a glance, demo household | Fixed earlier (0189, 0181, 0184, 0182, 0179, 0192) | each decision's tests |
| Batch 23 item 122, batch 15 item 68, batch 16 item 69, batch 17 items 70 and 71, batch 18 item 78, batch 19 item 85 | Sync design, pairing, security review | Stage 1 fixed earlier (0089, 0100, 0106); pairing and remote copies need User 1 | `tests/test_sync_stage1.py` |
| Batch 23 item 123 | New-computer restore | Setup's restore link fixed earlier (setup page, 0186); the other six points (renamed files, "Made" time, "0 (different)", first-run folder, Mac second copy, settings) need User 1 with 0186's restore questions (a restore replaces records) | `tests/test_restore_copies_0186.py` |
| Batch 23 item 124 | Read-me files | Fixed earlier (0144) | `tests/test_lane_b_batch23_fixes.py` |
| Batch 23 item 126 | Words audit | Fixed earlier (0144); earlier-time links **fixed now**; "Add to <list>" and empty states left open (see the report row) | `tests/test_lane_b_sweep_0196.py` |
| Batch 21 items 98 to 105 | Things to do, drills, readiness review, optional links, exit sketch, helper words, policy reminder | Fixed earlier (0107, 0108, 0113, 0115, 0116, 0117, 0118, 0127) | `tests/test_readiness_ask_again.py`, `tests/test_polish_0127.py` |
| Batch 20 items 88 to 97 | Bills, feeding, doses, running log, prices, exit map, move-in, drills, checklists, charts | Fixed earlier (0107 to 0112, 0117, 0118, 0120, 0128) | each decision's tests |
| Batch 19 items 82 to 86 | Receipt Review, unmatched lines, Mac words, sync tests, repeat receipts | Fixed earlier (0105, 0106, 0127) | `tests/test_receipt_review.py` |
| Batch 18 items 76 to 80 | Copy places, import dates, Documents notes; helper continuity; sync stage 1; Wine; Utilities | Fixed earlier (0098, 0095, 0099, 0100); continuity held | `tests/test_module_utilities.py` |
| Batch 17 item 72 | Mac release path | Fixed earlier as an unsigned preview (0096); signing needs User 1 | — |
| Batch 17 items 74, 75 | Not-a-vault words; Wine | Fixed earlier (0141, 0146; 0095) | `tests/test_help_pages_0189.py` |
| Batch 15 items 63 to 67 | Connector acceptance, import pause, steady address, key rotation, receipt run | Fixed earlier (0083, 0092, 0093, 0094, 0097) | `tests/test_helper_address.py`, `tests/test_helper_key_rotation.py`, `tests/test_csv_import.py` |
| Batch 14 items 55 to 62 | Stocktake words, concurrent limits, Mark done, promotion order, helper setup, receipt flow, screen words | Fixed earlier (0070, 0088, 0091, 0095, 0097, 0099) | `tests/test_helper_proposals.py`, `tests/test_stocktake_corrections.py` |
| Batch 13 items 48 to 54 | Abuse cases, API contract, jobs, existing-record suggestions, connector, private grant, duplicate grants | Fixed earlier (0066 to 0069, 0074, 0083, 0084, 0087, 0173); a private one-field grant needs User 1 | `tests/test_helper_api.py`, `tests/test_api_contract.py` |
| Current print check; translation inventory | Sheets fit; strings counted | No fault found; translation needs User 1 | — |
| Documents and Home care promotion notes | Promotion | Fixed earlier (0062, 0063, 0091) | module tests |
| Batch 12 item 40 UX check; current privacy recheck; privacy recheck worst first; private list response | Private sheet bypass, code printed, "1 tubes", closed cell value | Fixed earlier (0059, 0071, 0077) | `tests/test_module_people.py`, `tests/test_module_home_layout.py` |
| Readiness record gap | `fire-upper-floor` needs a structured way out | Fixed earlier (0104, 0118: the sketch never certifies a route; the question asks) | `tests/test_module_readiness.py` |
| Optional passphrase research | Encrypting the data folder | Needs User 1 (a new dependency and recovery design) | — |
| Private-detail erase design | Erase private values from history and backups | Needs User 1 (could lose records) | — |
| Shopping list with batches; stocktake correction; shipped batch follow-up | Batches on the trip home; count-and-correct; edits | Fixed earlier (0070, 0177); Stock out across batches as separate entries is closed by a decision (0053 asks before splitting) | `tests/test_stocktake_corrections.py`, `tests/test_receipt_shopping_0177.py` |
| Supplies print wording; wording and print; current wording pass | Drinking water on the supplies sheet; replacements | Fixed earlier (drinking filter; adopted) | stock sheet tests |
| Outcomes core needs; question-loop gate; chart prerequisites | Baselines, plausibility gate, chart data | Fixed earlier (0109, 0119, 0124, 0171, 0185) | `tests/test_question_loop_0171.py` |
| Promotion notes; inventory privacy; utility printout gap | Garden `where`, claim sheet privacy, linked phones | Fixed earlier (0072, 0076, 0099, 0175) | `tests/test_module_home_inventory.py` |
| Country-pack notes and access checks | Sources, blocked sites | Fixed earlier (0193, national only, not re-checked) | `tests/test_sheets_country_packs_0193.py` |
| Supplementary preparedness sources | Influence credits | Needs User 1 (only if an adopted idea warrants a credit) | — |
| Product SWOT | Water basis, backup status | Fixed earlier (0046) | — |
| "Please review the draft modules" and Lane A's own replies ("From Lane A", "Answered by Lane A", "Fixed by Lane A") | Not findings | — | — |

## Why we chose it
- Lane B's reports are the last outside check of the program; a finding left unread is a finding lost.
- Checking today's code first stopped work on things already fixed, and found the one part (the printed second page)
  that a decision had believed fixed but a browser showed was not.
- Small wording and reading fixes are cheap and use Lane B's exact words; anything touching privacy rules, records or
  direction belongs to User 1.

## What else we considered
- **Fixing the "Add to <list>" heading and every empty state now:** lost. It changes the one pattern every list uses
  and deserves its own pass with screenshots.
- **Reading month names in typed form dates too:** lost for now. Forms already show the household's order and a
  date picker; spreadsheets are where month names arrive.
- **Printing the Money plan in landscape:** lost; paper type and a smaller chart fit Smith's four plans on portrait
  A4 and Letter, the same as Month by month.

## What this costs us (the downsides)
- The printed Money plan uses smaller type (10pt) and a smaller chart; a household with many plans still gets more
  than one page, which is honest but untested beyond the example.
- "3 work done recorded" stays awkward for Home care, whose words are the same for one and many.
- A spreadsheet "5 Mar 2026" is now read as 5 March even in a month-first household: the month's name decides. "Ma"
  or "Ju" alone is never guessed.
- Two private medicine details that start with the same 60 characters are told apart only by "(1 of 2)", in record
  order.
- The table above relies on later decisions and their tests for older findings; each was spot-checked in today's
  code, not re-walked in a browser.

## How hard it is to undo
Easy. Each fix is a few lines: the print block in `ledger_plan.html` and its browser step, `_recorded` and one
sentence in `bar_pages.py`, one sentence in `timeline_pages.py`, two labels in each of two `tables.toml` files,
`Names.words`/`candidates` in `csv_bring_in.py`, and `dates.written`/`has_no_year` with their two callers. No
migration, no stored data changed.

## We should revisit this if
- A household with many plans asks for the printed Money plan to fit one page.
- A spreadsheet date is read with the wrong month because of a month name.

## Open questions for User 1
- **Erasing private details:** should deleting a private record also scrub it from history and, later, from backups
  (`workbench/drafts/private_erase/`)? It would make some history unrecoverable.
- **Typed notes and short account numbers:** should a note refuse an incomplete IBAN or a short account number after
  its label (0167's open question), not only bank files?
- **Old commit messages:** Lane B found a possible personal name in old commit messages and one pull request body.
  Should history be rewritten? It changes every later commit.
- **Private export beyond Money:** should medicine doses and other private lists get an explicit, one-time private
  export like 0172's Money one?
- **Sharing Stock first-aid items:** should Stock items in a First aid category get their own sharing choice?
- **Bring in features:** a "Food for rows without one" choice, a "Given to" list of only people with medicines, and
  guessing a "Dog" or "Patient" heading from the names in it: worth building?
- **Restore leftovers:** renamed backup files, the "Made" time, "0 (different)" on an empty computer, the first-run
  folder, the Mac second copy place and settings carried across: which matter before release?
- **Hands-on checks:** the one-hour Windows test, a clean-computer first start and a real USB unplug are still yours
  to run; and a real assistant app's key storage for the helper connector.
- **Direction:** accounts and consent (batch 28), phone view and apps, Mac signing and Windows Store packages, Money
  helper suggestions, Money links to Bills, a Vehicle kit linked to Medical, Garden harvests into Stock, Australian
  state rows in country packs, the remote-site planner's gaps, translation, and data-folder encryption.
