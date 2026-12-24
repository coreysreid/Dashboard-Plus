# modules/pets/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py pets --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |
| 0002_weight_unit_kept.sql | Each weigh-in keeps its unit, kg or lb; earlier ones say kg (decision 0165) | checking how weights keep their unit |
| 0003_tell_me_if_the_weight_crosses.sql | A pet's own weight bounds, their unit and the crossing the household stopped hearing about (decision 0183) | checking how the weight watch is stored |
| 0004_notes_on_charts.sql | Notes on charts: a pet's own dated notes drawn on its charts (decision 0214) | checking how chart notes are stored |
| 0005_leave_days_out.sql | A pet's chart note can ask for its days to be left out of Analysis (decision 0218) | checking how "leave these days out" is stored |
| 0006_target_weight_with_percent.sql | A pet's target weight and the percent either side of it that Needs attention speaks about (decision 0325) | checking how the target weight is stored |
| 0007_plan_apart_from_doses.sql | A treatment plan's first day, and what was given and how much kept on each dose; earlier doses take the treatment's name and leave the amount blank (decision 0385) | checking how the plan and the doses are kept apart |
