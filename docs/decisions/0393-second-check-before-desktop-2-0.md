# 0393. Second check before desktop 2.0

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decided by:** User 1 (polish 2.0 on all three platforms); Claude (what was checked and fixed, delegated)
- **Builds on:** 0387 (the first check), 0375 (private lists), 0376 (encryption), 0381 and 0390 (sync), 0391 (Text size), 0392 (speed)

## In plain words
We used the parts of the program the first check did not reach: putting backups back with encryption or sync on, erasing something you had shared, old data files, and two people taking turns. No records were lost. One page still told somebody how many people and pets live here after those lists were hidden. That is fixed, and restoring now says more plainly what will happen.

## What we chose
**Decision (User 1), 24 December 2026:** "Aim for a polished 2.0 release across all three platforms. Implement recommend decisions ... I'll review ... on the 27th".

The rest is **Project decision**.

**Found and fixed:**

| Found | How serious | Now |
|---|---|---|
| The days of cover kept each day say how many people and pets were counted. Somebody who cannot see People or Pets still saw those numbers on the supply's page and in the export | Medium, privacy | Those kept days are left out for them. The owner still sees them |
| With another computer connected, a restore said everything added later "is replaced". The next sync then brought it back without asking. Help said the sync "asks about every difference" | Medium | The page and Help both say that what only the other computer has comes back by itself, and that the rest is asked about on Review |
| Somebody with every list hidden was told "Neither this backup nor your records now have any records yet" | Low | It says there is nothing to compare in the lists they can see |
| After a lost USB stick, nothing said where the second copies on this computer are | Low | Restore from a backup names the folder, when it holds copies of another data folder |
| With only one of the two practice lists hidden, the other linked to a page that is not there | Low | No link |

**Checked, and nothing wrong found:**

- A plain backup into encrypted records, and the reverse, each with Undo. Owners, shares and text size stayed.
- The same with two encrypted computers that sync.
- Erasing a record that was shared: it goes from the other person's page and no trace is left in the data folder. Only the owner can erase it. A list that crosses to another computer refuses the erase and says why.
- Two people in turn on one running program, in all four examples: nothing of one person in the other's pages.
- A change made and then read, in the Garcia and Smith examples: never an old answer.
- Data files from the three older versions we keep, plain and encrypted, then with Sign-in, a private list and sync turned on.
- Each list hidden in turn in the Smith and Nguyen examples, and looked for on every page and in the downloads.
- Odd answers in every form while a list is hidden: refused in plain words, never a crash.
- Every export and print, with each list hidden in turn, in the Garcia example.
- Review's "Needs a choice" rows and the Settings tiles at Largest, on a wide, a middle and a phone-sized window.
- Journeys J4, J5 and J7 from start to finish.

## Decisions taken for User 1 to review (2.1)
1. **Kept days of cover are hidden whole** from somebody who cannot see People or Pets. The other choice is to show the days and leave out only the numbers of people and pets, but the days and the litres together give the number away.
2. **After a restore, sync still brings back what only the other computer has.** It loses nothing, and the page now says so. The other choice is to stop syncing at a restore until somebody answers.
3. **The other data folders' copies are pointed to, not listed.** They may be another household's. The other choice is to list them and restore with one press.

## Left, with how serious each is
- **Low:** Text size cannot be changed on a paired device. It uses what the person chose on the main computer.
- **Low:** erasing a record does not say first who it is shared with.
- **Low:** replies to connected programs still say "Helpers" (0354 keeps their words as they are).
- **Low:** a person added after a backup was made is gone after that backup is put back, unless they own a list or are in a group.
- **Only partly checked:** odd answers with a list hidden. Every form was tried with 23 different lists hidden in the Smith example and with four in Nguyen and Taylor, not with every list. Exports and prints with a hidden list were tried in full only in the Garcia example.
- **Not checked:** a real phone, a real Windows PC or Mac, a screen reader, and two real computers.

## Why we chose it
- The faults were again where two features meet. Each one had passed its own tests.

## What else we considered
- Asking about every difference after a restore: a large change to sync just before a release.

## What this costs us (the downsides)
- Somebody who cannot see Pets loses the whole chart of kept days, not only the pets.
- The scripts used for the check are not kept. `tests/test_qa_0393.py` keeps a test for each fault.

## How hard it is to undo
Easy. No saved data changes.

## We should revisit this if
- User 1 wants a different answer to any of the three above.
- Somebody restores to get rid of a mistake, and the sync brings the mistake back.
