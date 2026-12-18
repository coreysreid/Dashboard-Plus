# src/dashboard/core/migrations/  (summary: the core's numbered database changes; never edit a released one)
Add a new file with the next number instead of changing an old one.

| Entry | What it is | Open it when |
|---|---|---|
| 000[12]_*.sql | Settings and the list of modules in use (0001); the history of every change to every record (0002) | checking the core tables or how history is stored |
| 0003_helpers.sql | Helpers, their suggestion batches and the suggested records waiting for a decision | checking how helpers and suggestions are stored |
| 0004_import_batches.sql | Batches can come from a spreadsheet import by a person, not only a helper; rows keep their spreadsheet row | checking how imported rows wait for Review |
| 0005_helper_key_rotation.sql | A helper can get a new key and keep its history: when the key was changed, a change still in progress, and a count of keys | checking how a key change is stored |
| 0006_proposal_source_lines.sql | A helper's suggestion can keep the line it was read from (a receipt line and price), shown on Review only | checking how source lines are stored |
| 0007_sync_identity.sql | Sync stage 1: the household ID and epochs, the change log, and values held after a kind change (decision 0100) | checking how permanent IDs and the change log are stored |
| 0008_helper_daily_allowance.sql | "Allow 200 more today": each press adds to one helper's daily limit for that day only, with who and when (decision 0101) | checking how a raised daily limit is stored |
| 0009_receipt_lines_and_repeats.sql | Receipt lines a helper could not match wait on Review as their own kind; a batch can be one receipt, stay open until finished, and be kept as another purchase (decision 0105) | checking how receipt lines and repeat receipts are stored |
| 0010_reminder_moves.sql | One reminder per policy: which older records (Vehicle insurance) were moved to a newer list (Bills and insurance), by exact IDs and a state, never names or dates (decision 0117) | checking how a moved reminder is stored |
| 0011_sharing_choices.sql | What your other computers get: the household's sharing choice for a list or one of its details, only where it differs from the module's rule (decision 0140) | checking how sharing choices are stored |
| 0012_page_layouts.sql | Arrange this page: the household's order, hidden cards and widths for one kind of page, by card key only (decision 0149) | checking how an arranged page is stored |
| 0013_my_views.sql | My views: the pages a household builds, each a name, whether it is on Home, and up to three panels as a definition only, never a value (decision 0155) | checking how a saved view is stored |
| 0014_change_suggestions.sql | A waiting row can be a helper's suggested change to a record already there: the record, the revision the helper read and the values it replaces (decision 0173) | checking how a suggested change is stored |
| 0015_shopping_list.sql | The Shopping list: one row per line, a Stock item by local id or the household's own words, the amount in the item's own unit, a tick, and the Review batch it was brought in to; no price (decision 0177) | checking how the Shopping list is stored |
| 0016_complete_through.sql | Month by month: each time the household said every entry for one count is in from a date through a date, kept as history; the latest not taken back holds; only a person (decision 0185) | checking how complete-through is stored |
| 0017_seasonal_ticks.sql | Seasonal checklists: each time a person ticked one item done for one season, kept as history; Undo sets undone_at; only a person (decision 0188) | checking how a seasonal tick is stored |
| 001[89]_*.sql | Kept each day, one row per local day the dashboard was open (a missing day is unknown): days of cover per supply beside its aim and who it was for (0018, decision 0235); how many records were below their minimum, how many had none left, and which by id (0019, decision 0236) | checking how kept days of cover or running-low days are stored |
| 0020_looked_at_kept.sql | Questions looked at kept each day: one row per module per local day Home or the questions list was opened, how many questions that fit had a current answer and how many fit; a missing day is unknown (decision 0237) | checking how kept question counts are stored |
| 0021_sync_consents.sql | Pairing consent: for each future pairing, the sharing rules agreed as list and detail names with choice words (never a value), module versions, the epoch, who agreed and when; nothing reads it until pairing is built (decision 0302) | checking how a pairing's yes is stored |
| 0022_helper_consents.sql | A helper's yes, one helper at a time: when the household said it may read the health lists in its parts, or Home layout's access hints; empty means no, for every helper until ticked (decision 0305) | checking how a helper's yes is stored |
