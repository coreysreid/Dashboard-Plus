# modules/pets/  (summary: the Pets module, files only; promoted from Lane B's draft)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People (for vets and owners); `starts_on = false`, off until chosen (0385) | changing the module's details |
| tables.toml | Pets, treatments and medicine (the plan, with its first day and a plain warning for a past one, 0385) with next due, treatments given (each keeps what was given and how much, `keeps`, 0385; a Times given calendar and bars on each treatment's page, 0249), weigh-ins (a dots chart with ranges, change words and a line), vet visits (counted per month or week as bars, 0286, and marked on the pet's charts, `chart_event`, 0288), notes drawn on the pet's charts (`chart_note`, 0214), each able to leave its days out of Analysis (`leave_out`, 0218); a pet's own "tell me if the weight goes below or above" (`weight_watch`, 0183); due dates and gaps; weigh-ins can be brought in from a spreadsheet (`bring_in`, 0137) | adding a field, a choice or a gap question |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Pet details sheet for a sitter, kennel or evacuation | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |
