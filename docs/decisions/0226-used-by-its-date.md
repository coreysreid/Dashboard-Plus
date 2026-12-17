# 0226. Used by its use-by date, worked out from records

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.4 (wins computed from records, items rotated before expiry), 0160 (a use is never taken
  from a later batch), 0185 (monthly counts), 0222 (wins written down), 0223 (What your records did)

## In plain words
What your records did now has a part called **Worked out from your records**. With Stock on, it says how many of the
month's Stock out entries marked used were used on or before the use-by date of the batch they came from, and how
many after: "2 of 3 entries on or before the use-by date of the batch it came from; 1 entry after it." An entry whose
batch had no use-by date is said apart and never counted either way. **Show the entries** lists each one with its
date and use-by date, so the number can be checked.

## What we chose
1. **A declaration any list can use**, `[[tables.<name>.in_time]]`: `key`, `title`, `when` and `where` exactly as for
   a monthly count (0185), `by` naming a date column of this table or, through `link`, of the record it points at,
   and `entry` for the words. It is checked when the module loads; a private or health list, a private column or a
   `by` that is not a date is refused. Stock declares one: used, by the batch's `expires`.
2. **Facts about entries that exist, not about the month.** It does not wait for "every entry is in", because it
   says nothing about what wasn't recorded, and it is never compared with the month before.
3. **On the day counts as by it.** A use on the use-by date itself is on or before it.
4. **No score.** It never calls a month good or bad, never says "waste avoided" and never adds amounts, because two
   tins on one entry is one entry.

## Why
User 1 felt the dashboard read like a spreadsheet. DESIGN 10.4 lists "items rotated before expiry" for this page and
wins "computed from records, with the basis shown". Stock already knows which batch each use came from (0160), so
this needs no new typing.

## What else we considered
- **Saving it as a proposed win to confirm.** A confirmed win needs words only the household can give; this is a
  plain fact the records already show.
- **Counting amounts instead of entries.** Units differ across items and batches; counting entries never converts.
- **Waiting for "every entry is in".** Needed for a count that could read 0 for an empty month, not for this.

## Downsides
- A household that picks the batch by hand can make the number say what it likes; it reflects what was recorded.
- The page's words name a use-by date, so a second `in_time` with another kind of date would need its own words.

## How hard to undo
Easy. One declaration in Stock, one checker, one function in `outcomes.py` and one part of the page.

## Revisit if
- A second list wants `in_time` with a date that is not a use-by date (add words to the declaration), or
  households say the after count feels like a judgement.
