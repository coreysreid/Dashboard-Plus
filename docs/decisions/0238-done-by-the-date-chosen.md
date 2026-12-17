# 0238. Jobs and routines done by the date chosen

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0091 (Home care's Mark done), 0107 (Routines keep the planned date), 0226 (the first win worked out
  from records, `in_time`)

## In plain words
What your records did already says how many things marked used were used by their use-by date. Now it says the same
for jobs around the home and for routines: of a month's Home care work, how many were done on or before the Do again by
date the job had, and of a month's routines marked done, how many were on or before the date each was planned for.
Home care did not keep that date, because Mark done moves it on to the next one, so Mark done now keeps it in the Work
done entry it adds.

## What we chose
1. **Home care keeps the date the job had.** Work done gains *Do again by, at the time* (`due_by`, module migration
   0003). Mark done fills it from the job's Do again by date before setting the next one, the same way Routines keeps
   *Was planned for*. It shows on the Work done form so it can be corrected, and stays blank for work added by hand
   and for every entry saved before this change. Nothing is filled in for past work.
2. **Two new `in_time` declarations.** Home care: every Work done against `due_by`. Routines: every time marked done
   against `planned_for`; a skipped time is never counted, because skipping is the household's choice.
3. **The module names the date.** `in_time` gains a required `words` setting (`against`, `date`, `short`), so the
   page says "the Do again by date the job had" or "the date it was planned for" instead of Stock's use-by wording.
   Stock declares its old words, so its page reads as before. The note under the section now says "anything never
   entered" rather than "food".
4. **Same rules as 0226.** On the day counts as by it; an entry with no date is said apart and never counted either
   way; every entry is listed with its dates; no judgement words.

## Why
"Did we do the jobs when we said we would?" is one of the computed wins the plan asks for, and the records already
hold both dates for Routines. For Home care the date was lost the moment Mark done chose the next one; setting a Work
done against the job's *current* date would compare it with the next date, which is wrong.

## What else we considered
- **Reading the date from the job's change history.** Possible, but slow and fragile when a job is edited by hand
  between completions; a kept date is plain and can be checked on the entry itself.
- **Filling in past Work done from history.** It could guess wrong without saying so; blank and said apart is honest.
- **Counting skipped routines as not done.** A skip is a choice, never a miss (0107).

## Downsides
- Work recorded before this change, or added by hand, is not counted until someone fills in the date.
- One more field on the Work done form.
- A household that sets a Do again by date far ahead always looks "on or before"; the page never calls that good.

## How hard to undo
Easy. Remove the two declarations to hide the sections; the `due_by` column can stay unused. `words` is a small
checker rule.

## Revisit if
- Households want Garden jobs or vehicle dates counted the same way.
- People are confused by work with no date being said apart.
