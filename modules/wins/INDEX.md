# modules/wins/  (summary: What our records did, files only; DESIGN 10.4 wins recorded by the person, decision 0222)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; needs no other module | changing the module's details |
| tables.toml | Wins: the day, the kind of win, what happened, which records helped, an optional amount in a unit the household types, notes; only a person writes one; counted month by month (`outcomes`) and drawn per month or week as bars of the count (`bars`, decision 0280) | adding a field or changing the monthly count |
| labels.toml | Friendly labels, the Add a win button and help that says never to guess an amount | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |
