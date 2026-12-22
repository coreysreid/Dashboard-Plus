# modules/medicine_plan/  (summary: Medicine plan, files only; optional planned times beside the Dose calendar)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People and Medicine doses | changing the module's details |
| tables.toml | Medicine plans: a private health table (no helpers, Review imports, Home or sheets), the medicine limited to the person's own medication details, the hours either side a dose counts, and the `plan` section that tells the Dose calendar which log, person and columns to read; and Planned times marked, what a person said about one planned time (decision 0329) | adding a field or changing what the calendar reads |
| labels.toml | Friendly labels and help text (copy it from the pack; the app never advises), form and list order | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |
