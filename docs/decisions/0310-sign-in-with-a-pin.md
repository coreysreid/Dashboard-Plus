# 0310. Sign in with a name and a PIN

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** User 1 for the direction (18 December 2026, below); Claude for the technical shape and every word
  on the page (delegated, following User 1's rule that every UI and UX choice is recorded).
- **Builds on:** 0309 (Who uses Dashboard Plus, stage 1), 0141 (no fraud-grade details: no PIN or password field in
  household data; this record makes one narrow, stated exception), 0100 (permanent record IDs), 0136 and 0202 (speed
  ceilings), 0140, 0306 and 0307 (sharing and restore keep the stricter answer), 0305 and 0308 (helpers' own yes).
- **Stage 2 of 5** of per-person logins. Stages 3 to 5 (whose records are whose, a yes between people, helpers,
  pairing, export and phones) are not built here and wait for User 1's choices.

## In plain words
Once two or more people use Dashboard Plus, Settings offers **Sign-in**. An owner chooses a PIN first, then gives
everyone else a first PIN, which each person changes the first time they sign in. Sign-in can be turned on only once
every person who uses Dashboard Plus has a PIN, so nobody is locked out. While it is on, each page asks who you are,
history names the person who made each change, and you are signed out after 30 minutes with nothing done.

Signing in does not hide anything yet: everyone who signs in still sees every record. The page says so. With one
person, nothing changes at all.

PINs are never kept as themselves, only as a scrambled check (a hash). If someone forgets theirs, an owner resets it,
or they use the recovery code they were shown once. If no owner can sign in, a file made in the data folder turns
sign-in off at the next start.

## User 1's words
- **Decision (User 1), 18 December 2026:** asked "Should each person in the household get their own login?",
  answered "Yes, before phones".
- **Decision (User 1), 18 December 2026:** "Everything is consent based."
- **Decision (User 1), 18 December 2026:** asked to accept Claude's picks for sign-in (a name and a PIN of 6 digits or
  more; forgotten PIN by owner reset, then a recovery code, then a reset file; off for one person, offered at two),
  answered "Use your picks".
- **Decision (User 1), 17 December 2026:** "all UI / UX decisions need to be recorded as per the project
  documentation."

## What we chose

### 1. What a person signs in with
- A name from Who uses Dashboard Plus (0309), chosen from a list, and a PIN of **6 to 12 digits**, numbers only.
- A PIN that is all one digit (`111111`) or counts straight up or down (`123456`, `987654`) is refused as too easy to
  guess. No other list of banned PINs is kept (a list would be guesswork and grow forever).
- The PIN is typed twice when it is chosen, and typed into a password box (`inputmode="numeric"`), so a phone or
  tablet shows a number pad and nothing is shown on screen.

### 2. How a PIN is kept, and why 0141 allows it
- Each PIN, and each recovery code, is kept only as `scrypt$n$r$p$salt$hash`: Python's own `hashlib.scrypt` with
  n = 2^14, r = 8, p = 1, a 32-byte result and a fresh random 16-byte salt for every PIN. A PIN is checked with
  `hmac.compare_digest`, so a check takes the same time whatever is typed. No new dependency.
- The PIN itself is never stored, logged, put in history, put in an error message or sent back to the page. A wrong
  or refused PIN re-shows an empty box.
- **0141 exception, stated narrowly:** 0141 keeps PIN and password fields out of household data, because household
  data is exported, kept ready for other computers, read by helpers and printed. This is not household data: it is
  Dashboard Plus's own sign-in, kept only as hashes, in its own two tables (`core__sign_in`, `core__sign_in_log`)
  that no module lists. Export, sync, the helper API, helper guides, print views, sheets and the record pages never
  read them (each is tested). 0141's rule for household records is unchanged: no list may hold a PIN or password.
- scrypt's numbers are the ones Python's documentation shows as a reasonable interactive cost (about a tenth of a
  second on an ordinary computer). They are stored with each hash, so they can be raised later without breaking old
  PINs.

### 3. Where it is kept (`core/migrations/0025_sign_in.sql`, `core/users_sign_in.py`)
- `core__sign_in`: one row per person who has a PIN (`user_uid`, `pin_hash`, `first_pin` 0/1, `recovery_hash`,
  `pin_set_at`, `wrong_tries`, `wait_until`, `session_version`). No foreign key to `core__users`, because a restore
  puts today's rows into an older copy whose list may differ (section 9).
- `core__sign_in_log`: every change to sign-in (`at`, `actor`, `action`, `user_uid`), shown on Settings, Sign-in under
  **Changes to sign-in**. Kept apart from the main history so the main history's export and helper reads never meet
  it.
- Both tables use `CREATE TABLE IF NOT EXISTS`, so re-running the step (as 0309's upgrade test does) is harmless.
- **Whether sign-in is on is a file, `sign-in-on.txt`, in the data folder** (its text is when it was turned on).
  Reading it asks the database nothing, so no page gets slower and no speed ceiling moved (section 12). A restore
  never touches it, so a restore keeps today's on or off. The downside: deleting that file turns sign-in off, the
  same as the reset file (section 7). Anyone who can do that can already read the whole data folder, which is not
  encrypted.
- The secret that signs the sign-in cookie is `sign-in.key` in the data folder, made once at first start from
  `secrets.token_bytes(32)`, readable only by the account that runs Dashboard Plus where the system allows. It is not
  in the database, so it is never in a backup, an export or anything kept for other computers.

### 4. When sign-in is offered, and the order of the first PINs
- **One person on:** Settings, Sign-in says it is not offered yet and why; nothing else changes and no page asks
  anyone to sign in.
- **Two or more people on:** the page shows three steps.
  1. **An owner chooses a PIN.** While sign-in is off anyone at the computer can do this (they could already change
     anything), but only for an owner and only while no owner has a PIN. The page shows that owner's recovery code
     once.
  2. **Everyone else gets a first PIN.** The owner signs in (allowed while off, so they can be named in history) and
     types a first PIN for each person. A first PIN can only sign that person in to **Choose your own PIN**; every
     other page sends them back there until they save their own. So the owner never knows the PIN a person ends up
     with, and a first PIN passed on by mistake cannot be used for anything else.
  3. **Turn on sign-in.** Refused until every person who is on has a PIN (a first PIN counts, so the household can
     never be locked out by someone who has not signed in yet), and it names who is still without one.
- A person who is turned off needs no PIN and cannot sign in. A person turned back on keeps the PIN they had; someone
  added while sign-in is on has no way in until an owner gives them a first PIN.
- **If the number of people drops back to one** while sign-in is on, sign-in stays on (the stricter choice). The owner
  can turn it off.

### 5. While sign-in is on
- Every page needs a signed-in person, except **Sign in**, **Forgot your PIN?**, **Sign out**, Help and the program's
  own scripts and styles. Save and exit needs a signed-in person too. Asking for any other page goes to Sign in, which then returns to that page (`next=`; only
  an address inside Dashboard Plus is followed, never `//` or another site). After a time-out the page says so.
- The page header shows "Signed in as <name>" and a **Sign out** link next to Save and exit.
- **Waiting counts are hidden** (the Review and helper counts in the header) until someone signs in, so a locked
  screen says nothing about the household.
- **History names the person.** Every change made while signed in records `user:<uid>` (0309's format), shown as the
  person's name. This is done by a temporary trigger on each request's own connection, which rewrites the "person"
  actor of new history lines, so no module's code had to change. The record's own `source` column still says
  "person", so the helper API, sync and Review see exactly what they saw before.
- **Who uses Dashboard Plus** can be changed only by an owner who is signed in while sign-in is on ("Only an owner who
  is signed in can change this list while sign-in is on. Nothing was changed."). While sign-in is off it works as in
  0309.
- **Everyone signed in still sees every record**, private lists too. Sign in and Settings, Sign-in both say so:
  "Signing in does not hide anything yet." Whose records are whose is stage 3.

### 6. Wrong PINs are slowed down
- After **5 wrong tries in a row** for one person, they must wait **30 seconds**; every further wrong try doubles the
  wait, up to **1 hour**. The right PIN ends the count; an owner resetting the PIN ends it too.
- During a wait the PIN is not checked at all (a right PIN typed then is refused too), and the page says: "Too many
  wrong tries for <name> in a row. Wait <time> before trying again. Nothing was checked."
- Wrong recovery codes, and wrong current PINs typed to change a PIN, make a new code or turn sign-in off, count the
  same way. The count is saved before the refusal is shown, so closing the page does not reset it.
- The 5th wrong try writes "made <name> wait after 5 wrong tries in a row" to Changes to sign-in.
- Why per person and not per computer: everyone is at the same computer. The downside: someone can make another person
  wait by typing wrong PINs on purpose; an owner can end the wait by resetting that PIN.

### 7. A forgotten PIN, in this order
1. **An owner who is signed in resets it** (Settings, Sign-in, "Reset <name>'s PIN"): the owner types a new first
   PIN, the person must choose their own at next sign-in, their old recovery code stops working, and every browser
   they were signed in on is signed out.
2. **A recovery code**, shown once whenever a person chooses their own PIN (and from **Make a new recovery code**,
   which needs their PIN). It is 12 letters and digits without look-alikes (no 0, O, 1, I or L), shown as
   `XXXX-XXXX-XXXX`; case, spaces and dashes are ignored when it is typed. It is kept only as a hash, works once, and
   is used on **Forgot your PIN?** with a new PIN; a new code is shown straight after. The code page is never cached
   by the browser.
3. **The reset file**, the last way back in when no owner can sign in: close Dashboard Plus, make an empty file named
   `turn-off-sign-in.txt` in the data folder, start it again. At start sign-in turns off, **every PIN and recovery
   code is cleared**, every session ends, the file is removed and Changes to sign-in records it. Settings, Sign-in
   explains this and says plainly that it gives nobody more than they already have: anyone who can reach the data
   folder can read everything in it, because the folder is not encrypted. Clearing every PIN (not just the owner's)
   means nobody's old PIN survives a step anyone at the computer could take.

### 8. Sessions
- Flask's own signed session cookie, named `dashboard_sign_in`, HttpOnly and SameSite=Strict, signed with
  `sign-in.key` (section 3). It holds only the person's permanent ID, a session number and when they were last seen;
  no PIN, no hash.
- **Time-out: 30 minutes with nothing done.** Each page moves the time on (written at most once a minute). 30 minutes
  is long enough to cook from a list and short enough that a computer left in a shared room does not stay open all
  evening.
- A session ends at **Sign out**, after the time-out, when sign-in is turned off, when the reset file is used, and on
  every other browser when that person's PIN is reset or they change it themselves (the browser they changed it on
  stays signed in). This uses a per-person `session_version`.
- All of this sits behind 0309's existing launch key and only-this-computer checks, which are unchanged.

### 9. Export, sync, helpers, backups and restore
- The sign-in tables, `sign-in-on.txt` and `sign-in.key` are **never exported, never kept ready for other computers
  and never given to a helper**. Helper keys and the helper API work exactly as before, whether sign-in is on or off;
  who sees what does not change.
- **Backups hold the scrambled checks (hashes)**, because a backup is a copy of the database. That is why a strong
  hash with a salt per PIN was chosen, and why the page says it.
- **A restore (and its Undo) keeps today's PINs, recovery codes, sign-in history and on/off state**, never the
  backup's. This way a restore cannot bring back a PIN someone changed because it was known, and cannot turn sign-in
  off. If the restored list has no owner who is on with a PIN while sign-in is on, sign-in turns off at once (written
  to Changes to sign-in), so the household is never locked out. The same check runs at every start.

### 10. Turning sign-in off and changing a PIN
- **Turn off sign-in** needs an owner who is signed in and that owner's PIN typed again. Everyone's PIN is kept, so
  turning it back on needs no new PINs.
- **Change my PIN** needs the current PIN; the recovery code stays the same.

### 11. Every word on the pages
The exact words live in `web/sign_in_page.py` (`ENDED`, `SIGNED_OUT`, `DONE`, `LOG_WORDS`), `core/users_sign_in.py`
(the refusals) and the `sign_in*.html` and `setup_sign_in.html` templates; each names decision 0310 at its top. In
short:
- **Sign in:** "Choose your name and type your PIN.", "Your name", "PIN", **Sign in**, "Forgot your PIN?"; with
  nobody set up, "Nobody has a PIN yet. An owner sets one up in Settings, Sign-in."; always "Signing in does not hide
  anything yet: everyone who signs in sees every record, private lists too. Whose records are whose comes in a later
  step."; after a time-out "You were signed out after 30 minutes without use. Sign in again."; after Sign out
  "Signed out."
- **Forgot your PIN?:** "Your name", "Recovery code", "New PIN", "New PIN again", **Set my new PIN**.
- **Choose your own PIN:** "<name>, you signed in with a first PIN an owner gave you. Choose your own now, so only you
  know it.", **Save my PIN**.
- **Your recovery code:** "Write this down or print this page, and keep it somewhere safe away from this computer.
  With it you can choose a new PIN if you forget yours.", the code, "It is shown only now. Dashboard Plus keeps only
  a scrambled check of it, so it cannot show it again. If you lose it, make a new one in Settings, Sign-in.",
  **I have written it down**.
- **Settings, Sign-in:** whether it is on, "Signing in does not hide anything yet." with the same sentence as above,
  the hashes, backups and restore paragraph, the slow-down sentence, "Not offered yet", the three numbered steps
  ("1. An owner chooses a PIN", "2. Everyone else gets a first PIN", "3. Turn on sign-in"), **Save the owner's
  PIN**, "Give <name> this first PIN" or "Reset <name>'s PIN", **Turn on sign-in**, **Turn off sign-in** (with "Your
  PIN"), "Your PIN, <name>" with **Change my PIN** and **Make a new recovery code**, "If someone forgets their PIN"
  (the three ways, in order, with the sentence about the unencrypted data folder) and "Changes to sign-in".
- **After a press:** "Saved. They choose their own PIN when they first sign in.", "Their PIN was reset. They choose
  their own PIN when they next sign in, and they were signed out.", "Sign-in is on. Everyone signs in with their name
  and PIN from now on.", "Sign-in is off. Everyone's PIN is kept, so turning it back on is one press.", "Your PIN was
  changed. Your recovery code is the same."
- **Refusals** all end by saying nothing was changed or checked: PIN length ("A PIN is 6 to 12 digits, numbers only,
  so nothing was changed."), too easy to guess, the two PINs differ, wrong PIN ("That PIN is not right for <name>."),
  wrong recovery code, the wait (section 6), owner first, owners only, person not on, no PIN yet, "Use Change my PIN
  for your own PIN", already on or off, not offered yet, and for Turn on "Every person who is on needs a PIN before
  sign-in can be turned on. Still without one: <names>."
- **Changes to sign-in** lines (who, then): "chose the first owner's PIN for <name>", "gave <name> a first PIN",
  "reset <name>'s PIN", "chose their own PIN", "changed their PIN", "used their recovery code and chose a new PIN",
  "made a new recovery code", "turned sign-in on", "turned sign-in off", "turned sign-in off with the reset file and
  cleared every PIN", "turned sign-in off because no owner who is on had a PIN", "made <name> wait after 5 wrong
  tries in a row".
- **Elsewhere:** the header's "Signed in as <name>" and **Sign out**; Settings' link "Sign-in: a name and a PIN for
  each person who uses Dashboard Plus"; Who uses Dashboard Plus says whether sign-in is on and, while it is, that only
  an owner who is signed in changes the list ("Only an owner who is signed in can change this list while sign-in is
  on. Nothing was changed."); Export my records says "The program's own keys and passwords, and everyone's sign-in
  PINs, are never in it either."; Help, "What your other computers get", has a new section "Signing in with a name and a
  PIN".

### 12. Speed
No speed ceiling was raised. Whether sign-in is on is a file (section 3), and the database is asked about the
signed-in person only when a sign-in cookie is present, so a household with sign-in off asks exactly what it asked
before. Names in history are read once per request (`db.kept_read`).

## Why we chose it
- User 1 asked for per-person logins before phones, with everything consent based; a name and PIN is the smallest
  sign-in that works on a shared computer and later on a phone.
- A household must never be locked out of its own records: hence owner first, first PINs that must be changed, Turn on
  only when everyone has a PIN, the start-up and restore checks, and the reset file.
- A PIN is short, so the hash is slow and salted and wrong tries are slowed down; a stolen backup gives no PIN cheaply.
- Nothing that leaves the computer changes, so no consent answer from earlier stages can loosen.

## What else we considered
- **Passwords instead of PINs:** harder to type on a phone and more often written down; the slow-down makes 6 digits
  workable on one computer.
- **Keeping on/off in the database:** cost one database question per page, which pushed the Home and Stock item pages
  one over their speed ceilings.
- **A per-computer lock-out after wrong tries:** would lock the whole household out because of one person.
- **A reset file that clears only the owner's PIN:** leaves everyone else's old PIN in place after a step anyone at
  the computer can take.
- **Keeping the backup's PINs on restore:** would bring back a PIN someone changed because it was known.
- **Members resetting each other's PINs:** left to owners only (stricter).

## What this costs us (the downsides)
- Backups hold PIN hashes. Six digits is a small space; scrypt slows a guesser but does not stop a determined one with
  the backup file. The data folder is not encrypted either, so sign-in protects against someone at the keyboard, not
  someone with the files.
- Anyone who can delete `sign-in-on.txt` turns sign-in off. That person can already read the data folder.
- Someone can make another person wait by typing wrong PINs.
- 30 minutes may be too short for some households and too long for others; it is not a setting yet.
- Signing in does not yet hide anything, which may surprise someone who expects it to.

## How hard it is to undo
Medium. Turning sign-in off returns every page to how it was. Removing the feature means dropping two tables, three
files in the data folder and the pages; history lines that name a person stay readable.

## We should revisit this if
- Stage 3 (whose records are whose) needs sign-in in a different shape.
- Phones need a different way to sign in (stage 5).
- Households ask for a different time-out, or find the slow-down too strict or too loose.
- A real lock-out happens despite these checks.
