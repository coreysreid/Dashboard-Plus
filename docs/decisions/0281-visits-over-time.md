# 0281. Doctor and other visits, counted as bars over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0181 (Doctor and other visits), 0124 (bars over time), 0121 (private lists closed until Show)

## In plain words
A person's page already listed their doctor and other visits on the timeline. Now it also links to **Visits
recorded** per month or week: one bar for each, counting that person's visits, with the same table under it. The
bars never say which kind of visit it was or why, and like every private list the page names no one.

## What we chose
One `[[tables.visits.bars]]` declaration: `per = "person"`, `measure = "count"` by the visit's day, by month or
week, the same shape as Medicine doses' bars. The bars code already limits a private table to counting per person,
with no amounts, no filter by a choice and no names; no new code. The module goes to version 1.1.0.

## Why
User 1 wants to see results and track changes, and named medication and health among them. How often someone has
needed a clinician is something a household can watch change without the program saying anything about why.

## What else we considered
- **Bars for each kind of visit.** That says something about the visits (counselling, hospital) on a page that
  otherwise says only how many; the kind stays on each visit's own page after Show.
- **A calendar of visits.** The timeline already shows each day; bars answer "more or fewer than before".

## Downsides
- A month with no bar only means no visit was written down, as on every bars page.

## How hard to undo
Easy. Remove the declaration; nothing is stored.

## Revisit if
- Households ask to see one kind of visit over time, after Show.
