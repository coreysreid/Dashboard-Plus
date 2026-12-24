# 0378. Share only some details of a private list, and see what others share on one screen

- **Status:** Accepted, second and third of three steps built
- **Date:** 2026-12-24
- **Decided by:** User 1 for the shape; Claude for how it is built (delegated)
- **Builds on:** 0371 (the answer this carries out), 0375 (who owns each list), 0351 (what is sensitive), 0367 and 0368
  (passwords, the second approval), 0123 (Show), 0374 (the look)

## In plain words
If a list is only yours, you can let a person or a group read just the details you tick, such as a name and a phone
number, and nothing else of it. A new page, **Shared with me**, shows everything others share with you on one screen, and
says on every row whose it is.

## User 1's words
**Decision (User 1), 23 December 2026:** "Accounts are per person. Data can be set up in individual / private or joint /
group. It should be chosen. As a scout leader for example might need the medical information collected for the scouts on
hand for the group rather than just access to all private medical records. I guess private could work with limited shared
access, but I guess then I would need a specific group view to see shared data from others on one screen".

**Confirmed (User 1), 24 December 2026:** an owner for each list, named groups, limited sharing of named details, and a
group view that marks whose each part is.

## What we chose
- **What is shared is a detail of a list,** for every record in it, also later ones. Settings, **What I share** shows each
  list that is only yours and who reads which details, with Change and **Stop sharing**. Nothing is ticked at first.
- **Who can share:** only the one person a list belongs to. **With whom:** another person here, a group they are in, or
  everyone in the household. For a group that includes people who join later, and the page says so.
- **Sensitive details are off until ticked, and need the owner's own password** (0368): private details, any detail of a
  private or health list, one the household marked, and one that says who to ask or where a code is kept. The private
  ones also wait behind Show for the reader. If a detail becomes sensitive after it was shared, it stops until the
  owner gives their password. Adding somebody to a group that is given something sensitive asks for the leader's password.
- **The list itself stays hidden, exactly as in 0375.** The shared details are read in one place (`core/users_shares.py`)
  and shown on one page. They are not added to the reader's lists, search, sheets, exports, counts or views, so nothing
  there has to remember to leave the rest out. Only the shared columns are asked of the data file, and a sensitive one
  not even that until Show is pressed. A record with none of the shared details filled in is neither shown nor counted.
- **A connection reads nothing more.** Nobody's connection reads what is shared with its person. The owner's own
  connection reads a list only when the owner ticks it on Connections (0351), as before.
- **A link** (whose document it is) is named only if the reader can see the list it points into, or that name is shared
  with them too.
- **Shared with me** is in the menu while somebody is signed in, also on a paired device. A tile for each person and group
  comes first, then their lists, with Whose on every row. Shared details are for reading, with no way to the record. A
  group's own lists (0375) are there too, each record with a link, since its people can open it. A date that a list
  watches has the yellow or red light, but never where the light would depend on a detail that is not shared.
- **It ends by itself** when the list gets another owner or the owner leaves the group, and rests while the owner is turned
  off or sign-in is off. Every change is one line in history, with names of details and never what they hold.
- **A restore keeps exactly what is shared today,** so an old copy never shares something again.
- **Core migration 0033** adds one table, `core__list_shares`. An older data file starts with nothing shared.

## Why we chose it
- Keeping the list hidden and adding one page is safer than showing half a list on every page: a page nobody thought of
  shows nothing, instead of too much.
- One owner and named details is the shape User 1 described, and short enough to check at a glance.

## What else we considered
- **Show the list with fewer columns on the usual pages.** Every page, sheet, count and connection would then have to
  respect it, and each one forgotten would leak.
- **Choose records as well as details.** Useful later. It is one more thing to get wrong, and harder to see at a glance.
- **Let the owner allow a reader's connection too.** Then somebody else's program would hold private details. Left out.

## What this costs us (the downsides)
- A list belongs to one person as a whole (0375). Two people cannot each keep their own private Important details list in
  one household's records, so a leader sees details of each member's list only where those are different lists. Records
  of one list with different owners would need its own decision.
- What is shared cannot be exported, searched or put on a printed sheet by the reader. The page itself can be printed.
- What somebody has read, written down or printed cannot be taken back.
- An ordinary detail may hold something private, such as an address in a note. Only the owner can judge that.
- Somebody with this computer's own administrator login, or a backup, can read everything unless it is encrypted (0376).
- Money's categories and files kept with a record cannot be shared this way.

## How hard it is to undo
Easy. Without the page and its table every private list is simply private, as in 0375.

## We should revisit this if
- People ask to share some records and not others, or for each person's own records inside one list.
- A leader needs what is shared in a printed sheet.

## Checks
`tests/test_sharing_0378.py`: a group leader's one screen, every address with the list's name, every page reached from any
other, an export and a connection, passwords, Show, stopping, a new owner, leaving, an older data file and a restore.
