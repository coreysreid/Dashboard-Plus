# 0185. Month by month: a count only after the household says every entry is in

- **Status:** Accepted
- **Date:** 2026-12-11
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** `docs/DESIGN.md` 10.4 (outcomes), 0124 and 0129 (bars over time; an empty period is never called
  missed), 0151 (a week counted only once a person checks it complete), 0120 and 0145 (private and health lists)
- **Acts on:** Lane B's `workbench/drafts/outcomes/` (NOTES.md "Completeness", METRICS.md comparison rule 2,
  ACCEPTANCE.md checks 1, 3 and 10), cut down to its first honest stage

## In plain words
A new page, **Month by month** (one quiet link near the bottom of Home), shows three counts from lists that already
exist: **Thrown away or expired** (Stock), **Home care jobs done** and **Garden jobs done**. A month shows its number
only after the household has said "every entry is in" for dates that cover the whole month. Until then it reads
**"Not counted yet: you haven't said every entry is in"**, never 0. Once they have said it, an empty month really does
read "0 entries". They can **Take this back** (the months go back to "not counted yet") and **Undo** either press.
There are no scores, streaks, targets, comparisons or words like "better" or "saved".

## What we chose
1. **A checked declaration.** A table may declare `[[tables.<name>.outcomes]]` in its `tables.toml`: `key`, `title`,
   `when` (a date column), optional `where` (choice columns with one or more choices, or a yes/no column with true or
   false), `every` (the words in "You said ... is in") and `entry` (singular, plural). `core/modules.py`
   (`_check_outcomes`) refuses a private or health list, a private column, an unknown choice, a date-and-time or
   missing date column, or a repeated key, in plain words, so the module does not load. No migration of the module is
   needed: nothing is added to its tables.
2. **The three counts declared now.**
   - Stock, `movements`: entries with reason **Thrown away** or **Expired**, by Date. Each entry counts once (two tins
     on one entry is one entry); amounts are never added, so litres and tins are never mixed. Used, Given away and
     the rest are not counted (Lane B check 3).
   - Home care, `work_done`: each Work done entry by its Done on date.
   - Garden, `jobs`: jobs with **Done** ticked, by their Done on date. A job marked done before Done on existed has no
     date and is not counted; it is never given a guessed one (as 0129 says).
3. **Complete-through, stored once for every count.** Core migration 0016 adds `core__complete_through`: the count's
   key (`stock__movements.thrown_away`), the first and last day the household says are complete, when it was said,
   `said_by` (a database check allows only `person`) and `taken_back_at`. Every statement is a new row, kept as
   history. The latest row not taken back is what holds now. A month is counted only when that statement covers every
   day of it, from its first to its last; a month partly covered, before the first day, or after the last day reads
   "not counted yet". The last day can't be after today, and the first day can't be after the last; both are typed
   the household's way (DD/MM/YY or MM/DD/YY) and refused in plain words, keeping what was typed.
4. **Take back and Undo.** **Take this back** marks the statement that holds now as taken back (kept in history); the
   statement said before it, if any, holds again. The notice after any press has **Undo**: after saving, Undo takes it
   back; after taking back, Undo puts it back, but only if nothing has been said since. A second press, or a press
   from an older page, changes nothing and says so.
5. **Read fresh, never stored.** Counts are worked out on each visit from accepted (`confirmed`), undeleted entries,
   so a deleted entry stops counting at once and a restored one counts again; an entry waiting on Review is not
   counted. A counted month also says how many of its entries were added, changed or deleted after the household's
   word ("2 added, changed or deleted after you said this"), so a late change is visible, without judging it.
6. **Who can say it.** Only a person on this program's own page, with the page token. There is no helper address for
   it: `/api/v1/outcomes` answers 404 and a helper's key on the page is turned away like any visitor without the
   session. Private and health lists are refused by the declaration check and left out again when the page is read.
7. **Where it shows.** One muted line near the bottom of Home, above Last backup, only when at least one count's
   list is switched on. It is not a card, so it does not crowd Home or change Arrange Home. The page shows six months
   newest first, with Earlier months and Later months.
8. **Browser check.** `tools/browser_check.py` adds a 320px step for the Smith household: last month not counted,
   said complete, counted, taken back and put back with Undo, with no sideways scrolling.

## Why we chose it
- It closes the gap Lane B named first: without the household's word, an empty month cannot mean zero. The draft's
  other measures (shortages, money, readiness, wins) all rest on the same rule, so it comes first.
- A declaration checked at load, like `weight_watch` (0183) and `takes_from` (0182), keeps counts to reviewed lists
  and columns and refuses private ones before anything is shown.
- One small core table serves every count; a per-module table would repeat the same columns three times and need a
  migration in each module.
- A from-and-through statement is one form and one row, and the latest-statement rule makes Take back and Undo
  simple and predictable.

## What else we considered
- **A tick per month** (like 0151's checked weeks). More presses, and Lane B's draft asks for a start and a
  complete-through date per measure. A per-month "This month is not complete" could be added on top later.
- **Adding up all statements** (October said once, November said later). Friendlier for extending, but Take back would
  then need to say which one, and it is harder to read; extending is done by changing the dates instead.
- **Reusing `bars` rules.** Bars cannot narrow by more than one choice or by a yes/no, and Garden's bars count
  history days, a different question; a separate small declaration is clearer.
- **A Home card.** Rejected: User 1 asked for Home not to be crowded, and the page is for an occasional look.

## What this costs us (the downsides)
- One more core table and declaration to maintain; the declaration is only for date columns.
- The household has to say it for each count; until then the page is mostly "Not counted yet". That is the point,
  but it may feel empty at first.
- The statement is the household's, not a person's: the program has no per-person sign-in, so `said_by` is always
  "person" and the page does not name who said it.
- "Said on" is the day on this computer when it was saved, by the household's time zone.
- `core__complete_through` is not in Export my records yet and does not travel to another computer (it is not in the
  change log); a restored backup brings it back with everything else.

## How hard it is to undo
Easy. Remove the `outcomes` declarations, the page, the Home line and `core/outcomes.py`; the table can stay unused
or be dropped by a later core migration. No module record is changed by any of it.

## Deliberately later
- Comparing months, "two complete months" baselines, percentages, and "recorded entries fell" sentences (METRICS.md
  comparison rules 1 and 5).
- Shortages (stock-out episodes), money (reviewed receipts), readiness answers and month-end snapshots.
- Confirmed wins (`core__outcomes` with proposed, confirmed and dismissed), "Was this useful?" and the Usefulness report.
- A "How worked out" list of each month's included and excluded entries, a printable or exported monthly view, and
  Export my records including the statements.
- A per-month "This month is not complete", and a "tracking since" kept apart from the first day said.
- Counting suggestions waiting on Review as "1 waiting" beside a month, and flagging an entry moved out of a month
  after the household's word (only changes to entries still dated in the month are said).
- Other lists (Routines, Vehicle running, Pet feeding) and any private or health list, which needs its own decision.

## We should revisit this if
- Households say "every entry is in" without meaning it, or never say it, so the page stays empty.
- People want to extend a period without retyping the first day, or take back one month only.
- A count is wanted for a list whose date is a date and time.

## Open questions for User 1
1. Is **"Month by month"** the right name, and is a quiet line near the bottom of Home the right place, or would you
   rather find it under each area (Stock, Home care, Garden)?
2. Are these the right three counts to start with? Would you also want **Used** from Stock as its own count?
3. Should taking back be possible for one month only ("This month is not complete"), or is taking back the whole
   statement and saying it again enough?
4. Should the page say who in the household said every entry is in, once the program knows who is using it?
5. When should comparisons ("Thrown away entries: 3 in October, 7 in September") start: after two complete months,
   as Lane B suggests?
