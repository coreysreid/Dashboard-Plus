# 0376. Stored data can be encrypted, with a password, a Secret Key and a printed Emergency Kit

- **Status:** Accepted for what User 1 decided; the parts marked "Proposed" are Claude's and wait for User 1
- **Date:** 2026-12-24
- **Decided by:** User 1 (encrypt what is stored, 1Password's standard, the library); Claude (how it is built, delegated)
- **Builds on:** 0009 (safe on USB drives), 0079 (restore), 0327 (a backup's own time), 0367 to 0369 (passwords), 0371
  (where the answers were recorded), 0372 (ticks cleared once), 0377 (TLS, and `cryptography` in the requirements)

## In plain words
The records on a computer or USB stick can be scrambled, so a lost stick or a copied folder is no use to anyone. Opening
them takes a password and a Secret Key printed on a sheet of paper. It is off until the household turns it on in Settings,
Encryption. **If both the password and the Secret Key are lost, the records are lost for good.**

## User 1's words
- **Decision (User 1), 23 December 2026:** "Okay I would like TLS for data in transit. And I would like to copy 1Passwords standard".
- **Decision (User 1):** the library `cryptography` (pyca) is approved.
- **Decision (User 1):** "Stored data too, with a Secret Key": records on each computer are encrypted with a Secret Key plus the
  password, with a printed Emergency Kit; losing both loses the data, and the app must say so plainly.

## What we chose
**What is encrypted.** The data file (`data/dashboard.db`) and every backup, in both places. Not encrypted: `config.toml`, the
program, the log and reports (which never hold records), the names and times of backups, `data/secrets/` (connection keys, PINs'
hashes, the home certificate's key), and exports and prints a person makes.

**Keys** (`core/encryption.py`), all from `cryptography`; we wrote no cipher and no key derivation.
- The **Secret Key** is 128 random bits from the operating system, printed as `DP1` and six groups of five. Four of its letters
  are a check, so a slip in typing is told apart from a wrong key.
- The **password key** is PBKDF2-HMAC-SHA256 over the Secret Key followed by the password, with a random salt and 650,000 rounds
  (the number in 1Password's current white paper). The rounds are kept in each file, so they can grow.
- It wraps a random 256-bit **data key** with AES-256-GCM, and the data key encrypts the files with AES-256-GCM. So a new password
  wraps the same data key again; the records' key stays.
- Each file says in the open only what is needed to try a password: a number for the key, the rounds, salt and wrapped data key,
  and a backup's time. All of it is covered by GCM's check, so a file with one byte changed does not open.

**How the database is opened** (`core/encryption_store.py`). SQLite has no encryption of its own and we use no fork of it.
- The file is decrypted **into memory**, never to a temporary file. SQLite's own shared memory database (`memdb`) holds it, and each
  page gets its own connection with the usual locks. Temporary space, rollback notes and large pages stay in memory as well.
- **After every saved change** the whole encrypted file is written beside the old one, flushed to the drive, and put in its place in
  one step, before the page says "saved". Nothing waits for closing or a timer.
- An update at start-up is written once, at its end: whole or not at all.
- If the drive is full or gone, the page says the change is not saved yet. It stays open in memory and is tried again with the next
  change and on closing. If something else changed the file meanwhile, it is not written over.
- Everything that opens a data file by its path goes through `core/db.py`, which hands out the open records or says they are locked.

**When the program is stopped at a bad moment**
- While writing: the old file is whole; the half-written one is thrown away at the next start. Only the change not yet reported as
  saved is lost.
- While the new file takes the old one's place, on a drive that does not do this in one step (a FAT stick): the new file is still
  there under its other name and is used.
- While turning it on or off: the records are whole in one form or the other, and a leftover is cleared at the next start or unlock.

**Opening.** While the records are locked, one page answers (`web/encryption_unlock.py`). It asks for the password, and for the
Secret Key unless this computer remembers it. Connections get "locked", and other devices at home cannot connect. **Lock now** and
**Lock by itself** (off, or after 10 minutes to 4 hours without a page opened) save, drop the records and keys, and ask again.

**The Emergency Kit** has the Secret Key, a kit number, a blank line for a password **hint**, how to use it and the warning; never
the password. It is shown before anything is encrypted, and the household types the last group from the paper to go on. The Secret
Key is not in the data file, a backup, `config.toml`, the log or History. **Remember on this computer** is a tick, off by default. It
writes the key to a file only that computer account can read, outside the data folder: `%LOCALAPPDATA%\Dashboard Plus\keys`,
`~/Library/Application Support/Dashboard Plus Keys`, or `~/.local/share/dashboard-plus/keys`.

**Settings, Encryption** turns it on or off, changes the password, shows the kit again, and remembers or forgets the key here. Each
asks for the password, except forgetting. With sign-in on, only an owner can. Turning it on also asks an owner's own password, once
one has it, as in 0377. History says what was done, never a key.

**Backups**
- Made while it is on, they are encrypted with the same keys. Turning it on also encrypts the backups already there, a new password
  is given to them too, and turning it off makes them ordinary files again. A plain one found later is pointed out, with a button.
- An encrypted backup goes back only with its keys. On another computer the page asks for the password and Secret Key it had.
- An ordinary backup put back into encrypted records needs a tick, and is encrypted as it goes in. The other way round needs a tick
  too, as those records become readable. Checks, Undo, today's passwords and 0372's step work as before.

## Proposed, for User 1 to confirm
- **One password for the records, separate from each person's own** (0367). The file is opened before the program can know who is
  there, and a person's password can be reset by an owner or a file, which must never open or lose encrypted records.
- Off by default, with the first-run page saying where to find it.
- Remembering the Secret Key starts unticked.

## Why we chose it
- It is what User 1 asked for: neither the paper nor the password is enough alone, so a guessable password on a copied file cannot be
  found by trying many.
- Memory only means there is no plain copy to leave behind after a crash.
- Writing after each change keeps the promise of 0009: what the program says is saved is on the drive.
- One file swap is the same on Windows, macOS and Linux.

## What else we considered
- **SQLCipher or another SQLite fork:** encrypts page by page and scales better, but it is a second build of SQLite to trust and to ship
  for each system, and User 1 approved one library.
- **A plain temporary file while open:** simpler, and a crash or a pulled stick leaves the records readable.
- **Writing only on close or every few minutes:** faster, and loses work.
- **Encrypting each value inside the database:** leaves names, dates, sizes and links readable, and breaks search and sums.
- **1Password's exact way of joining the two secrets** (the password through PBKDF2, the Secret Key through HKDF, the results combined
  with XOR). It lets their server take part without learning either, and we have no server. Feeding both to PBKDF2 needs both in the
  same way with less of our own code. The formats are not compatible.
- **Overwriting the old plain file:** flash drives keep old blocks anyway, so it would promise more than it does.

## What this costs us (the downsides)
- **Losing both the password and the Secret Key loses everything.** No recovery code, owner or reset file helps.
- The whole file is written for every change. With an example household of 2 MB that took about 0.01 seconds here; a slow stick or a
  much larger file is slower, and wears a stick more. A page that makes many changes writes many times.
- Memory holds the records two or three times over for a moment while saving.
- While open, records and keys are in memory. The operating system may write memory to disk (swap or hibernation), and a program
  already running as the same person could read it. Encryption guards a lost or copied file, not a computer somebody has taken over.
- Traces of the plain file can remain on the drive from before it was turned on. The page says so.
- Nobody can tell from the file that it was swapped for an older encrypted copy of itself.
- A copy kept elsewhere still opens with the password it had. New keys come only from turning it off and on.
- A remembered Secret Key means only the password guards the records from somebody using that computer account.
- An older version of Dashboard Plus cannot open the file; it stops with an error and does not change it.

## How hard it is to undo
Easy for a household: Turn encryption off. For the program: remove two files in `core/`, two in `web/`, three templates and the
hooks in `db.py`, `restore.py`, `backups.py` and `server.py`, after every household has turned it off. There is no migration.

## Open items
- **Sharing keys between people:** one password for everyone now. A wrapped data key for each person belongs to a later stage, with
  owners and groups (0371).
- **The TLS keys (0377), connection keys and PIN hashes are still plain files** in `data/secrets/`.
- Sync between computers will need its own use of these keys.
- Tried on Linux only. Windows and macOS run the same tests in CI; a real FAT stick pulled while saving was not tried.

## We should revisit this if
- Somebody loses their records because the kit was not kept.
- Saving feels slow, or a household's file grows past about 50 MB.
- A weakness is found in `cryptography`, or 1Password's advice on rounds changes.
