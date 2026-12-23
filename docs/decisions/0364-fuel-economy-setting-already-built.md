# 0364. Fuel economy as a household setting: already built, recorded here

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** Decision (User 1): 20 Dec 2026, "Choose per household, litres per 100 km to start"; built by 0322.
- **Builds on:** 0322, 0197.

## In plain words
Nothing changes for a household. The BACKLOG answer (fuel economy chosen per household, litres per 100 km to start,
miles per US gallon for a US household) was checked against the code and is **already built**.

## What was found
- `settings.HOUSEHOLD_CHOICES["fuel_economy"]` offers L per 100 km, km per L, miles per US gallon and miles per UK
  gallon; `household_choice` starts at L per 100 km, and miles per US gallon in the United States.
- It is asked in Settings only while Fuel put in is loaded (`web/setup.py`), and Fuel and distance draws its third
  chart in the chosen unit (0322).
- The one difference from the wording of the answer: the gallon is split into US and UK (0322 explains why), a
  superset of "miles per gallon".

## What we chose
No code change. This record only ties the BACKLOG row to 0322 so the row can be marked done.

## What this costs us (the downsides)
None beyond 0322's.

## How hard it is to undo
Not applicable: nothing was changed.

