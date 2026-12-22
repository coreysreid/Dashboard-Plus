# 0327. Restore and backup fixes

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (what a household sees); Claude (how it is built, delegated by User 1)

## In plain words
Someone moving to a new computer is offered a restore on the first page. A
backup a browser renamed is still found. The time shown comes from inside the
backup, so carrying a file between computers no longer changes it. On a Mac,
the second copy goes where Macs keep such things, and the page says where the
older ones are.

## What we chose
Answers to the questions in decision 0206 (20 December 2026):

- **Decision (User 1): a restore link on setup, "Yes".** The setup page says
  "Moving from another computer? Restore a backup instead", a plain link to
  the restore page. The restore page says where to put a file brought from
  another computer. A restore still asks first, exactly as before.
- **Decision (User 1): a renamed backup file, "Yes, list it".** The list also
  takes this program's names with what a browser or computer adds: `(1)`,
  ` 2`, ` - Copy (2)`, ` copy 2`, ` (copy)`. Such a row shows its file name and
  "(renamed copy)". Any other name stays out.
- **Decision (User 1): "Time inside the backup".** Each new copy keeps the time
  it was made in its own settings (`backups.made_at`), written before the copy
  is checked and given its name. The records in use never hold it, and a
  restore leaves it out. The list, preview, order and Home's "Last backup" use it.
- **Decision (User 1): "Keep it"** (the "0 (different)" column on an empty
  computer). Nothing changed; a test now holds it.
- **Decision (User 1): the Mac second copy, "Move it, old copies not listed".**
  It goes to `~/Library/Application Support/Dashboard Plus Backups`. The old
  hidden folder, `~/.local/share/dashboard-plus/backups`, is only ever read.

Project decisions:

- **Copies from before this change** have no made time inside and are never
  rewritten. They show the last change recorded in them, marked "last change in
  it", with the file name. A copy that cannot be read shows its file time and
  says so. Home uses the file time for these, because a last change can be days
  before the backup.
- **The Mac folder is beside `Dashboard Plus`, not inside it.** That folder is
  the Mac app's data folder; a second copy in there would be lost with the first.
- **Copy, then switch.** At the first start after the update a new copy is made
  in the new folder, without touching today's copy in the data folder. The old
  copies leave the list only once the new folder holds a copy. If it cannot be
  written, the restore page, Settings and Home say so, the old copies stay
  listed, the data folder's copy is still made, and it is tried again each hour.
- **Clearing out old backups skips renamed copies.** Before, one carried in by
  hand could be deleted with the old daily ones.
- Windows and Linux folders are unchanged.

## Why we chose it
- The new-computer drill found each of these as a place where a household with
  a good backup could believe it had none, or pick the wrong day.
- A file's time is set by whatever copied it last; a time inside travels with it.

## What else we considered
- **Copying the old Mac copies to the new folder.** Lost: User 1 chose not to
  list them, and it doubles private records on the disk.
- **Reading the time from the file name.** Lost: a daily name has no time of
  day, and User 1 asked for the time inside.
- **Adding the time to existing backups.** Lost: a backup is never changed.

## What this costs us (the downsides)
- Older copies show their last change, not when they were made, so several can
  show the same time; the file name beside them tells them apart.
- The time inside follows the clock of the computer that made it. If that clock
  was wrong, the time is wrong.
- Old second copies on a Mac are never cleared out, so private records stay in
  the hidden folder until a person deletes them. The page and README say where.
- To use one, a person copies it to the data folder's `backups` folder by hand.
- With the second copy switched off on a Mac, the old ones stay listed, because
  no new copy ever replaces them.
- Tested on Linux with stand-in folders and Mac paths; no person has tried the
  move on a Mac yet.

## How hard it is to undo
Easy. Put back the old path in `default_extra_dir()`, the old name pattern in
`core/restore.py` and the file time in `_copy()`, and remove the setup link.
Copies made meanwhile still open: an older version ignores the extra setting.
Second copies made in Application Support would then be the unlisted ones.

## We should revisit this if
- A browser or computer renames copies in a way the list does not know.
- A household on a Mac cannot find its older second copies.
