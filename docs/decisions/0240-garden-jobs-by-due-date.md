# 0240. Garden jobs done by their Due on date

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0075 and 0129 (Garden's Mark done and Done on), 0238 (jobs and routines done by the date chosen)

## In plain words
What your records did now says, for Vegetable garden too, how many of the month's garden jobs marked done were done
on or before the Due on date the household chose, and how many after. A job with no Due on date is said apart and
never counted either way, and a job not yet done is never counted.

## What we chose
1. **One `in_time` declaration on Garden jobs:** entries marked done, by Done on, against the job's own Due on.
   Unlike Home care (0238), a garden job is one record that is done once, so its due date never moves on and nothing
   new needs keeping.
2. **The same rules and words as 0238**: on the day counts as by it; every entry listed; no judgement words.

## Why
It is the same question a household asks of Home care and Routines, and Garden already holds both dates.

## What else we considered
- **Kit checks (Medical).** A check keeps the next date chosen, not the date the kit had; it would need the date
  kept first, as 0238 did for Home care. Left for later.
- **Vehicles and bills.** Their dates are renewals, not jobs done; "done by" would read oddly.

## Downsides
- A Due on date changed after the job was done is the one compared.

## How hard to undo
Easy. Remove the declaration from `modules/garden/tables.toml`.

## Revisit if
- Kit checks should be counted the same way.
