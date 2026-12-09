# modules/money/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py money --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_initial.sql | The accounts, transactions (with their tags), moves, category changes and tags tables, generated from tables.toml | checking how money records are stored |
| 0002_bank_file_layouts.sql | The bank file layouts table: which column headings of one account's bank file are the date, description and amounts (decision 0150) | checking how a remembered layout is stored |
| 0003_monthly_plans.sql | The Money plans table: one group or category, its currency, the amount planned each month, first and last month and whether unused amounts carry (decision 0154) | checking how a Money plan is stored |
| 0004_money_back_links.sql | The money back links table: one Money in a person linked to the earlier Money out it came back for, optionally one Stock money back record, by permanent ID only, with one live link per Money in and per Stock record (decision 0161) | checking how a money back link is stored |
| 0005_vehicle_link.sql | An optional vehicle on each transaction, so My views can add up a vehicle's running costs; kept by ID while Vehicles is off (decision 0166) | checking how a transaction names its vehicle |
