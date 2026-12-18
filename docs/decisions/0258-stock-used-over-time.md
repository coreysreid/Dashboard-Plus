# 0258. Stock used over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0124 (bars over time), 0128 (Spent per month), 0163 (a Stock out keeps the unit it was saved in),
  0215 (Compare two measures), 0257 (harvests over time)

## In plain words
Household stock knew every Stock out marked **used**, but the only picture of it was today's count. Now each Stock
item's page draws **Used per week** (or per month): how much of that item the household marked used, in the unit
saved on each Stock out, one unit at a time and never converted. Thrown away, expired, given away, returned and
stocktake corrections are not use, so they are left out, and the page says so. A week with nothing written down says
"nothing recorded", never that nothing was used. Analysis offers it too, so a household can look at whether its use
of something went up or down.

## What we chose
A second `[[tables.movements.bars]]` declaration in Household stock, after Spent: per item, the sum of Amount in the
Stock out's own Unit, only where Reason is Used, by week first and by month, with the verb "used" and a caveat. No new
code.

## Why
How fast a household goes through an essential is what days of cover rests on, and the records were already there.
Seeing it week by week shows a change in use before the shelf runs out.

## What else we considered
- **Counting thrown away and expired as use.** They leave the shelf, but a household asking "how fast do we use rice"
  does not mean the bag that went off; those already have their own count on Month by month.
- **Stocktake "fewer than recorded" as use.** It is often unrecorded use, but it lands on the day of the count, all
  at once, and would draw a false spike.
- **A rate a day next to days of cover.** That is a forecast; the bars show what was written down and leave the
  reading to the household.

## Downsides
- Use that was never recorded as a Stock out, which a stocktake later corrects, is missing from the bars.
- An item whose unit was changed shows its older Stock outs under the older unit, separately (0163).
- Noticed in your records now checks every Stock item's use too, so Home asks the database one more question
  (56 in the large test household; its ceiling goes from 55 to 60, still not growing with the household).

## How hard to undo
Easy. Remove the declaration; nothing new is stored.

## Revisit if
- Households ask for use across a category, or for stocktake corrections to be shown beside the bars.
