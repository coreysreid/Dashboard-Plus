# modules/person_visits/  (summary: Doctor and other visits, files only; built on Lane B's draft, linking to People)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People | changing the module's details |
| tables.toml | Visits: a private health table (kept here until the household answers the sharing question; no helpers, Home, sheets or ordinary export); who went, day, kind, who they saw, why, a Go back by date that reminds no one, notes; a timeline line per day; bars counting each person's visits per month or week (decision 0281) | adding a field or changing the timeline |
| labels.toml | Friendly labels, the Add a visit button and help that warns against results and ID numbers | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |
