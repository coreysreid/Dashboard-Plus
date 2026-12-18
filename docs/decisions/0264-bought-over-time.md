# 0264. Stock bought or added over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0124 (bars over time), 0163 (a Stock out keeps the unit it was saved in), 0258 (Stock used over time),
  0262 (thrown away or expired over time)

## In plain words
Each Stock item's page now draws **Bought or added** per week or month as well as Used and Thrown away or expired:
how much of that item came in, in the unit saved on each Stock in, one unit at a time and never converted. With the
three side by side, a household can see whether it buys rice faster than it uses it, or buys more just before some
goes off. Stocktake corrections are left out, and the page says so. Analysis offers it too.

## What we chose
A fourth `[[tables.movements.bars]]` declaration in Household stock: per item, the sum of Amount where Reason is
Bought or added, by week first and by month, with the verb "bought or added" and a caveat. No new code.

## Why
How much comes in is the other half of how fast an item goes, and the records were already there. It is the plainest
way to spot buying more than gets used.

## What else we considered
- **One chart with what came in above the line and what went out below.** Clearer at a glance, but the bars drawing
  has one series, and in and out can be in different units.
- **Counting stocktake "more than recorded" as bought.** It is a correction on the day of the count and would draw a
  false spike.

## Downsides
- A purchase never recorded as a Stock in is missing.
- Noticed in your records checks one more chart for Stock items, so Home asks the database a few more questions: 142
  statements in the speed test's household, so that page's loose ceiling goes from 140 to 150. It does not grow with
  the number of items.

## How hard to undo
Easy. Remove the declaration; nothing new is stored.

## Revisit if
- Households ask for in and out drawn together on one chart.
