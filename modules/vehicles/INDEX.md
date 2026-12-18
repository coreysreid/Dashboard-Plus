# modules/vehicles/  (summary: the Vehicles module, files only; built on Lane B's draft, linking to People and Household stock)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version (1.1.0 adds Services done), description; requires People (who to call) and Household stock (places, car kit) | changing the module's details |
| tables.toml | Vehicles, insurance renewals, services and checks, with due dates and one gap question; a `calendar` of each kind of date (decision 0122); Record it done on a service, its Services done history and the date it had on What your records did (decision 0251), each marked on the vehicle's odometer chart (`chart_event`, 0289) | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Vehicles sheet: who to call, where each is kept and the dates, with no private numbers | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |
