# 0236. Running low kept each day

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.4 (a win computed from records, such as "no stock-outs this month"), 0235 (days of cover
  kept when Home is opened), the Running low watch on Household stock

## In plain words
Home lists what is running low today, but nothing remembered yesterday's list, so a month could not say how often
the household ran short of something. Now, each day Home is opened, the Running low list is kept: how many things
were below their minimum, how many had none left, and which things they were. What your records did says, for the
month shown, "In December 2026, something was below its minimum on 2 of the 3 days kept, and something had none left
on 1 of them", and names up to three things that were on the list most often, each linked to its page.

## What we chose
1. **One new core table, `core__low_kept`** (migration 0019): one row per local day, the day's last state. It keeps
   the two counts and the records by table and id only, never names or amounts; names are looked up when shown, so a
   rename shows the new name and a deleted thing is left out of the names (still counted in that day's number).
2. **Kept when Home is opened**, from the same Running low list Home shows, only while some list declares a
   `running_low` watch (Household stock does). A day with nothing low is kept too, so "nothing was below its
   minimum" can be said; a day the dashboard was not open is unknown.
3. **"None left"** is a quantity of 0 or less on that day, read with the list.
4. **Plain counts in words**, never "good", "bad" or "missed", with the number of days kept always said.

## Why
DESIGN 10.4 lists "no stock-outs on the essentials list this month" as a win worked out from records. Rebuilding
past stock levels from Stock in and out is unreliable (counts typed over in a stocktake, batches whose start is
unknown), so the honest way is to keep what Home showed each day, as 0235 does for water.

## What else we considered
- **Working each past day out from Stock in and out.** Wrong without saying so after a stocktake (0230, 0235).
- **Calling a month with nothing low a win.** That is a judgement the household can make; the page gives the counts.
- **Keeping how much was left.** Not needed for the counts, and the less copied the better.
- **Keeping names.** A renamed or removed thing would keep its old name in a hidden table.

## Downsides
- A day when Home was not opened has no state, so a month can look calmer than it was; the page says how many days
  were kept.
- A thing deleted since is counted but not named.
- Months before this version have nothing.

## How hard to undo
Easy. Stop calling `outcomes.keep_low`; the table can stay or be dropped by a later migration. Nothing else depends on
it.

## Revisit if
- Households want an "essentials" list of their own, so the month speaks of those only.
- Households want the kept days drawn as a chart, or in Export my records.
