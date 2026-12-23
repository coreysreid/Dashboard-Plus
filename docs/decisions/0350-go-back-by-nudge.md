# 0350. An optional "Go back by" nudge on Needs attention

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** User 1 (that it is wanted); Claude (how it is built, delegated by User 1)
- **Builds on:** 0181 and 0209 (Go back by was a saved date that "reminds no one": this replaces that sentence), 0348 (an optional count, chosen in Settings), 0183 (a pressed button with Undo), 0120, 0121 and 0123 (private health lists show only counts until Show)

**Decision (User 1):** "Go back by... nudge sounds helpful" (18 December 2026): an optional private nudge on Needs attention a few days before the date, dismissal remembered.

## In plain words
Settings has a choice, **Remind me before Go back by**: off, 2, 3 or 7 days. It is off until chosen, and only offered while the
Doctor and other visits module is switched on. When it is on, Needs attention shows one calm line such as "2 visits to go
back to soon", and "1 visit's Go back by day has passed" for a date that has gone by. It never names a person, a clinic, a
reason or a date, and it links to the Visits list, which stays closed until **Show**. Nothing is shown when the count is zero.
**Dismiss** puts the line away, with **Undo**; it comes back only if a Go back by date is edited.

## What we chose
1. **A household choice, `go_back_days`, off by default** (`off`, `2`, `3` or `7`, in Settings beside the planned-doses choice).
   "A few days" is a Project decision: 3 days is the suggested choice and the household can change it. With it off nothing is worked out.
2. **What is counted:** visits not deleted with a Go back by date that is today, past, or within the chosen days. A blank or
   unreadable date is not counted. A visit whose date is far ahead is not counted yet.
3. **`watch.go_back_soon(conn, registry, today, days)` returns only two numbers** (soon, passed). Only the Needs attention page
   calls it. Home, the My views tile of Needs attention, helpers and connections, sheets and the export do not read it, so
   a private health list that has not been answered for sharing is counted for no one else.
4. **Dismiss is remembered per visit** in a household setting (`household.go_back_dismissed`: visit number and the date that
   was dismissed, no names), not a new table, so there is no migration. A dismissal counts only while the visit still has that
   same date, so editing the date brings the visit back. A deleted visit's entry is ignored, and Undo or a second Dismiss
   of one is harmless.
5. **Two no-script buttons** (`POST /attention/go-back/dismiss` and `/undo`, with the session check), like Stop telling me about this one (0183).
6. **Words:** the Go back by help in the list and the Help line say it "can show a count on Needs attention if you choose".

## Why we chose it
- User 1 asked for it, as an option, and a count is the smallest thing that is useful. A number cannot say who saw whom, or why.
- Keeping it off the shared cards and the API keeps the private-until-Show rule (0120, 0121, 0123, 0141).
- A setting avoids a new core migration for a tiny amount of state, and survives a backup and restore with the settings.

## What else we considered
- **Naming the visit or the date.** Refused: names plus a health visit on a screen anyone may see is what Show protects.
- **A per-visit line with its own Dismiss.** Lost: it would list visits and give the list away; one count with one Dismiss is calmer.
- **A new core table for dismissals.** Lost for now: more to migrate and test for no gain at this size.
- **Putting the line on Home and in the My views tile.** Not asked for; Home is unchanged.

## What this costs us (the downsides)
- Whoever opens Needs attention learns that a visit is waiting to be gone back to, though not whose or why. That is why it is off until chosen.
- Dismiss puts away every visit counted at that moment, not one at a time.
- A restore of an older backup can bring back a dismissal or lose one, as any setting does.

## How hard it is to undo
Easy. Choose Off in Settings (the saved choice is ignored when Visits is off), or remove `go_back_soon`, the line in
`attention.html`, `web/go_back_pages.py` and the `go_back_days` choice. The stored dismissals are one setting and harmless.

## We should revisit this if
- Households want the line on Home or per person, or want to put away one visit at a time.
