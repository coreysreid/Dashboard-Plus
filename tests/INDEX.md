# tests/  (summary: automatic tests; synthetic data only; AGENTS.md says how to run them)
| Entry | What it is | Open it when |
|---|---|---|
| support.py | Shared helpers for tests: temporary folders and made-up (synthetic) modules. | writing a new test |
| test_db.py | Tests for opening the database safely, transactions, statement splitting and backups. | changing the database layer |
| test_migrations.py | Tests for numbered migrations: tracks, checksums, newer databases, rollback and backups. | changing migrations |
| test_csv_import.py | Tests for Import from a spreadsheet: reading a CSV, matching columns, the dry run, staging for Review and Accept. | changing spreadsheet import |
| test_money_*.py | Money's later stages: "Tests for Money's Bring in from a bank file (decision 0150) ..." (test_money_bank_file), "Tests for Money plans (decision 0154) ..." (test_money_plans) and "Tests for linked money back (decision 0161): a person links one Money in to the earlier Money out it came back for, optionally one matching Stock money back record ...; Lane B's 18 acceptance checks as far as they apply." (test_money_back_links_0161) | changing Bring in from a bank file, Money plans or linked money back |
| bank_files/ | Invented bank CSV files in three layouts (AU, US, UK) for the bank file tests; never a real statement | adding a bank layout to test |
| test_bring_in_history.py | Tests for Bring in earlier entries (decision 0137): a person's own CSV of doses, weigh-ins or feedings, previewed, added at once and undone at once. | changing Bring in earlier entries |
| test_lane_b_batch23_fixes.py | Tests for decision 0144: Lane B's batch 23 findings 112, 113, 124 and 126 (Bring in dates, skip links, read-me words). | changing those words or Bring in dates |
| test_modules.py | Tests for loading module folders and the plain-language problems they report. | changing module rules |
| test_actions.py | Tests for actions: one-step buttons like Mark returned, the date order rule `not_before` (decision 0075), and the checks on actions that add a record (decision 0091). | changing actions or date order |
| test_routine_checklists.py | Tests for Things to do and Routines (decision 0107): the eleven checks in Lane B's routine checklist draft, and more. | changing Things to do, Routines or repeats |
| test_readiness_ask_again.py | Tests for decision 0113: a confirmed Readiness answer comes back only when a field its question lists changed. | changing when a question or drill step asks again |
| test_example_garden.py | Exercise the garden example with a temporary database and synthetic harvest. | changing the garden example |
| test_optional_links.py | Tests for optional links between modules (decision 0115): Utilities works without Our home and keeps an exact meter link while it is off. | changing optional_requires, a link into a switched-off module, or its words |
| test_module_bills_insurance.py | Tests for Bills and insurance (decision 0117): dated bills and policies beside Utilities, private details that never travel, and one reminder per vehicle policy. | changing bills, takes_over, moving a reminder or Transfer back |
| test_records.py | Tests for saving, checking, linking, deleting and restoring records, and their history. | changing how records are saved |
| test_schema.py | Tests for turning declared tables into SQL and generating the next migration. | changing table building |
| test_speed_0136.py | Tests for the speed work (decision 0136): faster reads give exactly the answers the full reads gave, and pages stay within loose query limits. | changing how a timeline, calendar or bars chart reads history |
| test_startup.py | Tests for preparing the database at start-up with the modules found. | changing start-up |
| test_check_privacy.py | Tests for the privacy check. | changing privacy rules |
| test_check_indexes.py | Tests for the index check. | changing index rules |
| test_project_map.py | Tests for the project map generator. | changing the map |
| test_server.py | Tests for starting, protecting and safely closing the local web server. | changing startup or closing |
| test_watch.py | Tests for running low, expiring soon and days of cover, and for checking `watch` sections. | changing watch rules |
| test_charts.py | Tests for the first charts (decision 0109): the drinking-water breakdown, one pet's weigh-ins and the SVG drawing. | changing a chart |
| test_calendars_and_trends.py | Tests for month calendars and trends on the dots chart (decision 0119): declarations, the household's day, looks, words, ranges, changes, structure and modules switched off. | changing a calendar, range presets, change words or the line |
| test_private_lists_and_dose_calendar.py | Tests for private lists and the dose calendar (decision 0121): nothing of a private table before a pressed Show, and doses as ● and a count by day. | changing what a private list, record or calendar shows before Show |
| test_private_reveal.py | Tests for decision 0123: private calendars name nobody until Show, the Record a dose link copies nothing private, and Show on one private detail is a POST that is never cached. | changing private calendars, the Record a dose link or Show on a private detail |
| test_bar_charts.py | Tests for bars over time (decision 0124): declarations, periods by the household's own day, one unit at a time, empty periods never missed, the drawing, private doses and modules switched off. | changing a bars chart, its periods, units or private Show |
| test_compare_food_weight_0151.py | Tests for Compare two things (decision 0151): food put out per week beside recorded weights, weekly sums by the household's day, a week with no entries never zero, partial weeks, units kept apart, the minimum before comparing, the equal table, checking a week, privacy and the pages. | changing Food and weight, a week's status, the minimum, the checked weeks or the compare declaration |
| test_kept_meaning_0162.py | Tests for decision 0162: Readiness answers only through their questions, older doses and checked feeding weeks keep their meaning after an edit, and Review asks the odometer's gentle checks. | changing guided lists, the medicine reworded check, a checked week's "needs checking again" or gentle checks on Review |
| test_refunds_and_review_price.py | Tests for money back on a priced Stock in, a price typed on Review and the read-only line total (decision 0133). | changing refunds, the price on Review or the line total |
| test_privacy_review_0134.py | Tests for decision 0134: the privacy and security review of decisions 0119-0133, one test per finding fixed and the checks that held. | changing private pages, Show, private form fields, a helper's batch reasons or the calendar, bars and timeline checks |
| test_purchase_prices.py | Tests for confirmed purchase prices on a Stock in and Spent per month (decision 0128): what a price means, its currency, privacy, the additive migration and the bars. | changing purchase prices, their privacy or the Spent chart |
| test_calendars_rest.py | Tests for Documents, first aid kit checks, alarm tests and things lent out on the calendar, and Home care bars (decision 0125). | changing one of those calendars or Work done bars |
| test_timeline.py | Tests for one record's timeline (decision 0126): the declaration, newest first by month, a symbol and words per kind, the change since the weigh-in before, feedings one line a day, Earlier paging, the empty words, modules switched off and private doses before and after Show. | changing a timeline, its declaration, paging or private Show |
| test_timeline_more.py | Tests for the timeline on a vehicle's, a home care job's and a routine's page, the dose wording after Show, and the declaration checks they needed (decision 0130). | changing the vehicle, job or routine timelines, change_unit or the dose words after Show |
| test_calendars_more.py | Tests for Home care, Garden, Vehicles and Bills on calendars and one Things to do month with Show links (decision 0122). | changing a calendar of a table's own records, the combined Calendar tab or its Show links |
| test_done_history.py | Tests for earlier done days from a record's own history, and Garden's done date and jobs done per month (decision 0129). | changing done days from history, Garden's Done on or bars of a whole table |
| test_done_days_corrections.py | Tests for correcting earlier done days: Not a done day with Undo, a cleared date kept, and a press with its typed date counted once (decision 0132). | changing Not a done day, which cleared dates count or how a press and a typed date are joined |
| test_module_vehicle_running.py | Tests for the Vehicle running log: odometer readings and service estimates beside Vehicles (decision 0111). | changing readings, estimates, gentle checks or listed-under sections |
| test_gaps.py | Tests for gaps: details worth filling in, declared in a table's `watch.gaps` and asked as questions. | changing gaps |
| test_examples.py | Tests for the example households: each loads cleanly and shows exactly what it was written to show. | changing an example household |
| test_suggest.py | Tests for suggestions while typing: matching, the household's own records first, and module catalogues. | changing picking from a list |
| test_dates.py | Tests for dates the household's way (Lane B's stock lots acceptance checks 8 to 11, decision 0052). | changing how dates are typed or shown |
| test_stock_batches.py | Tests for batches: layered use-by dates in Household stock (decision 0053, DESIGN.md 5.7). | changing batches, stock in and out or use-by warnings |
| test_stocktake_corrections.py | Tests for stocktake corrections: "Count this batch" saves one correction, never the count on top (decision 0070). | changing Count this batch or stocktake corrections |
| test_data_safety.py | Tests for the data-safety fixes from the November 2026 review: restore, stock counts, decimals and backups. | changing delete, restore, stock counts or backups |
| test_robustness.py | Tests for the robustness fixes from the November 2026 review: modules, switching off, long lists, privacy. | changing module loading, settings or long lists |
| test_adjusts.py | Tests for records that change a linked quantity (stock in and out), and the checks on `adjusts`. | changing stock in and out |
| test_sync_stage1.py | Tests for sync stage 1: permanent record IDs, revisions, the filtered change log and the travel rule (decision 0100). | changing record IDs, the change log or what may travel |
| test_backups.py | Tests for automatic backups: daily, on close, in two places, and keeping only recent ones. | changing backups |
| test_exit_sketch.py | Tests for the way-out sketch (decision 0118): Lane B's exit map checks, steady layout, continuation pages and privacy. | changing the way-out sketch |
| test_home_setup.py | Tests for Set up my home: rooms, storage spots inside them and the connections between rooms (decision 0103). | changing Set up my home or connections between places |
| test_setup.py | Tests for the first-run wizard and the settings page. | changing setup or settings |
| test_sheets.py | Tests for printable sheets: checking sheets.toml and printing the emergency sheet. | changing sheets |
| test_module_confinement.py | A module's database changes may touch only its own tables (security review, decision 0055). | changing how module migrations run |
| test_module_*.py | Tests that run a real module end to end, one file per module | changing a module |
| test_workbench_drafts.py | Check every draft module in workbench/drafts: it loads, its migrations match, and it starts cleanly. | a draft module fails |
| test_web.py | Tests for the screens: sign-in by launch link, grid paging, forms, history and reports. | changing a screen |
| test_units.py | Tests for singular units: "1 tube", not "1 tubes", in batch names and item summaries. | changing unit wording |
| test_browser_check.py | Run the real-browser check (tools/browser_check.py) when Node, Playwright and Chromium are here; skip otherwise. | changing a screen or its browser code |
| test_main.py | Tests for the command-line entry point and its plain-language messages. | changing the command line |
| test_home_page.py | Tests for the grouped home page: one group per area, main lists large, other lists as links, all reachable. | changing the home page or `home` in labels.toml |
| test_build_portable.py | Tests for the portable Windows build, using a stand-in for the Python download. | changing the build |
| test_build_macos.py | Tests for the unsigned Mac app build, using a stand-in for the Python download (runs on any system). | changing the Mac build |
| test_data_location.py | Tests for choosing the data folder: Application Support inside a Mac app, never inside the app (decision 0096). | changing where records are kept by default |
| test_lock_requirements.py | Tests for the requirements lock generator. | changing how libraries are locked |
| test_repofiles.py | Tests for the shared list of repository files, including during a merge with conflicts. | a tool counts a file twice |
| test_repository.py | Tests that this repository passes its own checks. | CI fails on the repo itself |
| test_helper_*.py | Tests for helpers: keys, suggestions waiting for a person, the /api/v1 door, and the Settings and Review screens | changing helpers, the helper API or Review |
| test_mcp_connector.py | Tests for the AI-assistant connector (MCP over stdio) against a real local Dashboard: tools, errors and the key. | changing the connector or the helper API routes |
| test_helper_address.py | Tests for the steady helper address (decision 0092): Dashboard's address file, and the connector reading it each call. | changing how a connector finds Dashboard |
| test_helper_key_rotation.py | Tests for Make a new key (decision 0093): one press, one new key shown once, the old key stopped, the helper kept. | changing how a helper key is replaced |
| test_export.py | Tests for Export my records: every table of an example household, private details, formula safety and the download. | changing the export |
| test_restore.py | Tests for restoring a backup: checks that change nothing, the safe swap, Undo after a restart, and refusals. | changing restore or Undo |
| test_api_contract.py | Tests that the published API description (openapi-v1.json) matches the real /api/v1 routes, errors and replies. | changing a helper route, reply or error code |
| test_helper_starting_amounts.py | Tests for decision 0102: a new Stock item with its starting amount as one suggestion, and the helper's starting message. | changing starting amounts on suggestions or the starting message |
| test_done_history_and_move_in.py | Tests for decision 0112: one-press actions leave a named history entry with Undo, and the move-in traps from Lane B's read-through. | changing one-step actions, their Undo, or the move-in checks |
| test_grouped_suggestions.py | Tests for receipt lines on suggestions and for suggestions that point at an earlier one in the same batch (decision 0097). | changing source lines, refs or grouped Review rows |
| test_sync_extra_checks.py | Sync stage 1 extra checks from STAGE1_ACCEPTANCE.md: Utilities and Pets values, held People details, corrupt IDs and links, confinement, Set up my home rows. | changing sync checks or what may travel |
| test_sharing_permissions_0140.py | Tests for What your other computers get: sharing choices per list and detail, enforced in the change log (decision 0140). | changing sharing choices or what may travel |
| test_health_lists_ask_first_0145.py | Tests for health lists that ask first: kept on this computer until the household answers "Share them or keep them here?" (decision 0145). | changing health lists or the sharing question |
| test_review_speedups.py | Tests for faster Review (decision 0101): Accept all by group, ticked rows, keys, fixed buttons and Allow 200 more today. | changing Accept all, ticked rows, Review keys or the daily limit |
| test_polish_0127.py | Tests that keep decision 0127's fixes in place: the narrow This year layout, the receipt group words and the Mac read-me words. | changing the This year page, receipt Review words or the Mac read-me |
| test_receipt_review.py | Tests for receipts on Review (decision 0105): clearer group words, lines a helper could not match, and repeat receipts. | changing receipt lines, Finish receipt review or the repeat-receipt warning |
| test_visual_tidy_0131.py | Tests for the hands-on visual check of decisions 0119 to 0130: Services done per month, folded bars, one "This month" (decision 0131). | changing the folded bars, the calendar's current-month link or the Add buttons on a record's page |
| test_accessible_names_0135.py | Tests for decision 0135: link names that include their record, a way-out text that tells two doors apart, and the folded Add buttons. | changing link names, the Add buttons on a record's page or the way-out text |
| test_lane_b_batch22_fixes.py | Tests for decision 0142: the fixes from Lane B's batch 22 checks (calendars, bars, timeline, private lists, Stock names), one test per finding fixed. | changing print rules, private subject names, due words, bar defaults or the Stock name hint |
| test_csp_0139.py | Tests for decision 0139: a strict Content-Security-Policy on every response, and no inline scripts or event handlers left in any page. | changing the security headers or adding a script to a page |
| test_helper_guide_0138.py | Tests for decision 0138: the helper guide, connector words and published description say which lists a helper may fill, which it never may, and how units and the household's day apply. All data is invented. | changing the helper guide, its examples or the connector words |
| test_no_secrets_notice_0146.py | Tests for decision 0146: one calm line on adding new information, no field asking for an ID number, and the same rule told to every helper. All data is invented. | changing the "do not keep passwords or ID numbers" line, a notes box, a label that mentions a number, or the helper rule |
| test_no_fraud_grade_data_0141.py | Tests for decision 0141: no fraud-grade details are kept, and what was saved before can be tidied with Undo. | changing the card check, guarded or retired fields, or Tidy sensitive details |
| test_lane_b_batch23_privacy.py | Tests for decision 0143: Lane B's batch 23 privacy findings: card spacing, codes, bank and ID numbers, helpers, Review and sharing words. | changing the card, code, bank or ID checks, helper refusals, Review date checks or the sharing page |
| test_record_read_first*.py | Record pages: "Tests for record pages that read first on a wide grid: summary, latest measure, coming up, Edit and quick add (decision 0148)." (test_record_read_first) and "Tests for record pages that fit the screen: More on a phone, cards that leave no blank grid cell, chosen widths kept (decision 0156)." (test_record_read_first_fit) | changing a record's summary, Edit, its cards, their order or their widths |
| test_arrange_*.py | Two parts of arranging: "Tests for Arrange this page (decision 0149): the migration, move, hide, show, width, reset, unknown and new cards, the session check and plain forms." (test_arrange_page_0149) and "Tests for Arrange Home (decision 0153): Home as one list of cards with stable keys, move, hide, show, width, reset, cards that come and go, the session check and plain forms." (test_arrange_home_0153) | changing Arrange this page, Arrange Home, Home's cards or their keys, or core__page_layouts |
| test_my_views_0155.py | Tests for My views (decision 0155): the migration, create, change, delete and Undo, every panel kind, table columns, filter and sort, private lists and columns behind Show, the name's fraud guard, stale definitions and the Home card. | changing My views, a panel, its checks or core__views |
