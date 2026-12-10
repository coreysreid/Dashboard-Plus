# modules/grab_list/  (summary: the Grab list module, files only; built on Lane B's draft, linking People and Household stock, and Documents optionally)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People and Household stock; Documents only optionally (decision 0115) | changing the module's details |
| tables.toml | Things to take: priority, order, a place, a private place, links to a Stock item, a Document and who carries it; private place and notes stay on this computer | adding a field or a check |
| labels.toml | Friendly labels and help, and the words while Documents is off or a linked record is gone | changing wording or order |
| sheets.toml | Grab list sheet: three complete sections by priority, with name, place and carrier; never a private place or notes | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |
