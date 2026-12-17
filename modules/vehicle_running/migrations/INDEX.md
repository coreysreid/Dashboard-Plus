# modules/vehicle_running/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py vehicle_running --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_update_tables.sql | The readings and estimates tables with their indexes, generated from tables.toml | checking how the tables are stored |
| 0002_fuel_and_complete_months.sql | Fuel put in and Fuel months checked complete (decision 0197), generated from tables.toml | checking how the fuel lists are stored |
| 0003_notes_on_charts.sql | Notes on charts: a vehicle's own dated notes drawn on its charts (decision 0214) | checking how chart notes are stored |
| 0004_leave_days_out.sql | A vehicle's chart note can ask for its days to be left out of Analysis (decision 0218) | checking how "leave these days out" is stored |
