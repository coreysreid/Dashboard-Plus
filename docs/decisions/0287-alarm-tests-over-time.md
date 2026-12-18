# 0287. Alarm and safety equipment tests, counted as bars over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0054 (Home layout), 0124 (bars over time), 0129 (done days from a record's history), 0131 (services
  done per month)

## In plain words
The Alarms and safety equipment list now links to **Tests done** per month or week: one bar each, counting the days
an alarm, extinguisher or other piece of equipment was written down as tested, every one together. It reads the
same days as the Alarm test calendar: Last tested, and each earlier date it was moved on from.

## What we chose
One `[[tables.equipment.bars]]` declaration with `history = true` and no `per`, like Vehicle services' Services done
per month (decisions 0129, 0131). It uses the bars code every other module uses; no new code. The module goes to
version 1.2.0.

## Why
User 1 wants each list's records to be seen, not only read as rows, and graphing comes first in the plan. The
calendar shows one month at a time; bars show a year of testing at once.

## What else we considered
- **One chart per alarm.** Bars per record need a dated list that links to it; alarms keep only Last tested, so
  per-alarm bars would need a new Tests done list first.
- **Counting battery changes too.** Battery changed is a different act; mixing them would make the bars mean less.

## Downsides
- A date typed back to an earlier one is a correction and never counts, as on the calendar (decision 0129).
- A month with no bar only means no test was written down; the page says so, and never calls it missed.

## How hard to undo
Easy. Remove the declaration; nothing is stored.

## Revisit if
- Households ask for each alarm's own tests over time, or battery changes drawn as well.
