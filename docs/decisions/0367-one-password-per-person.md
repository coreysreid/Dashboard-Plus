# 0367. One password per person

- **Status:** Accepted for what User 1 decided; the parts marked "Proposed" are Claude's and wait for User 1
- **Date:** 2026-12-23
- **Decided by:** User 1 for one password per person and for asking for it before sensitive details are shared (recorded
  in 0334); Claude for how it is kept and the page (delegated)
- **Builds on:** 0141 (no fraud-grade details), 0309 (Who uses Dashboard Plus), 0334 (accounts, devices and
  connections, stage 5). Reuses parts of pull request #416 (0310), which is not merged.

## In plain words
Each person in Who uses Dashboard Plus can set one password in Settings, **Your password**. Nobody has to. A household
that sets none sees nothing new except the link. The password does not lock the program: it is for saying yes to
sharing something sensitive, which comes next (0368).

## User 1's words
- **Decision (User 1):** One password per person. The PIN of 0310 is an optional shortcut on each device, and sensitive
  approvals always need the password. (22 December 2026, "Use its picks".)
- **Decision (User 1), 20 December 2026:** "Sensitive content approval gives a pop up or second screen approval with
  password."

## What we chose
- **Set a password, Change it, Remove it.** Changing, removing and making a new recovery code ask for the password now.
- **Only a check is kept, never the password** (`core__passwords`, core migration 0030): a scrypt hash with its own
  random salt, from Python's own library. A try takes about a fifth of a second and 32 MB, so guessing is slow. The
  cost is written into each hash, so it can be raised later. The table itself refuses anything not shaped like a hash.
- **This is a narrow exception to 0141.** It is the program's own sign-in, not a household record. No record may hold a
  password, PIN or code, as before.
- **Nothing gives it away:** no page, form, refusal, log, saved report, export, sync line, connection or list of
  backups holds a password, a recovery code or a hash.
- **At least 12 characters,** and not one easy word, a name, a repeat or a run of keys. No rules about symbols. The page
  suggests four ordinary words.
- **After five wrong tries in a row there is a wait:** 30 seconds, then double each time, up to an hour. Every way in
  counts towards the same wait, and it survives a restart.
- **Forgotten:** a recovery code shown once; or an owner, with their own password, gives a new one, which must be
  changed before it can approve anything; or an empty file named `remove-passwords.txt` in the data folder, which
  clears every password at the next start.
- **A restore keeps today's passwords.** An old backup never brings back an old password or takes away a newer one.

## Proposed, for User 1 to confirm
- The program still opens with no password even after one is set. Being asked as it opens is a separate choice, made
  on purpose (0369).
- While nobody signs in, whoever is at the computer can set the first password for any person who has none. Once an
  owner has one, only they can give another owner theirs.

## Why we chose it
- It asks nothing of a household that does not need it, as the plan promises.
- A password long enough to keep people out can guard medical and money details; six digits cannot.
- Everything used is already in Python, so there is no new dependency.

## What else we considered
- **A PIN as the only credential (0310):** too short to guard sensitive details. It returns as a shortcut in 0369.
- **Lock the program as soon as one password exists:** a surprise for a person who only wanted to share one list.
- **Keep the hashes in a file outside the data file,** so backups have none. Then a file lost or copied apart from the
  records would lock people out or let old passwords back. A long password behind a slow hash is safe enough there.
- **bcrypt or Argon2:** as good or better, and each needs a new library.

## What this costs us (the downsides)
- One more thing to forget. The reset file means whoever can open the data folder can clear passwords, but that person
  can read the records anyway.
- Backups hold the slow hashes, so someone with a backup can try guesses at their own pace. A weak password would fall.
- Somebody in the home can make the owner wait by typing wrong passwords.
- A password "set by" a person means set in their name: until people sign in, the program cannot know who typed it.
- Core migrations 0028 and 0029 are empty here, only to keep the numbers without a gap until the consent work and the
  main branch are joined.

## How hard it is to undo
Easy. Remove the page and drop the two tables; no record depends on them.

## We should revisit this if
- People set a password and then cannot get back in.
- Guidance on scrypt's cost rises, or the computer people use makes a try take more than a second.
