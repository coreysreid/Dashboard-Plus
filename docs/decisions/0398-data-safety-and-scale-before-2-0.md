# 0398. Data safety and scale before 2.0

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decided by:** User 1 ("Aim for a polished 2.0 release across all three platforms", 24 December 2026); Claude for how it is built (delegated)
- **Builds on:** 0006 (second backup), 0069 and 0186 (backups and restore), 0141 (what is never kept), 0202 and 0392 (speed), 0376 (encryption), 0390 (sync tried for real), 0393 (second check), 0394 (filters)

## In plain words
We tried to lose a household's records on purpose, with invented data: a file cut short, emptied or scribbled on, a locked file, a folder that cannot be written to, a full drive, a stick pulled in the middle of a save, a household of 20,000 records, odd and very long text, and dates at midnight and in other time zones. Where the program said something a household cannot use ("Sorry, Dashboard Plus could not start or stop properly" and nothing else, or "Everything is saved" when it was not) it now says what happened and what to do, and it never touches the earlier good copy.

## What we checked, and what we found
**1. A data file that is not whole.** Each case was run against the Smith household with one good backup beside it, with a test that the damaged file and the good copy are byte for byte unchanged afterwards.
- *Truncated, wrong header, scribbled on, a text file named like the database:* the program stopped with no reason. **Fixed:** it now says the data file is damaged, that nothing was changed, to keep the damaged file (never delete it), and to copy the newest backup in, naming that backup. It does not pick a backup for the person.
- *A zero-byte file:* **a real fault.** The program started a brand new, empty household over it and a daily backup of the empty file would in time have pushed good copies out. **Fixed:** with backups beside it, it refuses to start, says the file is empty, and names the newest backup. With no backups it is a new household, as before.
- *A folder named dashboard.db:* now named in words.
- *Locked by another program, read-only folder, full drive, drive pulled, no permission:* each is said in its own words ("in use by another program", "cannot be written to", "the drive is full", "is it still plugged in") and never with the database program's name. Checked through start, any page (a save on a full drive used to show only "Something went wrong"), and backups.
- *Plain file where an encrypted one is expected and the reverse; an encrypted file cut at three places:* already well handled (0376); now pinned by a test that the words are plain and the file is unchanged.
- *Save and exit:* **a real fault.** The page said "Saved and closed. Everything is saved" before the encrypted file was written; if the last write had failed (full or unplugged drive), closing dropped that change and only a console line said so, which a household using the desktop app never sees. **Fixed:** Save and exit first tries once more to write the encrypted file; if it cannot, it stays open, says so, and offers "Close anyway" (a closing backup that holds the change is still tried).
- *Backup:* a failed copy in the data folder (full or read-only drive) was only written to a log. **Fixed:** it is remembered with a plain reason, shown on Home ("The last backup could not be made (the disk is full)…") and cleared by the next copy that is made. A failed backup never leaves a half-made file that looks whole.
- *A writer killed in the middle:* a real second program killed during a save, during a backup and during an encrypted save. The records, the earlier backup and the earlier encrypted file are as before, and the half-made copy is never offered for a restore.
- *Restore:* a zero-byte, 100-byte, half, text-only, wrong-header and cut encrypted copy are each refused with "Nothing was changed" and plain words (already so; now tested together).

**2. About 20,000 records over fourteen lists** (supplies, stock in and out, belongings, collection items, documents, wine, loans, jobs, people and more).
- Home 1.0 s, Needs attention 0.2 s, a list page 10 to 100 ms, Settings export 2 s (a 267 KB zip), a backup 0.3 s, restore 0.8 s, a start 0.1 s, a copy is 15 MB.
- **Filtering (0394)** read the whole list for every page of results. At 20,000 rows in one list that took 0.5 to 0.6 s a page; the rows were read 500 at a time by position (each read re-counted the earlier ones) and the names behind every link column were read even when the filter was on a plain column. **Fixed without changing a result:** the list is read by id from where the last read ended, and links are named only for a link column that is filtered. It is now 0.25 s at 20,000 rows. A test compares the rows for seven kinds of filter with a plain SQL reading, and the new way of reading with the old.
- **Home** asks about 1,650 questions at this size and spends most of its time in "Noticed in your records", which checks every measure of every record (12,400 of them here, most of them stock items). It is 1 s, so it was **left alone**; see the table below.
- A name search while typing (50 rows) is under 50 ms.

**3. Odd text** (very long, an unbroken 200-letter web address, emoji with joiners and flags, Hebrew and Arabic, accents typed two ways, quotes and angle brackets) in every text field of 29 lists: lists, record pages, edit forms, the new-record form, Home, Needs attention, sheets and the CSV export. No broken markup, no lost word, the export keeps every cell exactly (only a cell a spreadsheet would run as a formula gets its apostrophe, as the export says).
- **A real fault, fixed:** a long name or web address with no spaces made a record page 2,960 pixels wide at phone width and widened Needs attention; now it wraps. Names in Hebrew or Arabic are shown the way round they are written, with their punctuation (the text direction follows the first letter of each name, so English is as before). Both are two lines of the shared style.
- A long word in a list's table still scrolls inside the table, as before (breaking it in a narrow column would be worse).

**4. Midnight, a clock change and another time zone.** With the computer's own clock and zone changed for the test (not a frozen date), at 00:00:30, 05:30, 12:00 and 23:59:30 on the days clocks change in Auckland, Los Angeles, Lord Howe (a half-hour change), London, UTC and Kolkata, Needs attention gives each use-by line and the Go back by counts the day the computer says, flipping at the computer's midnight and by exactly one day across it. A saved date is a calendar day, so changing zone never moves one. (On Windows the test is skipped: only Mac and Linux let a program change the zone.)

## Left for User 1 (not changed)
- **Which clock is "today" when the computer's zone is not the household's saved zone.** Use-by, due and Go back by on Home, Needs attention and Things to do use the computer's calendar day. The daily pages (food put out, doses, plans, the calendar, the date a new entry starts with) use the zone the household saved at setup. They agree for a household whose computer has stayed where it was; they can differ by a day for part of each day if the computer's zone is changed later. Choosing one clock changes what existing plans and marks mean, so it is a rule for him, not a fix. Recommended: the computer's day for everything, and ask once if the saved zone and the computer's differ.
- **How many backups are kept.** At 20,000 records a copy is 15 MB and the program keeps up to 14 daily and 10 closing copies in each of two places (more after tidying, moving and syncing): about 0.7 GB at the usual and up to 2.5 GB at most. That could fill a small USB stick. Keeping fewer is a safety trade (older copies are what rescues a mistake found late), so it is his call.
- **Nothing about privacy or security was changed.** The new messages never name a person, a list or a record, and the new Home line names no file. The report file saved on request (Save a report) still holds a technical trace for whoever helps; it is not shown on any page.

## Decisions taken for User 1 to review (2.1)
| Taken | Not taken |
|---|---|
| A damaged data file stops the start, is left exactly as it is, and the page names the newest backup and says how to put it back. | Put the newest backup back automatically (a wrong guess would hide a newer change). |
| A zero-byte file with backups beside it stops the start; with none it is a new household. | Always start new; always stop. |
| Save and exit stays open if the encrypted file cannot be written, and offers Close anyway. | Close at once as before; never allow closing. |
| A failed backup in the data folder is said on Home until the next one works. | Only in the log; a pop-up at the moment it fails. |
| A record page, Needs attention and other pages wrap one very long word; table cells still scroll. | Break words in table cells too. |
| The text direction of a name, cell or box follows its first letter. | A setting for right-to-left households; always left to right. |
| Home stays at about 1 s at 20,000 records. | Make "Noticed in your records" check only records changed recently (a different result), or move it off Home. |
| A filter reads the list by id and names links only when asked to; the speed ceilings are not raised. | Filter in SQL (0394 left that open). |
| The computer's day, the household's saved zone and the backup count are left as they are (above). | Pick one clock or a smaller backup count now. |

## Why we chose it
- A household loses records through the plain failures (a pulled stick, a full drive, a locked file), not through clever ones, and each fix tells the person what is true and what to do without touching the good copy.
- Nothing was done silently on the household's behalf: the program names the copy and the steps; the person decides.

## What else we considered
- Restoring the newest backup by itself on a damaged file: faster, but it would replace a file that may only be unreadable for a moment (a sync program holding it), so no.
- Moving the filter into SQL now: faster still, but each kind of column would need its own expression and a mistake there could reach a column it should not (0394).
- Capping "Noticed in your records" on Home: it would change what is noticed.

## What this costs us (the downsides)
- A zero-byte file with backups needs a person to copy a file by hand; the page says how, but it is a file-manager step.
- "Close anyway" lets a household leave a change out of the drive on purpose.
- The two new style rules apply to every page; a page with an unusual long word may wrap where it used to scroll.
- The 20,000-record test takes about 25 seconds to build its household once.

## How hard it is to undo
Easy for each part: the messages, the Save and exit check, the Home line, the two style lines and the two faster reads are separate small changes with no stored data behind them. No data file, migration or setting was added.

## We should revisit this if
- A household reports a copy of the wrong backup being named, or being stuck on Save and exit.
- Home is slow for a household with many more subjects than here.

## What could not be checked here
- A real stick pulled on Windows or a Mac, a real full disk, a virus scanner holding the file, and a read-only folder set with the system's own permissions (this computer's tests run as the system's own administrator, so a folder cannot be made unwritable): each was simulated by raising the same error the system gives, or by killing the writer. The words were not run against the real Windows messages.
- The Windows and Mac time zone behaviour (the zone test is skipped on Windows).
- Sync with a damaged file on the other computer was not run again; it relies on 0390's tests.
- The browser was used to measure page width at 320 pixels with a long name; the full browser check is run with the other checks.
