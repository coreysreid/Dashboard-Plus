# modules/pet_feeding/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py pet_feeding --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_initial.sql | The Food given table with pet and time indexes, generated from tables.toml (Lane B's draft, unchanged) | checking how feedings are stored |
| 0002_weeks_checked_complete.sql | Weeks checked complete: one row per pet and week a person checked as complete (decision 0151), with pet and date indexes | checking how checked weeks are stored |
