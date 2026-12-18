# modules/home_layout/  (summary: the Home layout module, files only; built on Lane B's draft, using Household stock's places)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires Household stock (for places) | changing the module's details |
| tables.toml | Ways out, shut-offs, alarms and safety equipment (tests done per month or week as bars, 0287), meters, with due checks and gap questions | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Our home sheet: ways out, shut-offs, alarms and meters with full place paths | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |
