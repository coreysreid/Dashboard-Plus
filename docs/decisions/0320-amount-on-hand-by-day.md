# 0320. Amount on hand by day

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0053 (batches add up into an item), 0109 (charts drawn on the server with an equal table), 0119 (dots,
  and a fitted scale that says where it starts), 0163 (Change unit), 0260 (an account's balance by day)

## In plain words
Each Stock item's page now draws how much was on hand at the end of each day its records changed, as dots for the
last year, with a table of the same days under it. A dashed line marks today's **Keep at least**, labelled in words,
and the table says in words which days were below it. A day with no dot means nothing changed in the records that
day, never that something was missed. The page says plainly that it shows the records as they were at the end of each
day: it never guesses ahead, gives a reason, or shows a price.

## What we chose
- A new table declaration, `level = { amount = "quantity", unit = "unit", keep_at_least = "minimum" }`, declared on
  Household stock's items. It is checked when the module loads (`modules._check_level`): `amount` must be a decimal
  column that the table's batches add up into (`total.into`), `keep_at_least` an optional decimal column and `unit`
  an optional text column, none of them private, and the table not private. A wrong one stops the module loading
  with a plain sentence.
- `core/levels.py` replays the item's own history (`core__audit`: its creation and every change to the amount or
  unit, which is where `records._retotal` writes each new total) and keeps the amount at the end of each household
  day a change was **saved**, in the unit the item had then. Days older than a year before today are left out.
- The item's page has an **Amount on hand by day** card: the dots (no line between them, one a day, a fitted scale
  that writes where it starts), each linked to its row; a dashed line at today's Keep at least with its words
  ("Keep at least 4 tins (today's)"), drawn by a new optional `reference` on `charts.dot_chart`; and a table of day,
  amount with its unit, and "Below Keep at least", "Not below" or "No Keep at least set". Fewer than two days draws
  nothing and says so; the table still lists the one day.
- After a Change unit, only the latest run of days in today's unit is drawn. Earlier days stay in the table in the
  unit they were counted in then, never converted, and are not compared with today's Keep at least.
- Not offered to Analysis (decision 0215) and not added to the helper API.

## Why we chose it
- "Are we getting low more often?" reads far faster from a picture than from a list of Stock ins and outs, and the
  answer was already in the item's history.
- The history is what the household's records actually said at the end of each day, so the picture never invents
  an amount for a day nobody recorded.
- Same pattern as the balance by day (decision 0260), so the two pictures read alike.

## What else we considered
- **Replaying Stock in and out by the day they happened.** It would put a late-typed Stock out on its real day, but
  a stocktake, a deleted batch or a batch typed straight in has no such day, and replaying would have to guess the
  order of things the records never ordered. The saved day is exact.
- **A line joining the dots.** An amount stays the same between changes and jumps on the day of one; a sloping line
  would suggest stock draining away between days.
- **Converting older days after a unit change.** Tins and packs are not always a clean factor; decision 0163 keeps
  saved amounts in their own unit, so the picture does too.
- **The Keep at least each day had then.** It is not kept day by day; today's is used, and the page says so.

## What this costs us (the downsides)
- A Stock out typed in late shows on the day it was typed, not the day it happened, so a week's use typed on
  Sunday looks like one drop on Sunday. The page says this in a sentence.
- The Keep at least line is today's, so an older day may be marked below a level the household set later.
- Amounts changed before the history began (an item carried over from before batches) start from the first change
  the history has.
- After a unit change, the picture starts again with too few days until two days in the new unit are recorded.

## How hard it is to undo
Easy. Remove `[tables.items.level]` from Household stock and the card disappears; nothing new is stored.

## We should revisit this if
- Households are misled by late-typed entries, and ask for the day it happened instead.
- Households ask for the Keep at least as it was on each day.
