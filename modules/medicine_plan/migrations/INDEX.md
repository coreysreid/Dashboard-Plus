# modules/medicine_plan/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py medicine_plan --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_initial.sql | The Medicine plans table with person, medicine and date indexes, generated from tables.toml | checking how plans are stored |
| 0002_marks_and_window.sql | Adds each plan's own hours either side a dose counts (blank means two) and the Planned times marked table (decision 0329) | checking the upgrade |
