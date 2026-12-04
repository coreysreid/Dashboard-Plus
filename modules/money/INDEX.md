# modules/money/  (summary: the Money module, files only: a household's own accounts, transactions and moves, stage 1 of decision 0147)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; needs no other module (Stock and Vehicles are optional links); `starts_on = false`, so a household switches it on itself | changing the module's details |
| tables.toml | Accounts, transactions, moves between accounts, the household's category changes, tags, bank file layouts (0150), monthly Money plans (0154) and an optional vehicle on a transaction (0166); every list Only on this computer, amounts private; the `ledger` declaration, with `costs` for My views' running costs | adding a field or changing the ledger |
| labels.toml | Friendly labels, help, form order and what lists show | changing wording or order |
| groups.csv | Lane B's 15 starter groups: a stable key, AU, US and UK words, money out or in, order | changing a group's words |
| categories.csv | Lane B's 120 starter categories: a stable key, its group, AU, US and UK words, other words people type | changing a category's words (never its key) |
| migrations/ | Numbered database changes | after changing tables.toml |
