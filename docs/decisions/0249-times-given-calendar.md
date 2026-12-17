# 0249. A calendar and bars for a pet's treatments given

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0119 (calendars), 0124 (bars over time), 0121 (a blank day is never missed), 0163 (Record it given),
  0245 (bringing earlier treatments in)

## In plain words
User 1 wants to track pets' medication visually. People's doses had a Dose calendar and bars; a pet's Treatments
given were only a list. Now each treatment or medicine's own page (such as Flea and tick for Rex) has a **Times given
calendar**: the month as a grid with ● on each day it was given, a legend and the same days in words. Under it, **Times given per month** (or per week) draws one bar for each period.

## What we chose
1. **Declared only.** A `calendar` (per treatment, `show = "one"`) and `bars` (count, by month or
   week) on `pets.given`, with no core change. Both read the dates the household wrote down.
2. **On the treatment's page, not the pet's.** A declared calendar belongs to the record its rows link to; the pet is
   one more step away. One calendar per treatment also keeps two medicines from looking like one.
3. **Never "missed".** As everywhere since 0121, a blank day only means nothing was recorded. Nothing says how often
   it should be given.
4. **No due mark.** A calendar with `due` also joins Things to do's Calendar, which draws whole lists (Routines,
   Vehicles, Garden and others), not one calendar per treatment; a treatment's Give again by date already shows in
   its own page's summary.
5. **Not private.** Treatments given are a health list (0145), which waits on the household's sharing answer, but the
   treatment's name and days are already on its page; a calendar shows nothing more.

## Why
It is the visual medication record User 1 asked for, for pets, using pieces already tested on people's doses,
routines and feedings.

## What else we considered
- **Show the Give again by date on the calendar (`due = true`).** It would also put pet treatments on Things to do's
  Calendar, which has no way yet to draw a calendar kept per treatment. A later change could add one.
- **One calendar on the pet's page with every treatment.** Needs a calendar that reaches through two links; a later
  core change if households want it.
- **A dot chart of the amount given.** The dose is free text, so there is nothing safe to draw.

## Downsides
- A household with many treatments for one pet looks at each treatment's page in turn.

## How hard to undo
Easy: remove the two declarations.

## Revisit if
Households ask to see every treatment for one pet on one calendar.
