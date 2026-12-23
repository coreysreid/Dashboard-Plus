# 0349. Changing a plan's dose or times from a day on

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (that a plan changes when the dosing changes, and how: end it and write a new one); Claude (how it is built, delegated by User 1)
- **Builds on:** 0184 (open question 4, earlier days), 0329 (the marks and its "Not built here"), 0347 (pets' plans)

**Decision (User 1):** "if the dosing changes then the plan changes" (18 December 2026). Recorded in the Backlog as: when dosing
changes the person ends the plan and writes a new one, with no dated versions.

## What existed, and what was missing
- Editing a plan's times, amount or window in place already worked, but it re-read **every** day the plan covers, so earlier
  days quietly showed the new times and a mark on an old time was orphaned (0184's downside, 0329's downside).
- "Ending a plan to write a new one" was named in 0329 as not built. Nothing did it in one step, said so, or could undo it.

## In plain words
A plan's page has **Change the dose or times from a day on**. You write the new times, days and amount and choose the day
they start (today or later). Dashboard Plus ends the plan so far on the day before and starts a new one from that day with
your new words, keeping the same person or pet, medicine and window. Earlier days, and every **Not needed this time** or
**Marked as missed** on them, stay exactly as they were. The page says so in one line, says how many marks on later times of
the earlier plan stay saved with it, and offers **Undo this change**. It works for the Medicine plan and for a pet's
treatment plan (0347).

## What we chose
1. **A new page and two presses** (`/plan/<list>/<id>/change`, and `.../undo-change`), for any list with a `plan` section.
   It shows nothing private: it names no medicine and prefills nothing, so it needs no Show. The link sits on the plan's
   own page, before and after Show.
2. **The first day** must be today or later and after the plan's first day, and not after its end date (otherwise the
   words say why and nothing changes); earlier days are never rewritten. A blank window keeps the plan's own hours.
3. **One step, all or nothing:** the earlier plan's end date and the new plan are saved together.
4. **Undo** puts the earlier plan's end date back and removes the new plan, and is refused (with nothing changed) once the
   new plan has been edited or marked, or the earlier plan's end date was changed, since.
5. **Marks stay put.** A mark belongs to the plan it was made on. A mark on a time of the earlier plan on or after the first
   day stays saved with that plan and is no longer shown; the line says how many.
6. **Edit stays** for correcting a typing mistake in place; the Help page says which to use.

## Why we chose it
- It is what User 1 described, in one step, without dated versions of a plan.
- Earlier days keep the plan that applied then, so the calendar tells the same story a week later.

## What else we considered
- **Dated versions of a plan** (each change a row in a version list): refused by User 1's answer.
- **Moving marks to the new plan when its times match.** Lost: it guesses that the same time means the same dose.
- **A first day in the past.** Lost: it would rewrite what earlier days showed, the thing this avoids.

## What this costs us (the downsides)
- The change page cannot prefill the old values (they are private), so the new times are typed in full.
- A change leaves two plan rows in the Medicine plans list, the older one with an end date.
- A mark on a later time of the earlier plan is saved but no longer shown anywhere but its own list.

## How hard it is to undo
Easy. Delete `web/plan_change.py` and its template and link; saved plans stay as they are.

## We should revisit this if
- Households want a past first day (a change that began days ago) or to carry marks across.
