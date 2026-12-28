# 0408. A person's own medicines and visits can be shared with a connection, by choice

- **Status:** Accepted
- **Date:** 2026-12-28
- **Decided by:** User 1 ("Yes it should be a choice, depending on the situation it may be required to be shared so their should be the capacity", 28 December 2026); Claude for how it is done (delegated)
- **Changes:** 0120 and 0368, which said these lists are never given to a connection
- **Builds on:** 0305 (health lists), 0353 (What crossed), 0368 (the second approval), 0407 (labels)

## In plain words
Medicine doses, medicine plans, doctor visits and pets' treatment times could never be read by a connection. A household
may need to share them, with a carer's program for example. Now an owner can say yes to each one, by name, with their
password. Nothing is shared until they do.

## Decision
- **Each list has its own box** on the connection's card, under Include sensitive details?, labelled
  "Sensitive: medical". It is off until ticked.
- **Three things are needed:** that box, Let it use health lists, and an owner's password on the second page. Where a list
  belongs to one person (0375), only that person can say yes.
- **Read only.** A connection can never suggest or change anything in these lists.
- **A program has to ask,** with `include=sensitive`. Without it the list is answered as one that does not exist.
- **Never by accident:** a part, Let it use health lists, and Give it everything do not give them. Needs attention never
  repeats them.
- **Taking back is one untick, with no password.** Taking back health lists takes these back too. A restore takes them
  back.
- **It is written down:** What crossed counts each read, and Who gave it what, and when names the yes.
- The card says when a connection lacks a list these need, such as People, to know whose dose it was.
- Money's bank file layouts are still never given.

## How it is kept
In `core__connection_sensitive`, with `*` in place of a detail, beside each sensitive detail that was shown. There is no
migration, and an older version of the program ignores the `*` and gives nothing.

## What this costs us (the downsides)
- What a program has read cannot be taken back. An online AI service keeps its own copy. Both pages say so.
- It covers the whole list, so everyone's records in it. A yes for one person's medicines only is not built.

## How hard it is to undo
Easy: delete the `*` rows and every connection is back to reading none of these lists.
