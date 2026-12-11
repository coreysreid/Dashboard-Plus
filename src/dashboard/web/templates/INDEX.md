# src/dashboard/web/templates/  (summary: HTML pages; base.html holds the shared look)
| Entry | What it is | Open it when |
|---|---|---|
| base.html | Shared layout, colours (light and dark), header and footer | changing the overall look |
| *chart.html | Charts with their equal tables: today's drinking water by item (supply_chart), one pet's recorded weights with a pet and date picker (dot_chart) and the piece shared with the pet's page (_dot_chart) | changing a chart page's wording |
| *daily*.html | The feeding log: one pet's day with Add food (daily), the piece shared with the pet's page (_daily_panel) and the dated sheet that prints every entry or refuses (daily_sheet); medicine doses' private panel with counts until Show (_daily_private_panel, decision 0120) | changing the feeding log's or dose panel's wording |
| *calendar.html | Month calendars (decision 0119): one calendar with its subject picker (calendar), the Things to do Calendar tab with every list together and Show links (todo_calendar, decision 0122) and the grid, legend and day list shared with record pages (_calendar) | changing a calendar's wording or layout |
| *bars.html | Bars over time (decision 0124): one chart with its subject picker (bars) and the sentence, period links, bars, equal table and private Show shared with record pages (_bars) | changing a bars chart's wording or layout |
| *compare*.html | Compare two things (decision 0151): the Food and weight page with its pet picker (compare) and the words, the two charts on one week axis and the table with Check as complete shared with the pet's page (_compare), and "Do you know why?" with the answers given, Delete and Undo (_compare_ask, decision 0171) | changing the Food and weight wording or layout |
| *timeline.html | One record's timeline (decision 0126): its own page with Earlier (timeline) and the month headings, lines with a symbol, change words and private Show shared with record pages (_timeline) | changing the timeline's wording or layout |
| home.html | Home page: one grid of cards (days of cover, needs attention, areas with their lists and counts, and the rest) in the arranged order with Arrange Home (0153), then backup and data file status | changing the home screen |
| attention.html | Running low, expiring soon, days of cover with the working shown, and gaps worth filling in | changing the attention page |
| count.html | Count this batch: the count, its review and what was saved | changing the stocktake wording |
| unit_change.html | Change unit (decision 0163): the new unit, convert or count again, the preview, what was saved and Undo | changing the Change unit wording |
| import.html | Import from a spreadsheet: choose a list and file, match columns, see which rows are ready, send to Review | changing the import wording |
| bring_in.html | Bring in earlier entries: Show for a private list, choose the file, match columns and names, every row previewed, possible repeats, then Undo | changing the Bring in earlier entries wording |
| grid.html | A table's records, a page at a time, sortable; a private table's only a count until a pressed Show (0121) | changing the list of records |
| private_record.html | One record of a private table (0121), such as a medicine dose, before Show: its number, "Private history — press Show to see it." and the Show button | changing what a private record shows before Show |
| reveal.html | One private detail after a pressed Show without a page script (0123), never cached | changing the no-script Show page |
| _reveal.html | The Show button for one private detail: a submit button joined to the hidden form in base.html (0123) | changing how Show buttons are made |
| rows.html | One page of grid rows (also loaded as you scroll) | changing a row |
| form.html | Add and edit forms, delete and restore, and history | changing the form |
| action_form.html | An action's small form, such as Mark done: what it asks, the next-date choice, Save once | changing the Mark done wording |
| checklist.html | Things to do: the tabs, rows with their own button, Done with Undo, and the year by month | changing the Things to do wording |
| country_pack.html | Your country pack (decision 0193): emergency numbers, national bodies and drinking water, each link-first with its check date, ending with the local-authority question; "No country pack yet" elsewhere | changing the country pack page's wording |
| *seasonal*.html | Seasonal checklists (decision 0188): the page with each list, its months, items, sources and switch (seasonal), and the notice with Undo shared with This month (_seasonal_notice) | changing the seasonal checklists wording |
| _*.html | Pieces shared by both forms: one field (_field), the forms' styles and browser code (_form_script), the one "do not keep passwords or ID numbers here" line (_no_secrets, decision 0146), and the Move, Hide, Width and Show forms of Arrange this page and Arrange Home (_arrange, 0153) | changing every form at once |
| question*.html | "Have you thought about…?": the questions by group with what was looked at (questions), and one question with Yes, Not relevant, Not yet and Tell me more (question) | changing the question wording |
| drill*.html | "Think it through": the drills that fit (drills), one drill with its sources and earlier practice (drill), one step with its records or missing words (drill_step), a practice and Save this practice (drill_run), and the emergency-number box on each (drill_first) | changing the drill wording |
| home_setup.html | Set up my home: add rooms and storage spots, rename, move or delete them, and connect rooms; no scripts needed | changing the Set up my home wording |
| exit_*.html | Our way-out sketch: the page with drawing, text version and forms (exit_sketch), the numbered printable sheet (exit_sheet) and Print as text (exit_text); _exit_parts holds the warnings, legend, Check together and text list they share | changing the way-out sketch wording or print |
| setup.html | First-run wizard and Settings (one form, two modes) | changing setup questions |
| *sheet.html | A printable sheet styled to fit one page (sheet), and the step before one with private details (private_sheet) | changing how sheets print |
| start.html | Shown to a browser that was not opened by the shortcut | changing that message |
| report.html | Shown after saving a report | changing that message |
| close*.html | The "Save and exit" page, and the page shown after a safe close | changing how closing works |
| error.html | Plain-language error page with "Save a report" | changing error wording |
| helpers.html | Settings, Helpers: the helper list with Make a new key and Turn off access, and the form that makes a key | changing the Helpers settings page |
| helper*_key.html | The one page that shows a key: helper_key for a new helper, helper_new_key for a new key for one already made; each with Copy and a warning | changing the key pages |
| helper_connect.html | "Connect an AI assistant": settings to paste into an assistant's app (pointing at the address file), with a placeholder for the key, and Connection details | changing the assistant set-up words |
| helper_start_message.html | "Starting message for your assistant": the guide for one helper to paste into its chat, with a Copy button | changing the starting message box |
| review.html | Review: each helper's waiting suggestions with Accept and Reject | changing the Review page |
| shopping.html | The Shopping list (decision 0177): the list with its ticks, amounts and Add something, the printed one-page list, and Bring in the shopping | changing the Shopping list screens |
| receipt_intake.html | Bring in a receipt: the box for typed or pasted lines, then each line as read with its choice and amount (decision 0170) | changing the Bring in a receipt screens |
| review_line.html | Choose item for a receipt line the helper could not match: pick or make the item, confirm amount and date | changing the Choose item screens |
| review_batch.html | Open earlier receipt: what became of each row of a receipt, read only | changing the earlier receipt page |
| export.html | Settings, Export my records: what is in the export and the download button | changing the Export page |
| sharing*.html | What your other computers get (decision 0140): every list and detail with its choice, usual rule and history with Undo (sharing), and Start sharing these private things? (sharing_confirm) | changing the sharing page wording |
| moves*.html | One reminder per policy (0117): Review and move with each record's ID, and the Nothing was moved page | changing the reminder move screens |
| restore_*.html | Settings, Backups: the list of backups, the check-and-compare page, the result, and the shared Undo restore box | changing the restore pages |
| tidy.html | Tidy sensitive details (decision 0141): saved codes and full numbers by list and field, Show, the three choices per detail, Undo and Forget the old values | changing the Tidy sensitive details wording |
| ledger_*.html | Money (decision 0147): accounts and balances (ledger_accounts), one account newest first with the balance after each (ledger_account), a month by group and category with bars and an equal table (ledger_month), and the categories with one to rename or put away (ledger_categories, ledger_category), and Bring in from a bank file: Show, the columns, every row previewed, Undo (ledger_import, decision 0150), and Money plans (decision 0154): the month's plans beside Money out with a bar per plan and an equal table (ledger_plan), a cost that comes once a year (ledger_plan_irregular) and a new amount from one month on (ledger_plan_change), and linked money back (decision 0161): one page for the status, the picker, Review and Undo link (ledger_money_back), and A year in Money (decision 0172): the period, a count, then totals by category, by month and the tax time list (ledger_year); amounts only after a pressed Show | changing the Money pages' wording or layout |
| my_view*.html | My views (decision 0155): the list of views and Make a new view (my_views), one view's panels on the card grid with Show details and Print (my_view), Change: panels, name, Home and Delete (my_view_edit), and Add a panel in two steps (my_view_add) | changing the My views pages' wording or layout |
| outcome*.html | Month by month: each count's months newest first, "Not counted yet" until the household says every entry is in, the dates form, Take back and Undo (outcomes, decision 0185), a counted month's entries (outcome_how) and the printable view with no buttons (outcomes_print, decision 0190) | changing how Month by month, How worked out or its printed page looks |
| help/ | The Help pages (decision 0189): the index, one page per task and their shared look and print rules | changing what a Help page says |
