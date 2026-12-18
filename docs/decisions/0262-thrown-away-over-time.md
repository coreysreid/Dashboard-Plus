# 0262. Thrown away or expired over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0124 (bars over time), 0163 (a Stock out keeps the unit it was saved in), 0185 (month by month),
  0258 (Stock used over time)

## In plain words
Each Stock item's page already drew how much was marked **used** each week or month. Now it also draws **Thrown away
or expired**: how much of that item left the shelf because it went off or past its date, in the unit saved on each
Stock out, one unit at a time and never converted. Given away, returned and stocktake corrections are left out, and
the page says so. A household can see whether it keeps buying more of something than it gets through before it
spoils. Analysis offers it too.

## What we chose
A third `[[tables.movements.bars]]` declaration in Household stock, after Used: per item, the sum of Amount where
Reason is Thrown away or Expired, by week first and by month. To say "either of these two reasons", a bars `where`
may now give a list of different choices (`where = { reason = ["thrown_away", "expired"] }`), which becomes
`reason IN (?, ?)`. A single choice works as before. A list needs at least two choices, each a real choice and none
repeated; anything else is refused when the module loads.

## Why
Food going off is money and effort lost, and the records were already there. Week by week, a rise shows before the
next shopping trip, so a household can buy less or use it sooner.

## What else we considered
- **Two charts, one for thrown away and one for expired.** Both answer the same question, so two pictures would
  split one story and double the reading.
- **A new reason "wasted" in place of the two.** That would change what households already recorded.
- **Letting `where` take any SQL condition.** More than a module needs, and harder to check when it loads.

## Downsides
- Food thrown away without a Stock out is missing from the bars.
- Noticed in your records may check one more chart per Stock item, so Home can ask the database one more question
  (still under its ceiling of 60 in the large test household, and not growing with the household).

## How hard to undo
Easy. Remove the declaration; a list in `where` can stay, as nothing new is stored.

## Revisit if
- Households ask for waste across a category, or in money where a price was typed.
