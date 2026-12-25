# 0400. Windows and Mac faults found by reading the code

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decided by:** User 1 ("Aim for a polished 2.0 release across all three platforms", 24 December 2026, and "Implement recommend decisions ... I'll review ... on the 27th"); Claude for how it is built (delegated)
- **Builds on:** 0009 (safe on USB drives), 0096 (the Mac app), 0292 (Windows checks), 0386 (starting well), 0392 (speed), 0395 (release dry run), 0398 (data safety)

## In plain words
Nobody has tried Dashboard Plus by hand on Windows or a Mac, and the checks here run on Linux. So the code was read for things that work on Linux and go wrong on the other two, and each fault found was fixed and tested by pretending to be that system. Six real faults were found. None changes how records are saved.

## What was found and fixed
- **A proxy could make a running copy look closed (Windows and Mac).** Opening Dashboard Plus twice, and "Save and exit Dashboard", ask the running copy on `127.0.0.1` whether it is there. Those two questions used the system's proxy settings (an office or school computer has one), which answer "no" for `127.0.0.1`: a second copy waited 90 seconds and then said the first "is not answering", and Save and exit said nothing was running. They now never use a proxy.
- **A Mac did not really write to a USB stick.** On a Mac, a plain "flush" only reaches the drive's own cache, which a pulled stick loses. Data files, backups, keys and restores now ask the drive to write it out (`F_FULLFSYNC`, and SQLite's `fullfsync`); a drive that refuses gets the ordinary flush. No effect on Windows or Linux.
- **A letter the console cannot show stopped the program (Windows).** A folder or record name with a letter outside the console's code page (or output sent to a file) raised an error while printing, in the middle of starting or in an error message. Printing now puts a `?` there instead.
- **A settings file saved with Notepad or PowerShell was refused.** Notepad can add a byte-order mark, and PowerShell's `>` saves UTF-16; the connector's settings file and module TOML files then failed ("could not be read", or a crash on UTF-16). Both now read as the text they hold, and a file that is not text gets the plain message. Starter lists saved by Excel as "CSV UTF-8" start with the same mark, which hid their first heading; they now read. Country packs, seasonal checklists and pack layers read the same way.
- **The Windows launchers could not run from a network folder.** `cd` cannot enter `\\server\share`; the two `.bat` files now use `pushd`, which gives it a drive letter.
- **A module could be named after a Windows device.** A folder called `con`, `nul`, `aux`, `prn`, `com1` to `com9` or `lpt1` to `lpt9` cannot be made on Windows, so such a module could not be unzipped there. The module check now refuses those names in plain words.
- **The export's read-me was one long line in an old Notepad.** The `README.txt` inside the export zip now has Windows line endings (every viewer reads them). The spreadsheets, the manifest and everything saved are unchanged.

## What was read and found already right (no change)
- **Replacing a file the system holds** (virus scanner, indexer): every swap goes through `db.replace_file`, which retries a few times. No bare `os.replace` is left.
- **Case and accents in names:** one data file in two spellings is one file on Windows and Mac (`db._file_key`). No tracked file differs only by capitals, none has a character, ending or device name Windows refuses, and the longest shipped path is 68 characters; tests now say so.
- **The start-up lock** uses `msvcrt` on Windows and `flock` elsewhere, far past the end of the file; a drive that cannot lock (network, exFAT) lets the start go ahead.
- **Stopping:** Ctrl+C, Ctrl+Break and closing the window (which Python sees as Ctrl+Break), `kill`, logout and a closed terminal (SIGHUP) all go to Save and exit. Waitress turns Ctrl+C into an ordinary close.
- **The port:** the server asks the system for any free port on `127.0.0.1` only, so a busy port never stops a start and Windows shows no firewall question for it. The "other devices" door takes a port exclusively on Windows.
- **SQLite on a stick:** journal mode DELETE (no `-wal` or `-shm` files), `synchronous=FULL`, a 5-second wait for a busy file, and plain words for busy, full, read-only and unplugged. Folder flushes and `chmod` are done only where they exist and ignored where a drive keeps no permissions.
- **Text:** every `open` and `read_text` names its encoding; CSV exports start with a mark and use Windows line endings for Excel; imports read UTF-8 (with or without the mark) then Windows 1252; uploads are held in memory, never in a temporary file Windows could lock; an uploaded name has its folders (`\` too) removed.
- **Time zones:** `tzdata` is pinned in `requirements.txt` and `requirements.lock` with no platform condition, so every build (Windows, Mac, Linux) installs it, and the portable smoke test imports it and loads a zone. With no zone data a household falls back to the computer's clock. A household date before 1970 is never given to the computer's clock rules (Windows refuses those).
- **`os.fork`, `pwd`, `fcntl` outside a guard, symlinks:** none. `fcntl` and `msvcrt` are loaded only on their own system.

## Why we chose it
- Each fault was one a household would meet on a first start or first close, on the two systems we cannot try. Fixing them by reading is cheaper than finding them after the release.
- Pretending to be the system (`sys.platform`, `os.name`, a stand-in `msvcrt` or `fcntl`, a code page, a proxy setting) tests the choice the code makes, on any computer.

## What else we considered
- **A launcher that sets UTF-8 mode for Python on Windows.** Every `open` already names its encoding, so it would hide a mistake rather than prevent one; only printing needed a change.
- **Windows long-path settings.** The shipped paths are short; the person's own folder cannot be changed by us, and the start already says to move the folder when it cannot be written.
- **Telling a Mac not to nap the program.** Not possible to try here; listed below.

## What this costs us (the downsides)
- The Windows and Mac behaviour is still read, not run. A test that pretends to be Windows proves the choice the code makes, not what Windows does.
- A `?` replaces a letter the console cannot show, in the words printed there only (never in records).
- Refusing module names such as `con` is stricter than Linux needs; no shipped module uses one.

## How hard it is to undo
Easy. Each fix is a few lines in one place; no saved file's format changed, and an older program opens everything this one writes.

## We should revisit this if
- A real Windows or Mac run shows any item below behaving differently, or a household reports a start that waits, a Save and exit that finds nothing, or a stick that lost its last change.

## Only checkable on a real machine (not done)
Windows: the black window closed by its X (Windows ends the program a few seconds later, which may skip the closing backup, as the read-me says); Ctrl+Break and shutdown during a closing backup; SQLite and the start-up lock on a network drive or share, on exFAT and FAT32 (4 GB file limit, 2-second times) and on a stick pulled mid-save; a virus scanner holding a backup (the retry is tested only by pretending); `pushd` from a real share; a Python install path over 260 characters with long paths turned off; SmartScreen and the firewall question for other devices; a Notepad-saved settings file in each of its encodings; the console on each code page.
Mac: the first launch of the unsigned app through Gatekeeper and "Open Anyway", including the app being run from a randomised read-only place (App Translocation, which the data folder choice allows for but was never seen); App Nap slowing the program with no window; the page open across sleep and wake (the hourly backup check uses a clock that may not count sleep, so it can be late by up to an hour of awake time, never skipped); the Local Network question when syncing; `F_FULLFSYNC` on exFAT and network drives; a folder name typed in decomposed accents.
Both: a data folder on a drive that changes its letter, and the speed of the first start on a slow USB 2 stick.

## Decisions taken for User 1 to review (2.1)
| Taken | Not taken |
|---|---|
| Never use a proxy to ask the running copy on this computer. | Follow the system's proxy settings, with an exception list. |
| Ask the drive to write out fully on a Mac, at a small cost in speed on each save. | The ordinary flush everywhere. |
| Print a `?` for a letter the console cannot show. | Force the console to UTF-8, or stop with an error. |
| Read a settings or module file that starts with a mark, or is UTF-16. | Ask the person to re-save it as plain UTF-8. |
| Refuse module names Windows keeps for itself. | Allow them and fail on unzip. |
| Use `pushd` so a network folder works. | Say the program must be copied to a local drive first. |
| Windows line endings in the export's read-me only. | Change every text download, or leave it. |
