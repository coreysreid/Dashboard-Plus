# 0347. A pet's treatment plan, working like the Medicine plan

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (that pets' treatments get a plan); Claude (how it is built, delegated by User 1)
- **Builds on:** 0184 (the medicine plan; its open question 1), 0329 (Not needed this time, Mark as missed, the dose window), 0145 and 0301 (health lists ask first and are never given to helpers), 0120 to 0123 (private lists, Show)

**Decision (User 1):** a plan for pets' treatments is "fine" (18 December 2026, answering 0184's open question 1).

## In plain words
A household can write a plan for a pet's treatment (worming, flea, heart tablets and so on): which treatment, the times
of day, the days of the week if not every day, a start date and an optional end date. A pet's page gets **Record a
treatment**, and the **Treatment calendar** and the day's page show the planned times beside what was recorded. It works
exactly like the plan for a person: a planned time with nothing written down near it says **Not recorded yet**, never
"missed", unless someone presses **Mark as missed**; **Not needed this time** and **Undo** are there too, and each plan has
its own hours either side that count (two to start). It is kept as private as a pet's other health details: counts only
until **Show**, kept on this computer until the household answers the sharing question, never on Home, a sheet, the
export or a helper's list.

## What we chose
1. **One new optional module, `modules/pet_treatment_plan/`** (requires People and Pets) with three private health lists:
   **Pet treatment times** (the log: pet, one of that pet's own treatments, when, who gave it, an optional private
   amount), **Pet treatment plans** and **Pet planned times marked**. The plan's and the marks' columns match 0184 and 0329.
2. **The existing machinery is reused, not copied.** The log declares `daily` and `calendar` like Medicine doses, grouped
   by treatment, and the plan declares `plan` with the same `window` and `marks`. `plans.py`, the day page's three
   buttons (`POST /daily/<list>/plan`), the calendar's ◇ marks and the private counts-before-Show rules read it with no
   change to how a time is matched or marked.
3. **One small core change:** the `plan` section's `log` may now name a table of the module's own, not only of a module
   it requires, so one module can hold the log and its plan.
4. **Wording follows the subject.** Before Show a pet's page says "this pet" and "Pet 1" (not "this person" and
   "Person 1"), the legend says "Planned in this pet's treatment plan", and after Show a treatment is named by its own name
   (a pet's treatment name is not private text, unlike a medication detail).
5. **Why a new log:** Treatments given (in Pets) keeps only a day, and **Record it given** moves **Give again by**. A plan
   with times of day needs a time to meet, so **Record a treatment** here writes a time and changes no date, and nothing
   is copied between the two lists.
6. **Opt in and off-able.** The module is in the Garcia example with no plan; a household that writes none sees no change.
   Helpers cannot read, suggest or bring in any of the three lists (tests updated: 0301, 0305).

## Why we chose it
- User 1 said yes, and a pet's regular treatment is the same shape as a person's medicine: a household copies a time from
  a pack or a vet's note and wants it shown back without advice.
- Reusing the calendar, the day page and the marks keeps one set of rules to get right for private health history.

## What else we considered
- **Planning against Treatments given.** It has only a day, so a planned 8:00 am and 8:00 pm could not be told apart, and
  the window in hours means nothing. Lost.
- **Adding a time column to Treatments given.** It would have changed an existing list, its Record it given action, its
  calendar, bars and Bring in, for every household. Lost.
- **Copying the plan code for pets.** Lost: two copies of the "never missed unless a person says so" rule would drift.

## What this costs us (the downsides)
- A household that wants both a planned time and the Give again by date records a treatment twice (here, and Record it
  given in Pets). Nothing joins them.
- Three more lists appear in the household's list of lists and on the sharing page, empty and labelled optional.
- The pet's treatment names are not hidden before Show in the plan's own form (they are not private in Pets either).
- Plans for pets are not on Things to do, Needs attention or Home.

## How hard it is to undo
Easy. Switch the module off in Settings (the entries stay saved), or delete `modules/pet_treatment_plan/`. The core change
(a plan's log in its own module) is one condition in `modules.py`.

## We should revisit this if
- Households record the same treatment in both places often enough that one list should feed the other.
- A pet needs a plan with times that do not fit a typed list (every 6 hours, only with food).
