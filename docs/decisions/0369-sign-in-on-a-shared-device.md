# 0369. Sign-in on a shared device, with an optional PIN

- **Status:** Accepted for what User 1 decided; the parts marked "Proposed" are Claude's and wait for User 1
- **Date:** 2026-12-23
- **Decided by:** User 1 for one password per person with a PIN as an optional shortcut; Claude for how it is built
  (delegated)
- **Builds on:** 0309 (Who uses Dashboard Plus), 0367 (one password per person), 0368 (the second approval); stage 7 of
  0334. It takes the place of the PIN sign-in of 0310, which was never merged

## In plain words
When two or more people use one computer, an owner can turn on sign-in. Each person then types their name and password
to open Dashboard Plus. It is off until an owner turns it on, and one person alone never sees it. A short PIN can be
set as a quicker way back in, on that computer only.

## User 1's words
- **Decision (User 1), 22 December 2026,** on the plan's questions, "Use its picks": one password for each person; a
  PIN is an optional shortcut on one device; approving something sensitive always needs the password.

## What we chose
- **Off by default.** Offered once two or more people are on. An owner turns it on, or off, with their own password,
  and only when everyone who is on has one, so nobody is locked out by surprise.
- **While on, nothing opens without somebody signed in,** except Sign in, Forgotten password, Help and Save and exit,
  and those say nothing about the household. Connections keep working with their own keys.
- **Who is signed in is held in memory only.** It ends after 30 minutes without use, on Sign out, when Dashboard Plus
  closes, when that person is turned off, and when their password changes. The browser holds a random token, nothing
  else.
- **History names the person** (`user:<uid>`). Records are the same as before, and older lines are not relabelled.
- **A first password** an owner gave has to be changed before anything else opens, and the page says an owner gave it.
- **The PIN:** 6 to 12 digits, set with the password, only on this computer. After five wrong tries in a row it stops
  until the password is used; each try is counted before it is looked at. A new password removes it. It is never
  accepted where a password is asked for.
- **Where it is kept:** whether sign-in is on, and a slow salted hash of each PIN, in `data/secrets/sign-in.json`. That
  is this device's own file, so no backup, export or copy for another computer holds a PIN. A damaged file means
  sign-in stays on with no PINs.
- **While on, only an owner** changes Who uses Dashboard Plus or gives a new person their first password, and nobody
  removes a password.
- **Ways back in:** the recovery code on the sign-in page; an owner's reset; then the reset file of 0367, which also
  turns sign-in off. A restore keeps today's passwords and leaves sign-in on. If no owner in the restored list has a
  password, sign-in turns off with a line in history.

## Proposed, for User 1 to confirm
- Sign-in turning off by itself in that one case. The other choice is to stay locked until the reset file is used.
- A member who is signed in can still restore a backup, change settings and make connections, as now. The plan gives
  those to an owner; it fits better with stage 8, when records have owners.

## Not built here
- **Hiding anybody's records.** That is stage 8, and which lists belong to one person is a question User 1 has not
  answered yet. The pages say plainly that everyone who signs in sees everything.
- **Erase for good for an owner only.** The plan puts it in this stage, but decision 0335 is not on this branch.

## Why we chose it
- A shared kitchen computer is the only place where a sign-in helps, so nobody else should meet one.
- The PIN of 0310 was the only secret. Six digits are too few to guard what leaves the house, so the password comes
  first and the PIN only saves typing.
- Memory only is simple: nothing to steal from the disk, and nothing to clean up.

## What else we considered
- **A signed cookie with a key in the data folder (0310):** it survives a restart, and adds one more secret to keep.
- **The PIN's hash in the data file:** it would be in every backup, and six digits can be guessed from a copied hash.
- **Sign-in for everyone from the start:** a password at every opening, for most households for nothing.

## What this costs us (the downsides)
- Six digits can still be guessed quickly by somebody who copies the file and has a computer to try them all. The PIN
  only opens this computer's program, and that person already has the household's files.
- Whoever can open the data folder can read the data file or remove the sign-in file. This is a door, not a safe.
- Something half typed when the 30 minutes run out is lost.
- Wrong tries for somebody else's name can make them wait, for up to an hour.
- Until stage 8, signing in gives history a name and nothing more between the people who can sign in.

## How hard it is to undo
Easy. Turn it off, or delete the one file. Lines in history keep the names.

## We should revisit this if
- Stage 8 gives records owners, or a second device joins.
- People keep losing what they typed to the time-out.
