# modules/site_capabilities/  (summary: Site plans, stage (a): static records only, no calculation; built on Lane B's draft, decision 0176)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; People and Stock are optional | changing the module's details |
| tables.toml | Eight lists, all Only on this computer to start: things to keep working (a name is enough), situations, what a situation needs, supporting supplies, dependencies, chosen use rates, ways to get more, follow-up work | adding a field or a list |
| labels.toml | Household words, form and list order; `more = true` puts a field under More details | changing wording or what a first form shows |
| sheets.toml | Our site plan sheet: things, situations and open follow-ups, no private notes | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |
