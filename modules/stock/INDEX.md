# modules/stock/  (summary: the Household stock module, files only)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description | changing the module's details |
| tables.toml | Places (with a floor for the way-out sketch), connections between them (Set up my home), stock items (running low, use-by, days of water, and the amount on hand by day, decision 0320) and stock in and out (with an optional confirmed price and Spent per month, and Used, Thrown away or expired and Bought or added per week or month for each item, decisions 0258, 0262 and 0264) and money back on a priced Stock in, and On order: what was ordered and not yet received, with Received and Cancel (decision 0324) | adding a field, category or rule |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Emergency supplies checklist | changing what prints |
| catalogue.csv | Over 900 common goods, with other names and brands people type, to pick from while typing (Lane B's catalogue, decisions 0272, 0273), with common pack sizes and no shop links (0331) | adding or correcting a good |
| places.csv | 120 rooms, cupboards and shelves to pick from while typing a place (from Lane B's list) | adding a place name |
| migrations/ | Numbered database changes | after changing tables.toml |
