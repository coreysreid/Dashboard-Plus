# 0392. Speed and robustness for 2.0

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Pages stay quick for a big household with sign-in, groups, sharing and encrypted records on. Home no longer slows down in
step with the number of things you keep, and a page that only looks no longer rewrites your whole encrypted file. A few
places where Windows or a Mac could trip the program up when it saves a file were made safer.

## What we chose
1. **Measured first.** A new speed gate, `tests/test_speed_0392.py`, builds the large household (60 people, 2,000 Stock items,
   600 places, 3,600 movements) and adds sign-in, three people, a group, a list only one person owns, a list the group owns,
   a share, encryption unlocked, Read, and Standard for one person and Advanced for another. It checks 15 pages for the owner
   and for a member who may not see a list, each against a question ceiling and a time backstop, and that every page shows
   the same read ahead as read one by one.
2. **Found and fixed:**
   - *Quadratic work.* "Noticed in your records" (also on Home) asked for each Stock item's rows from the whole list and
     then searched the whole list again for each of 2,000 items (6,000 searches in all). The rows are now sorted into their
     subjects once per page (`bars.entries`). On the large household Home took 0.95 s in a profile and now 0.24 s; the
     Noticed page 0.55 s and now 0.09 s.
   - *Writes on a page that only looks.* Home keeps today's figures (days of cover, running low, questions looked at). It
     wrote them on every visit even when they had not changed. With encryption on, each write seals and writes the whole
     file again. They are now written only when a figure changed (the same rows and values as before; nothing reads the
     "kept at" time). A second visit to Home now writes nothing.
   - *Repeated reads.* The check that the password table exists, and one list of every Stock item, were read three times in a
     request; each is now read once. A member who cannot see some lists no longer drops 16 views that cannot be there on a
     fresh connection (35 questions instead of 50 on Settings).
3. **Ceilings lowered** (never raised): Home 162 to 161 in `test_speed_0136`, Home 78 to 77 in `test_speed_large_household_0202`,
   Home 166 to 165 and Noticed 31 to 29 in `test_speed_mixed_household_0207`. Home with sign-in and everything on asks 109
   questions for the owner and 94 for a member on its first visit (96 and 94 later).
4. **Start-up and backups, timed** on a 14 MB data file with 19,000 records and 30,000 History lines: a start with nothing to
   update 40 to 64 ms; the first start after an update 132 ms, including one backup copy (the same size as the file, 14 MB, made
   with SQLite's own copy and checked); the daily health check 60 ms, and it grows only with the size of the file. The core's
   migrations to 0036 only add small tables, so an update never rewrites the records. The first start on a file from before
   permanent IDs (decision 0100) does give every record an ID once, after its own backup.
5. **Files on Windows and Mac.** One `db.replace_file` now puts a new file over an old one and tries again for about 1.5
   seconds when Windows refuses because a virus scanner or the search indexer holds the old file. It was used only for the
   encrypted file; now every place that swaps a file uses it (the data file in a restore, backup copies, sign-in, device
   keys, the helper address, helper keys, encrypted-file recovery). The key that tells a program "this is the same data file"
   now ignores capital letters on Windows and Mac and writes accents one way, so a folder reached by a different spelling
   (for example "Familia" with a combined or a split accent from a Mac) is still the same gate and the same open encrypted
   file. An unclosed memory copy of encrypted records in the new speed test was closed.
6. **ResourceWarnings.** The whole test run was repeated with warnings on (4,227 tests). None came from the program's own
   code. Three groups came from tests: the new speed test left the memory copy of the encrypted records open (closed now);
   `test_settings_tiles_0389` read three files without closing them (now `Path.read_text`); and a few tests that upload a
   file leave open the temporary file Flask's own test client makes for the upload (not ours, and a test client only).

## Why we chose it
- A household with years of records is the usual case; Home is what everyone opens first.
- Ceilings that only go down make the next feature show what it costs.
- A change that shows exactly the same on every page, and is tested against reading one by one, is safe to keep.

## What else we considered
- *Caching the registry of lists for the whole program.* The registry is rebuilt a few times a request (about 0.1 ms each); a
  shared cache would need to be dropped on every module switch, restore and owner change, and the saving is too small to be
  worth a wrong list shown to the wrong person. Not done.
- *Writing only the changed pages of the encrypted file.* Would remove the cost of a whole-file write per change, but the
  file is one sealed block by design (decision 0376). A write now happens only for a real change. Not done.
- *Pruning "before restore" and "before undo" backups.* They are never pruned today. Left as it is, listed below.

## What this costs us (the downsides)
- A kept page value is held in memory for one request. It is dropped when anything is saved on that connection, as before.
- A file swap that stays refused now takes up to 1.5 seconds more to fail.
- The speed gate takes about 9 seconds to build its household.

## How hard it is to undo
Easy. Each change is small and separate (`bars.entries`, three `ON CONFLICT ... WHERE` lines in `outcomes.py`, `db.replace_file`,
`db._file_key`, `users_owners.shade`).

## We should revisit this if
- A page in the new gate comes near its backstop on a slower computer.
- A household reports Home slow with more than 10,000 records in one list.

## Decisions taken for User 1 to review (2.1)
- Backups: the most that can be kept is 79 full copies in each of two folders (daily 14, closing 10, before an update 5,
  before a move 5, before a tidy 30, before a sync 5, before a repair 10), plus any "before restore" and "before undo"
  copies, which are never cleared. For a 14 MB file that is about 1.1 GB per folder at most, and without limit for the
  restore ones. Proposed for 2.1: keep the newest 5 "before restore" copies and lower "before a tidy" to 10. Not changed now.
- Long folder names on Windows (over 260 letters) are not handled specially; the program says the file could not be opened.
  Proposed for 2.1: ask for a shorter folder when the path is over 200 letters.
- The speed gate uses a loose 4 second backstop, as the other gates do, because CI on Windows is slow.

## What only a real Windows or Mac computer can confirm
- Windows: a retried swap while a virus scanner holds the file; restore, erase and backup while the data file is in use by
  another program; a folder with letters such as accents and non-Latin letters; a path over 260 letters; a data file on a
  USB stick that is pulled during a save (FAT and exFAT file systems have no atomic rename guarantee).
- Mac: a folder name typed with a combined accent and returned with a split one; a drive that ignores capital letters
  versus one that does not; the data file on a network share or a cloud-synced folder (the program notices a change by
  something else and refuses to write over it, but only a real sync tool shows how often).
- Both: how long the first start takes on a very large file on a slow drive.
