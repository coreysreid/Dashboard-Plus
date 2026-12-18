# modules/garden/  (summary: the Vegetable garden module, files only; built on Lane B's draft, linking to Household stock)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires Household stock (places); People optional, for who usually does a job (decision 0247) | changing the module's details |
| tables.toml | Beds, crops, plantings, harvests and jobs (with who usually does each, decision 0247); a job reminder only while not done; Done on set by Mark done; a Garden `calendar` of jobs done (with earlier days from history) and due, and Jobs done per month bars (decisions 0122, 0129); Harvested per week or month bars for each planting (decision 0257); jobs done by their Due on date on What your records did (decision 0240) | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order, jobs main on home | changing wording or order |
| sheets.toml | Garden plan sheet: beds and where they are, plantings, jobs not yet done and who usually does them | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |
