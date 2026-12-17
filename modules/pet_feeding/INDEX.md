# modules/pet_feeding/  (summary: the Pet feeding log, files only; built on Lane B's draft, linking to Pets)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires Pets, Household stock optional (0182) | changing the module's details |
| tables.toml | Food given: one entry per bowl, refill or treat, food put out (not eaten); `daily` totals by the household's day, the possible-repeat rule and a month `calendar` per pet; `bring_in` for earlier feedings (0137); `compare` beside Pets' weigh-ins and Weeks checked complete (0151); `ask` and Food and weight notes, the answers to "Do you know why?" (0171); `takes_from` and Food taken from Stock, the household's choice of the Stock item a food comes from (0182); `near_shift`, a first feeding of a new food asked about beside a clear shift (0253) | adding a field or changing the daily words |
| labels.toml | Friendly labels, help text (put out, not eaten; units never converted), form and list order, and the choices listed on a Stock item's page (0182) | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |
