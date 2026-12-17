# 0239. The figures kept each day, in Export my records

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0078 (Export my records), 0190 (Month by month's statements in the export), 0235 to 0237 (days of
  cover, Running low and questions looked at, kept each day)

## In plain words
Since 0235 to 0237 the dashboard keeps a few figures each day Home is opened: the days of cover, what was running low
and how many questions had been looked at. They lived only inside the program. Export my records now writes them as
three more spreadsheet files, one row a day, so a household can keep or chart its own history anywhere.

## What we chose
1. **Three files, named for what they hold:** `core__cover_kept.csv` (Days of cover, kept each day),
   `core__low_kept.csv` (Running low, kept each day) and `core__looked_at_kept.csv` (Questions looked at, kept each
   day), oldest day first, listed in the README, the manifest and on the Export page like every other file.
2. **Names by today's records, ids kept.** The Running low list was kept as ids only (0236), so the export gives each
   thing's name as it is today and, beside it, the ids. A record deleted since says "no longer there" with its id; a
   private or health list would give no name.
3. **Figures as the pages say them.** Days of cover to one decimal place; the aim in days; the people and pets counts
   it was worked out for.
4. **Not private.** These files hold counts, dates and names already in the other files, never an answer, a
   question's words or anything marked private.

## Why
0235 to 0237 each said "revisit if households want the kept figures in Export my records". The export promises "a
copy of your records", and figures the program kept for the household are part of that. Without them the history of
days of cover could not leave the program.

## What else we considered
- **One file for all three.** Their columns differ; three plain files open more cleanly in a spreadsheet.
- **Names as they were on the day.** Not kept, so it cannot be given; today's names with the ids is honest.
- **Leaving them for Restore only.** Backups already hold them, but a backup is not readable in a spreadsheet.

## Downsides
- Three more files in the zip, even when empty (a heading row only).
- A renamed thing shows its new name on old days.

## How hard to undo
Easy. Remove `_kept_files` from `export.build`; nothing else reads the files.

## Revisit if
- Households want the kept figures brought back in by Import from a spreadsheet.
- More figures are kept each day.
