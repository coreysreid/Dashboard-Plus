# 0286. A pet's vet visits, counted as bars over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0047 (Pets), 0124 (bars over time), 0145 (pet health kept apart), 0281 (people's visits as bars)

## In plain words
A pet's page lists its vet visits on its timeline. Now it also links to **Vet visits** per month or week: one bar
each, counting the visits written down for that pet, with the same table under it. People's doctor and other visits
are drawn the same way (decision 0281).

## What we chose
One `[[tables.vet_visits.bars]]` declaration: `per = "pet"`, `measure = "count"` by the visit day, by month or week.
It uses the bars code every other module uses; no new code. The module goes to version 1.1.0. Vet visits stay a
health table (decision 0145), so Analysis still does not offer them.

## Why
User 1 wants each list's records to be seen, not only read as rows, and graphing comes first in the plan. A busy
stretch of vet visits is easier to see as bars than as a list.

## What else we considered
- **Adding up what visits cost.** Money on a health table would need its own Show and wording; a count says how
  often without either.
- **Every pet on one chart.** One pet at a time keeps each bar about that pet, like treatments given (decision 0249).

## Downsides
- A month with no bar only means no visit was written down; the page says so. The bars never say why a pet went.

## How hard to undo
Easy. Remove the declaration; nothing is stored.

## Revisit if
- Households ask for vet costs over time.
