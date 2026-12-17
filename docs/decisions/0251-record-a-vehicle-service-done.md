# 0251. Record a vehicle service done

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0058 (Vehicles), 0163 (one-save actions such as Record a check), 0238 and 0241 (keeping the date a
  job had, for What your records did)

## In plain words
A vehicle service or check (such as Routine service for the family car) now has a **Record it done** button, like a
first aid kit's Record a check. One save writes down the day it was done and any note, sets Last done, and asks when
the next one is due; Undo puts it all back. Each time is kept in a new list, **Services done**, and shown on the
service's own page, newest first. Things to do offers the same button. What your records did then says how many of a
month's services were done on or before the date the service had, and how many after.

## What we chose
1. **A `services_done` table** (service, Done on, notes, Was due by), added by a new module migration, and an action
   on `services` declared the same way as Medical's Record a check: `adds` with `copy = { due_by = "next_due" }`,
   `latest` into Last done, and `next_date` into Service or check by.
2. **The next date is the household's own.** The question has no repeat: a service book or mechanic sets it, and
   nothing is worked out from the last one (0058).
3. **One `in_time` win** on Services done by Was due by, with the same rules and words as 0238; an entry with no date
   is said apart and never counted.
4. **The calendar and bars stay as they are**, reading Last done and its history, so nothing already drawn changes.

## Why
Before, a household had to open Edit and change two dates by hand after a service, with nothing kept but the newest
date. One press that keeps a dated history is what Home care, Garden and Medical already offer, and it gives Vehicles a
win worked out from records.

## What else we considered
- **Ask for the odometer reading.** Odometer readings belong to Vehicle running log, which may be switched off; a
  note can hold it for now.
- **Draw the calendar and bars from Services done.** Earlier services kept only in Last done's history would then
  disappear from the charts.

## Downsides
- An earlier time added straight into Services done is not on the Services done bars, which read Last done.
- Two places say "Services done": the list and the bars. They count the same presses.

## How hard to undo
Moderate. The action and the win are declarations; the table holds the household's entries, so removing it would
need a migration that keeps them somewhere.

## Revisit if
- Households want the odometer asked for when Vehicle running log is on, or the charts drawn from Services done.
