# modules/pets/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py pets --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |
| 0002_weight_unit_kept.sql | Each weigh-in keeps its unit, kg or lb; earlier ones say kg (decision 0165) | checking how weights keep their unit |
