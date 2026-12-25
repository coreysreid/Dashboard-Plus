# 0390. Sync tried between two real programs, and what that changed

- **Status:** Accepted; the choices below are for User 1 to review for 2.1
- **Date:** 2026-12-25
- **Decided by:** User 1 (a polished 2.0 on all three platforms, recommended choices taken); Claude (what was tried and how it was fixed)

## In plain words
Sync (0381) had only been tried with two households inside one program. Now two real copies of Dashboard Plus have synced with each other over a network, through every step a household would press. No record was lost or doubled when a sync was stopped. One rare case could bring an old value back without asking, and several messages were wrong or unhelpful. All of these are fixed.

## What we chose
**Decision (User 1), 24 December 2026:** "Aim for a polished 2.0 release across all three platforms".
**Decision (User 1), 24 December 2026:** "Implement recommend decisions based on previous answer and I'll review what's published on the 27th and we can push a 2.1 with any changes that might be needed."

The rest is **Project decision**. What the trial found, and what changed:

- **An old data folder put back by hand could win silently.** A backup put back inside the program starts a new count, so the next sync asks about each difference. A data folder copied back in the file manager does not, and its old values looked like new changes. Now each sync leaves the same random mark on both computers. If the joined computer names an older mark, everything that differs is asked about. The main computer accepts the previous mark too, but only until the joined one says it saved its part.
- **A sync stopped half way said "Everything both computers share is the same on both", on both.** Both now say it was stopped, that nothing is lost and that the next sync goes on. That sentence was also untrue after any later change, so it now says that the last sync finished.
- **A wrong date said "The computer at that address is not…, take it off the list and join again".** It now says the date or time looks wrong on one of the two, and to set it. Half a day out does not matter.
- **The 16 MB limit held in one direction only.** The main computer could send up to 64 MB, after which the joined one could never send it back. Now it holds both ways, is checked before anything is saved on either computer, and says what to do.
- **A full or busy drive** gave the "unexpected problem" page, or advice to update both computers. It now says which computer could not save.
- **A main computer that takes long** was "Could not reach". It now says to wait and press again. Connecting gives up after 15 seconds instead of 110.
- **"Could not reach"** now also names a locked main computer, whose records are encrypted and wait for the password.

**Words on Review.** A "Needs a choice" row says what each computer has, then **Keep this computer's** or **Keep the other computer's** (for a deleted record, **Keep it on both** or **Delete it on both**), and what happens next. It no longer says "changed on both since both last agreed", which nobody can know after a backup is put back.

**Windows and Mac, from reading the code:**

- Windows refuses to replace a file that a virus scanner or another page has open. Encrypted records already tried again for a second and a half. Now every small file the program replaces does, with one shared function, `db.replace_file`: the connected computers, certificates, sign-in, connections, backups and a restore.
- A Mac renames itself when the network has another of the same name. That name was how the program knew its own computer, so a rename would have shut the door and ended every sync. It now uses the Mac's own hardware number, and the name only if there is none.
- macOS 15 asks before an app may reach another computer at home. The Mac app now says why it asks.
- A key file half written when the power went stayed in the folder. It is cleared at a later save, once it is an hour old.
- Paths, line ends and certificate files needed no change: paths are built with `pathlib`, the files are written as bytes, and the home certificate is given to `ssl` as text and not through the system's certificate store.

No migration and no new dependency. The mark is kept beside the household's identity, in `core__sync_state`.

## Decisions taken for User 1 to review (2.1)
Each is the recommended choice, with the one not taken.

1. **After an old folder is put back by hand, every difference is asked about**, as after a backup. Not taken: the folder's old values win, or the other computer's do.
2. **A wrong clock stops the sync and says so.** Not taken: ignore the date, because this computer already knows the other one's certificate. The date is what ends an old certificate.
3. **16 MB packed in both directions, about 16 MB of long notes or tens of thousands of short records.** Not taken: a larger limit, or sending in parts, which needs its own work.
4. **The buttons say "Keep this computer's" and "Keep the other computer's"**, with each computer's name beside its value. Not taken: the name on the button, which gets long.
5. **The program does not go by a Mac's name.** A renamed Mac is still the same computer; a renamed Windows or Linux computer turns on Other devices at home and joins again, as before.

## Why we chose it
- Asking once costs a press. An old value that wins silently is found months later, if ever.
- A message that says "join again" for a wrong date makes a household undo a working connection.

## What else we considered
- **Comparing dates to notice an old folder:** 0381 compares no clock, for good reason.
- **Marking the folder outside the data file:** it would be copied back together with the data file.

## What this costs us (the downsides)
- The tests start real programs, so they add about half a minute of work to the full run.
- If both folders are put back by hand to the same earlier sync, the mark matches. That is right: both are then as old as each other.
- If the power goes at one exact moment and an old folder is then put back before the next sync, the mark cannot tell.

## What was tried, and what was not
**For real, on one Linux computer:** two copies of the unchanged program, each with its own data folder, port, computer name and network address, joined by a virtual network cable. Everything went through the pages: first-run questions, passwords, Sign-in, Other devices at home, Sync, every list answered, the code, and Sync now. Then: changes, choices and deletions both ways; stock used on both; the program killed at four moments; the main computer off, turned off or locked; clocks from 3 years behind to 200 days ahead; a backup put back on either; an old folder put back; one encrypted, then both; Rosa's own list and a group's list with Leo's laptop, looked for in every file; more than 16 MB; and four of the example households whole. Separate runs of random changes with random stops, inside one program, ended with the same records on both, but for one: the same door between the same two places had been written on both computers. A list may not hold that twice, so both rows waited on Review, which says why. Deleting one of the two settled it, and Review now says "change or delete".

**The tests** (`tests/test_sync_real_0390.py`) start two real programs on `127.0.0.1` and repeat the important parts.

**Only two physical computers can confirm:**
- Real Wi-Fi, a router that keeps devices apart (guest networks), sleep in the middle of a sync, and a changed address.
- The Windows firewall question, and a network Windows calls Public.
- The macOS question about the local network, its words, and what happens after Don't Allow.
- That the Mac's hardware number is read inside the finished app.
- A virus scanner holding a file, and a drive that is really full.
- A computer with a VPN on: the program may offer the VPN's address and not the home one.

## How hard it is to undo
Easy: each fix stands alone. Without the mark, sync works as in 0381.

## We should revisit this if
- Households meet the 16 MB limit.
- "Needs a choice" lists appear that nobody can explain.
- A Mac or Windows computer says its connected computers are gone.
