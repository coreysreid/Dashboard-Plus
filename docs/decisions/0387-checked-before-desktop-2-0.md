# 0387. Checked before desktop 2.0

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decided by:** User 1 (polish 2.0 on all three platforms); Claude (what was checked and fixed, delegated)
- **Builds on:** 0335 (Erase for good), 0375 and 0378 (private lists and sharing), 0376 (encryption), 0377 (other devices), 0379 (detail levels), 0381 (sync), 0382 (Read and Edit)

## In plain words
Every page was opened as different people, with the new features switched on together. Four places said, or kept, more than they should about a list somebody may not see, and some buttons did not work. All of these are fixed.

## What we chose
**Decision (User 1), 24 December 2026:** "Aim for a polished 2.0 release across all three platforms... I'll review what's published on the 27th and we can push a 2.1".

The rest is **Project decision**. The example households were opened as one person without Sign-in, as an owner, as a member, on a paired device, in Read, at each detail level, encrypted, locked and unlocked, and as two computers that sync. In the Garcia example, every form was sent with odd answers, and each list was hidden in turn and looked for on every page as somebody else; the Smith example was partly done the same way.

**Privacy, fixed:**

| Found | How serious | Now |
|---|---|---|
| Erase for good, done by somebody a list is hidden from, left the erased words in unused parts of the data file. The page did say a trace was left | High | The whole file is rebuilt, as for anybody else |
| "Is my data healthy?" gave a hidden list's internal name beside a broken link | Medium | It says "elsewhere in the data file" |
| Sync's "What happened" gave numbers that included changes in another person's list | Medium | No numbers for somebody who cannot see every list |
| Home linked to Questions and Practice runs that were another person's, so the link led to "does not exist" | Low | Not offered |

**Did not work, fixed:**

- In Read, Show was missing or refused on bars, calendars, daily pages, timelines, clinic pages, Money and Shared with me. So were printing a view with details and the health export.
- On a paired device, the Read and Edit switch was refused, and the menu had no "Your areas".
- One hidden list, such as Important details, took all of People out of the menu.
- Start here on Home could offer Money back, which fills up by itself, as a first thing to do.

**Words, fixed:** decision numbers on the badge at the top and in Help; "record(s)" and "cannot be done yet" when a delete is refused; a repair in History said "The program" and not who pressed it; Set up my home said Places was switched off when it was somebody else's; All modules described My views wrongly and offered a paired device pages it cannot open; "Sign out" lost the name on two pages.

## Decisions taken for User 1 to review (2.1)
1. **Read lets you look at private details.** Show, printing and the health export work in Read, because they change nothing. Read is not a privacy lock. The other choice is to hide Show in Read.
2. **No sync numbers for somebody who cannot see every list.** They read "synced with" and the computer's name. The other choice is to count only their lists, which needs the numbers kept per list.
3. **An area stays in the menu when one of its lists is hidden**, unless the hidden list has the area's own name.
4. **A paired device has the Read and Edit switch**, the one thing under Settings it can change.
5. **A blocked delete says "something else that is kept"** when a hidden list links to the record. It tells that something exists, not what or whose. Without it, nobody would know why the delete is refused.
6. **Sign-in asks for a real name while somebody is still called "Me".** It is a note and does not stop anything.

## Left, with how serious each is
- **Low:** on a paired device a few links (settings links on Set up my home, the country pack, questions and Things to do; Import on Review) open a page saying "Only on the main computer", with a way back.
- **Low:** a few replies to connected programs still say "Helpers", the old name of Connections. Help explains it, and a program may look for those words.
- **Low:** `docs/JOURNEYS.md` J2 says use-by dates are "remembered from last time". Stock in does not fill one in.
- **Not checked here:** a real phone, a real Windows PC or Mac, a screen reader, and two real computers on a home network.

## Why we chose it
- Each feature had its own tests. The faults were where two of them met.

## What else we considered
- Rewriting how lists are hidden: too large just before a release, and no page showed a hidden record.
- Leaving the small wording: it is what a new household reads first.

## What this costs us (the downsides)
- Somebody who cannot see every list learns less about a sync.
- The program must put its hiding views aside for a moment while it rebuilds the file. Nothing is read in that moment, and they are put back even if the rebuild fails.
- The check of every page was done by scripts that are not kept. `tests/test_qa_0387.py` keeps a test for the faults, not the whole sweep.

## How hard it is to undo
Easy. No saved data changes. What was erased stays erased.

## We should revisit this if
- User 1 wants a different answer to any of the six above.
- A new feature adds a page or a count that covers every list.
