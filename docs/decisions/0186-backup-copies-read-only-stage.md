# 0186. Your backup copies and what is in one: the read-only stage, checked and finished

- **Status:** Accepted
- **Date:** 2026-12-11
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Settings → Backups already lists every backup copy and shows what is in one
before anything changes (decision 0079). This change shows each copy's date
the household's way, with the month spelled out so two copies are never
confused, and adds tests that prove looking at a copy never changes it, never
shows a private list's contents, never shows where the copy is kept on the
computer, and is closed to helpers. Nothing new can replace the household's
records.

## What we found first
The task was to build the read-only first stage of Lane B's restore design
(`workbench/drafts/restore_export/`, written 17 November 2026). Its notes say
the app has no list of copies and no preview. That was true when they were
written, but decision 0079 (18 November 2026) shipped both, and also a
restore in place with a checked before-restore copy and **Undo restore**.
So this stage adds nothing that switches or replaces records, and also does
not take away the restore that is already there: removing a shipped feature is
User 1's call (see the questions below). The page keeps its existing words.

What the brief asked for, and where it stands:

| Asked | Where it stands |
|---|---|
| A list of copies from Settings, newest first | Shipped (0079): Settings → Backups, newest first |
| Its date in the household's date style | **New here**: "8 June 2026 at 9:05 am", or "June 8, 2026 at 9:05 am" month first |
| Size in plain words | Shipped: "84 KB", "1.9 MB" |
| Whether it checked out as whole | Shipped: SQLite's quick check for the list, the full integrity check for the preview |
| No full folder paths | Shipped ("Data folder", "This computer"); **now tested** |
| What's in this copy, opened read-only, never migrated | Shipped (`mode=ro`, no database step ever runs on a backup); **now tested at the page**: the file's bytes and time are the same after the list and three previews, and no `-journal`, `-wal` or `-shm` file is left beside it |
| Counts per list, in this copy and now | Shipped ("In this backup", "Now", "(different)"); **now tested** |
| Private and health lists: counts only | Shipped (the preview only ever counts); **now tested** with medicine doses: the count is there, the medicine, amount and people are not |
| A newer-version or damaged copy says so and shows no preview | Shipped; **now tested at the page** |
| Helpers have no access | Shipped (the pages need the household's own page cookie; a helper's key only opens `/api/v1/`, which has no backup address); **now tested** |
| A 320px check | **New here**: the browser check's 320px sweep opens the backup list and the preview of today's daily copy in all three example households |

## What we chose
- `web/restore.py`: `when()` shows a copy's time with `dates.long` in the
  household's order (decision 0052) and the household's clock words
  (`clock_text`, as on the timeline and daily pages), instead of a fixed
  "18 Nov 2026 at 14:35". The order is read once per request. The year is
  always shown, as Lane B's FLOW.md asks for copies that could be confused.
- `tests/test_restore_copies_0186.py`: the checks in the table above.
- `tools/browser_check.py`: `phone_pages` names `/settings/backups` and
  `/settings/backups/data/daily-<today>.db` for the 320px sweep, which already
  fails if a named page does not open.

## Why we chose it
- The read-only stage the brief describes is already in the product, so
  building a second list and preview would give the household two pages that
  say the same thing, and two places to keep correct.
- The gaps that remained were the date words and proof: the safety of a
  preview rests on it never writing to the copy, and that deserved a test at
  the page, not only in the core.
- A spelled-out month removes any doubt between 05/06 and 06/05 when a
  household is choosing which day to go back to.

## What else we considered
- **Building Lane B's separate "Your backup copies" page anyway.** Lost: it
  would duplicate Settings → Backups.
- **Taking the shipped restore button off** so this stage is strictly
  read-only, as the brief describes. Not done: it would remove a working,
  accepted feature (0079) without User 1 deciding to. Asked below.
- **The short household date (08/06/26).** Lost: on a list where the day is
  the whole choice, the spelled-out month is clearer, and the year matters.

## What this costs us (the downsides)
- The backup pages now show a 12-hour clock ("2:35 pm") where they used to
  show "14:35". This matches the rest of the app, but anyone used to the old
  words will see a change.
- The 320px sweep predicts today's daily copy by name. A check started just
  before midnight could look for the wrong day's copy and fail; running it
  again fixes that.
- Nothing here closes the larger gaps Lane B listed: copies are still found
  only in this data folder and its second copy folder, "made" is still the
  file's time, there is no household identity inside a copy, and attachments
  do not exist yet.

## How hard it is to undo
Easy. Put back the one-line `strftime` in `when()`, remove the test file and
the two paths in `phone_pages`, and restore the old wording of the browser
check's docstring and its `tools/INDEX.md` row.

## We should revisit this if
- A household reads a copy's time and picks the wrong one.
- Restore moves to Lane B's "restore into a new folder, compare, then switch"
  flow: the preview would then be the first step of it.

## Open questions for User 1
1. **Restore already exists.** Settings → Backups can put a copy back in place
   of today's records, after making a checked copy of them, with **Undo
   restore** that survives closing the program (decision 0079). The brief for
   this stage said replacing the household's records needs your decision.
   Should that restore stay as it is, be kept but behind an extra "Are you
   sure" step, or be taken off until you have decided how restore should work?
2. **What should come next for restore?** Lane B's design restores into a new
   folder, lets you compare and open it first, then switch, with an Undo that
   keeps every folder. That is safer for "I only want to look at an old
   record", but a much bigger change. Do you want it, and should it replace
   the restore in place or sit beside it?
3. **Copies kept elsewhere.** Should the list also look for copies on a USB
   stick or another folder you choose, or only the two places it knows now?
4. **Times.** Is "8 June 2026 at 9:05 am" the right way to show when a copy
   was made, or would you rather see a 24-hour clock on this page?
