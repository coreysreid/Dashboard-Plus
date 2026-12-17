# modules/vehicles/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py vehicles --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |
| 0002_services_done.sql | Adds Services done, each time a service or check was done with the date it had (decision 0251) | checking how a service's history is kept |
