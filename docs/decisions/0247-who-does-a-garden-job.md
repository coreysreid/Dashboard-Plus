# 0247. Who usually does a garden job

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0076 (Vegetable garden), 0063 (Home care's who does it), 0115 (optional links between modules)

## In plain words
Home care jobs could say who usually does them; garden jobs could not, which the backlog listed as "not yet". Now a
garden job has **Who usually does it**, one of the household's People, shown on the jobs list and the printed Garden
plan. A garden works without People, so with People switched off the form says "You can choose who usually does a
job if you switch on People. You can save this job without one." and a person already chosen is kept as it was.

## What we chose
1. **An optional link to People.** `optional_requires = ["people"]` in the garden's module.toml and a
   `who_does_it` link with `on_delete = "clear"`, the same as Home care: deleting a person keeps the job and leaves it
   blank. The 0115 machinery hides the picker, keeps a saved choice and gives the household's own words.
2. **On the Garden plan sheet, the name only.** Home care's sheet also prints the person's phone, because a
   tradesperson is often called about a job. A garden job is usually done by someone at home, and a phone through an
   optional link adds a case the sheet has never printed, so the name is enough.
3. **No reminders by person.** Things to do and the calendar stay as they were; nothing says whose turn it is.
4. **The Smith example's "Check bed ties" names one of the children,** so a demo shows the field filled in.

## Why
It closes a gap the household was told about, uses only machinery already shipped, and matches how Home care works,
so the two kinds of job read the same.

## What else we considered
- **Making Garden require People.** Simpler, but it would switch on People for a household that only wants a
  garden list. Refused, as for Utilities in 0115.
- **Several people per job.** Home care has one; a note covers "we take turns".

## Downsides
- One more field on the job form.
- A household with People off cannot see who a saved job names until it switches People back on.

## How hard to undo
Easy: a new migration can leave the column unused and the labels can drop it; saved choices would stay in the
database.

## Revisit if
Households ask for a garden job's phone on the sheet, or for more than one person on a job.
