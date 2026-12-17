# 0229. Did your records help? after an entry such as a vet visit

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.4 (outcome prompts such as "Did your records help?" after a vet visit), 0222 (wins written
  down), 0223 (What your records did)

## In plain words
What your records did now asks **Did your records help?** about each of the month's vet visits: "A vet visit for Rex
on 12 November 2026. Did your records help?" **Yes, write it down** keeps the answer and opens Add a win on that day,
empty but for the date, so the household says in its own words what helped. **Not this time** keeps the answer and
the question is not asked again. **Ask again** under Already answered brings it back.

## What we chose
1. **A declaration any list can use**, `ask_win = { when, per, entry }`: `when` a date column that is not private,
   `per` an optional link to a list in the same module whose name is shown, `entry` the words for one entry. It is
   checked when the module loads; a private list, a private column or a `when` that is not a date is refused. Pets
   declares it for vet visits.
2. **Only the kind, the name and the day are shown.** The visit's reason, cost and notes never appear in the question,
   and nothing from the entry is copied into the win.
3. **The answer is kept, the win is not made for them.** Yes and No are kept in settings with the day they were given.
   A Yes opens the ordinary Add a win form; if they leave it, no win exists.
4. **Asked only where it can be answered.** Only with What our records did switched on, only for entries on the
   month's page, and only for entries not deleted.

## Why
User 1 felt the dashboard read like a spreadsheet. DESIGN 10.4 names this very prompt as the way a household notices
that its records helped. Asking after an event, rather than proposing a win, keeps the words theirs, which 0222 holds.

## What else we considered
- **Proposing a ready-written win.** The program cannot know what helped; a guessed sentence would read as theirs.
- **Asking on Home.** Home is for today; a monthly question belongs on the monthly page, which they open to look back.
- **Asking about every dated list.** Most entries are routine; a list opts in with `ask_win`.

## Downsides
- A household with many visits in a month sees one question each; there is no "not for this list" yet.
- The answer is kept by entry, so a visit moved into another month is asked about there only if unanswered.

## How hard to undo
Easy. One declaration in Pets, one checker, two functions in `outcomes.py`, one part of the page and two small forms.

## Revisit if
- Households say the questions feel like a chore (add a way to stop asking for one list), or another list wants it.
