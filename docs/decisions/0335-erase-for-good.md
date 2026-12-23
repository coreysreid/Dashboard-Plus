# 0335. Erase for good: a separate step that scrubs one deleted record's values, only when the household allows it

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (the step and the switch, below); Claude (the technical shape, delegated by User 1)
- **Builds on:** 0032 (soft deletes and history), 0050 (restoring brings back what went with it), 0100 (the change
  log), 0141 (Tidy sensitive details and Forget the old values), 0302 (pairing consent), 0322 (a household choice)

## In plain words
Deleting a record still keeps it, so it can be brought back. If the household switches it on in Settings, a deleted
record's page also has **Erase for good**. It says what will go and what stays, asks for the word ERASE, and then wipes
that record's details and the details in its history. What is left is that a record was there, who did what and when,
and "Erased for good on" the day. It starts switched off, and while it is off nothing can be erased.

## What User 1 asked
**Decision (User 1): "Offer it as a separate Erase for good step"** (20 December 2026): ordinary delete stays undoable;
Erase for good is a separate, clearly warned, confirmed step that scrubs a private record's values from its history, and
later from backups.

**Decision (User 1): "Erase for good is fine to be completed. I think it should be an admin level choice. As in maybe I
want all the house records to never be deleted. Or maybe I don't care or want a clearer look over data integrity"**
(22 December 2026).

## What we chose
1. **One household choice, `erase_for_good`, off until switched on** (Settings, **Allow Erase for good**). `erase.allowed`
   is the only gate: the button, the page and the erase itself ask it, the last one inside the erase's own transaction,
   so a made-up form is refused in plain words too. Each change of the choice is a line in history,
   saved together with it. A Settings page left open since before a change does not undo it: only a page that showed
   off can switch it on. **Restoring a backup never switches it on**: if it is off in the records in use it stays off,
   as a yes taken back does (0307). Undo of a restore holds it off only if it was switched off after that restore.
2. **Ready for an admin role.** Until people have their own accounts, whoever uses Settings makes the choice. A later
   role only has to decide who may call `erase.set_allowed`; the saved choice and erased records stay as they are.
3. **Only a deleted record, one at a time**, on its own page, after a page that counts the history entries and names
   what was deleted with it, with the page's own token and the typed word ERASE. There is no bulk erase, no helper
   address for it, and `erase.erase` refuses a helper as the one asking.
4. **What is scrubbed**, all in one transaction or not at all:
   - every module column of the record, retired ones too, and the links it held. Its name becomes "Erased record";
   - both sides of each of its history lines (`{"_erased": true}`). The time, who, and kind of change stay;
   - the suggestion, imported row or receipt line it came from, and changes suggested to it (a waiting one is rejected);
   - the answers a button on another record kept when it made this one (Record it given, Received), this batch's amounts
     in a Change unit entry, and a Stock item's name on the Shopping list;
   - its values in the change log kept for later sharing.
   Then the data file is rebuilt (SQLite `VACUUM`), so no unused part still holds the old text. If that cannot be done
   at that moment the erase still stands, and the page says traces may remain.
5. **It cannot come back.** Restore refuses it, and restoring what it was deleted with leaves it out, together with
   anything that links to it, at any depth: nothing comes back attached to an erased or deleted record. Records deleted
   with it keep their own details until each is erased, and can no longer be restored without it.
6. **No migration.** The one history line `erased_for_good` is the sign that a record was erased.
7. **Refused for a list agreed to be shared with another computer** (any pairing yes that covers it). Nothing is sent
   between computers yet, but once it is, the other computer would keep its copy. An erase that reaches every computer
   comes with sync.
8. **Backups are left alone here.** The page names the backup folders, says older copies may hold the values and that
   restoring one brings them back, and how to delete them. No backup is made first, unlike Tidy: it would be a new
   copy of what is being erased. Scrubbing backups is a later piece.

## Why we chose it
- It is User 1's decision, and off is the safe start: nothing changes for a household that wants everything kept.
- Keeping the row and its history lines keeps counts, links and "who did what" whole, which is the clearer view of data
  integrity User 1 asked about.

## What else we considered
- **Removing the row and its history.** Links would point at nothing, and nobody could tell that something was erased.
- **A yes for each person or list.** There are no signed-in accounts yet, so it would only look like protection.
- **Erasing what was deleted with it in the same press.** That is a bulk erase; the page names each one instead.
- **A new table of erased records.** One history line already says it, with no database change.

## What this costs us (the downsides)
- **There is no way back.** A wrong erase can be undone only from an older backup, which this step tells people to delete.
- **Backups and exports made earlier still hold the values**, and restoring an old backup brings the record back.
  The switch does not come back on with it.
- **Not every mention can be found.** Other records' notes, the amounts this record changed on another record, a
  helper's reason for a whole group of suggestions, and the name in Who uses Dashboard Plus all stay. The page says so.
- **A drive can keep traces** of deleted files or old blocks below the program's reach, USB sticks above all.
- A list covered by a pairing yes cannot use it yet, even if that pairing was never used.
- Rebuilding a large data file can take a few seconds on a slow drive.

## How hard it is to undo
The switch: easy, turn it off in Settings and nothing more can be erased. The feature: easy, remove `core/erase.py`,
`web/erase_page.py`, its two pages, the Settings field and the button, but keep `naming.erased_at` and the check in
`Records.restore` so records already erased still read and behave as erased. **Erased details cannot be restored.**

## We should revisit this if
- People have their own accounts: the switch, and perhaps the erase, belongs to an admin.
- Computers start to sync: the erase has to reach each one.
- Someone erases a record and then asks for it back, or finds an erased value somewhere the page did not mention.
