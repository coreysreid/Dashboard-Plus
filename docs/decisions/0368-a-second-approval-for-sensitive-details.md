# 0368. A second approval, with a password, for sensitive details

- **Status:** Accepted for what User 1 decided; the parts marked "Proposed" are Claude's and wait for User 1
- **Changed by:** [0408](0408-a-persons-medicines-can-be-shared-by-choice.md): medicine and visit lists can be given by name
- **Date:** 2026-12-23
- **Decided by:** User 1 for the second approval with a password and for "everything" for a local program; Claude for
  how it is built (delegated)
- **Builds on:** 0305 and 0308 (a connection's ticks), 0351 (what is sensitive), 0352 (one function decides), 0353
  (What crossed), 0367 (one password per person); stages 5 and 6 of 0334

## In plain words
Until now no connection could ever read a price, a serial number or a medical detail. Now a household can let one
connection read them, one list at a time. Ticking the box is not enough: a second page names exactly what would be
given, and an owner types their password. Taking it back is one press and needs no password.

## User 1's words
- **Decision (User 1), 20 December 2026:** "New connections always start with no consent. ... Everything starts with
  nothing and access is given. Sensitive content approval gives a pop up or second screen approval with password."
- **Decision (User 1), 20 December 2026,** on a program that stays on this computer: "You may give it everything,
  explicitly".
- **Decision (User 1), 22 December 2026:** Sensitive approvals always need the password, never the PIN.

## What we chose
- **Include sensitive details?** on each connection's card: one tick for each list it was given that has any, naming
  the details. Off until ticked and approved.
- **The second page** names the connection, each list, each detail and why it is sensitive, never a value. An owner who
  is on, with a password of their own, says yes. With no owner's password there is no way to say yes: the page leads to
  setting one. No gives nothing.
- **It covers exactly what was shown, once.** If the connection, its lists, or what counts as sensitive changed since,
  nothing is given and the household ticks again. It waits half an hour, in memory only.
- **The yes is kept for each detail** (`core__connection_sensitive`, core migration 0031), with who and when. A detail
  marked sensitive later, or added by an update, is not covered until an owner says yes to it.
- **Taking back is immediate:** unticking the details, the list, or health lists. A list ticked again does not bring its
  details back. A restore, and its Undo, take every one back, as with the other yeses.
- **Once anyone has a password,** a new yes for health lists or access hints, a health list added for a connection that
  reads them, and taking off a household's own sensitive mark ask an owner in the same way. With no password in the
  household they work exactly as before.
- **Give it everything** is one tick for a program that stays on this computer: every list in its parts with their
  sensitive details, after the same second page and a plain warning.
- **Some things are still never given:** medicine doses, medicine plans, doctor visits and Money's bank file layouts,
  and a detail the program says never leaves this computer (old codes).
- **A program has to ask.** `?include=sensitive` on `/me`, `/tables` and the two record routes. Without it every answer
  is, byte for byte, what it was. These details can be read and never suggested. The tools for AI apps take the same
  word.
- **It is written down.** What crossed says how many records held a sensitive detail, by list and day, kept before the
  reply is sent. A new part of that page, **Who gave it what, and when**, shows each yes, who said it, whether with a
  password, and each thing taken back.

## Proposed, for User 1 to confirm
- The plan spoke of a new API version. An extra word on the same address gives the same promise (an older program sees
  what it always did) without two copies of every route.
- Existing health and access hint yeses are not paused until confirmed with a password. The plan suggested that; User
  1 has not answered it, so nothing changes for them. (Answered on 23 December 2026, "Turn them all off": 0372.)
- Any owner can say yes. The design's rule that every owner says yes waits until a household can have two.

## Why we chose it
- A tick is easy to press by habit. A page that names the details, and a password, is not.
- Keeping the yes for each detail means an update can never widen what somebody agreed to.
- One function still decides (0352), so no route can answer differently.

## What else we considered
- **One yes for each list,** covering whatever is sensitive in it later: simpler, and it widens by itself.
- **A pop-up over the page:** needs a script and is easier to miss. A page of its own works everywhere.
- **Keep the waiting yes in the data file:** it would survive a restart, and a backup would hold it.
- **Let these details be suggested too:** a program could then write a wrong price beside a right one.

## What this costs us (the downsides)
- What a program has read cannot be taken back, and an online AI service keeps its own copy.
- Notes are shared as written; a diagnosis typed in a note is not found.
- Text in the records could still trick an AI into repeating a sensitive detail elsewhere.
- Nobody signs in yet, so "who said yes" is the owner whose password was typed.
- The second page is one more step, and a household that restores a backup says yes again.
- Whoever can open the data folder can clear the passwords (0367), so this guards against habit and curiosity, not
  against somebody with the computer's own administrator login.

## How hard it is to undo
Easy. Drop the table: every connection is back to reading no sensitive detail. The lines in What crossed stay true.

## We should revisit this if
- People say yes without reading the page.
- A household wants one detail of a list left out, or wants a program to fill in prices.
