# 0254. M1 is done; the three hands-on Windows checks move to M2

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** User 1

## In plain words
User 1 has called the first version (M1) done. The three checks that need a person at a real
Windows PC (first start, a newcomer adding 20 items, and pulling out a real USB stick) will be
done once, at the second release (M2), when there is more to try.

## What we chose
- M1 is marked **Done** on 17 December 2026 in `ROADMAP.md` and `releases/M1.md`.
- Every M1 check a machine can do passes: checks 2, 4, 5 and 6 (9 November 2026), checks 8 to 11
  (decision 0213) and the automated parts of checks 1, 3 and 7 on GitHub's Windows computers
  (decision 0253).
- Checks 1, 3 and 7 are ticked as done by machine, each marked "hands-on check at M2".
- The three hands-on steps, unchanged, become part of the M2 release checks, together with one
  real print of the emergency sheet.
- The friction found in the 20-item trial (decision 0253) stays listed for User 1 to judge.

## Why we chose it
- User 1 asked on 17 December 2026 to mark the first version complete and move on, and to do
  all the hands-on testing at the second major release, when it has more to try.
- One hands-on session at M2 covers M1's promises and M2's new screens, rather than two.
- The machine checks already cover the parts most likely to break: a clean account with no
  Python, no C++ runtime and no admin rights; FAT32 and exFAT; a detach and attach at another
  drive letter.

## What else we considered
- Keep M1 open until the hands-on checks are done: it has waited since 9 November 2026 while
  the work moved on, so the label no longer told anyone anything.

## What this costs us (the downsides)
- What only a person can find is not known yet: the Windows warning box on a downloaded zip,
  Windows 10 or 11 rather than Windows Server, a real stick pulled out, and how a real newcomer
  feels about typing 20 items. A fault there would now show up at M2, not before M1.
- "Done" here means done for User 1's household; nothing has been announced or released to others.

## How hard it is to undo
Easy: set M1 back to In progress in `ROADMAP.md` and `releases/M1.md`.

## We should revisit this if
- Anyone, User 1 included, hits a problem opening, typing into or unplugging the portable
  folder on a real Windows PC before M2.
