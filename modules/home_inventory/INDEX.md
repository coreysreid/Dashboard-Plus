# modules/home_inventory/  (summary: the Home inventory module, files only; belongings placed at your Stock places)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; needs Household stock for its places | changing the module's details |
| tables.toml | Belongings: where each is, how many, make or model, bought on; serial, paid, evidence locations and notes are private and start Only on this computer | adding a field or a gap question |
| labels.toml | Friendly labels, help text (says what a helper or the export can see), form and list order | changing wording or order |
| sheets.toml | Home inventory sheet: every belonging grouped by full place path, with a count; no private details | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |
