# 0280. Wins written down, as bars over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0222 (What our records did), 0124 (bars over time), 0128 (bars of a whole list)

## In plain words
What our records did kept each win in a list and counted a month once the household said every win was in. Now the
list has a picture too: **Wins written down per month**, or per week, one bar for each, with the same table under
it. It counts wins only. How much each one saved is never added up, because the amounts are typed in different
units.

## What we chose
One `[[tables.wins.bars]]` declaration on the whole list, with no `per`: `measure = "count"` by the win's day, by
month or week, and a caveat that only the wins written down are counted and no amount is added up. It uses the bars
code every other module uses; no new code. The module goes to version 1.1.0.

## Why
User 1 wants to see results, and said the first version "felt like an excel sheet". Wins are the household's own
record of its records helping, so they are the first result worth seeing over time. Counting needs nothing guessed.

## What else we considered
- **Bars of the amounts.** Amounts are in units the household types (AUD, hours, meals), so adding them would mix
  units, and a win without an amount would look like nothing. Month by month already adds amounts within one unit.
- **A bar for each kind of win.** Bars can only be grouped by a linked list, not by a choice, and four thin charts
  of a few wins each say less than one.

## Downsides
- A month with no bar only means nothing was written down; the page says so, as every bars page does.

## How hard to undo
Easy. Remove the declaration; nothing is stored.

## Revisit if
- Households ask to see each kind of win, or to see amounts in one unit over time.
