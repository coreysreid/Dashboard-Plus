# modules/medical/  (summary: the Medical readiness module, files only; promoted from Lane B's draft)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People and Stock (for who and where) | changing the module's details |
| tables.toml | First aid kits, kit checks and first aid training, with due checks, renewals and gaps; kit checks keep the date the kit had, set against it on What your records did (decision 0241), and counted per kit per month or week as bars (decision 0284) | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | First aid at home sheet: where the kits are and who has trained | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |
