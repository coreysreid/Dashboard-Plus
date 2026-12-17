# 0241. First aid kits checked by the date chosen

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0163 (Record a check on a first aid kit), 0238 (Home care keeps the date a job had), 0240

## In plain words
What your records did now says how many of the month's first aid kit checks were done on or before the Check again
by date the kit had. Record a check moves that date on to the next one, so the check now keeps the old date as
*Was due by*, the same way Home care's Mark done does since 0238.

## What we chose
1. **Kit checks gain *Was due by*** (`due_by`, Medical migration 0003), filled by Record a check from the kit's Check
   again by before it is changed. It shows on the Kit checks form so it can be corrected, and stays blank for checks
   added by hand and for every check saved before this change.
2. **One `in_time` declaration** on Kit checks against `due_by`, with 0238's rules and words.

## Why
0240 left kit checks for later because the date they were set against was not kept. It is the same question as Home
care jobs, and the same fix.

## What else we considered
- **Reading the previous check's Check again by.** It would pair checks in order and go wrong when one is added by
  hand or deleted; a kept date is plain.

## Downsides
- Checks recorded before this change are not counted until someone fills in the date.
- One more date on the Kit checks form, beside Check again by; the help says which is which.

## How hard to undo
Easy. Remove the declaration; the column can stay unused.

## Revisit if
- People mix up Was due by and Check again by on the form.
