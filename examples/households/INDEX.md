# examples/households/  (summary: three made-up households for demos, screenshots and tests)
Every name, number and address is invented; phones use ranges set aside for fiction, emails use example.com.
Each file: `title`, `summary`, `[setup]` (the first-run answers), then records as `[[module.table]]` rows (or, for a long log, one inline row per line under `[module]`).
Links name the record they point at (person = "Mary Smith"). Dates may be "today", "today+12" or "today-3"; a date and time "today-1 09:00" or "today-1T07:15".
Stock amounts are what is on hand today, after the `[[stock.movements]]` rows, which are oldest first. A `[[stock.refunds]]` row names its Stock in by a few of its values (`movement = { item = "Rice", reason = "bought", happened_on = "today-6" }`).
A `[[my_views]]` row is a saved view (decision 0155): its name, `on_home` and up to three panels, each naming its `source` list ("pets.weigh_ins") and the record it is about. Load one with: `python tools/load_example.py smith --data <an empty folder>`.
| Entry | What it is | Open it when |
|---|---|---|
| smith.toml | The Smith family: two parents, two children, a dog and a cat (with months of feedings, checked weeks and weigh-ins for Food and weight, and one saved view on Home, a building-set collection with one sold item); Australia | showing a busy family |
| garcia.toml | The Garcia household: three generations, care needs, medication with two recorded doses, a cat; United States | showing care needs |
| taylor.toml | Sam Taylor: one person just starting, with gaps to fill; United Kingdom | showing a first week |
