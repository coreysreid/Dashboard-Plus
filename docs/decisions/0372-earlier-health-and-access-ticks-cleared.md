# 0372. Earlier health and access ticks are cleared, once

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decided by:** User 1 for turning them off; Claude for how it is built (delegated)
- **Builds on:** 0305 and 0308 (a connection's ticks), 0307 (a restore never loosens), 0352 (connections), 0367 (one
  password per person), 0368 (the second approval), 0371 (where the answer was recorded)

## In plain words
Some connections could read health lists, or who to ask for a code, because of a tick made before Dashboard Plus had
passwords. The first time this version opens, those ticks are turned off. Settings, Connections says so once, and you
tick again what you still want.

## User 1's words
**Decision (User 1), 23 December 2026:** "Turn them all off".

## What we chose
- **What is cleared,** for every connection, on or off: **Let it use health lists**, **Let it read access hints**, and
  the tick beside each health list in its parts. Ticks for other lists, its parts, its key and its suggestions stay.
- **What stays is what an owner said yes to with their password.** History marks each such yes (0368), so the step
  reads history, not dates. A health list whose sensitive details were given with a password keeps its tick and those
  details, but nothing of it is read until **Let it use health lists** is given again.
- **A tick made with no password in the household is cleared too,** even if it was made after passwords were added:
  nobody confirmed it.
- **A step at start-up, not a numbered migration** (`core/connections_cleared.py`, called from `startup.prepare`, as
  0308's step is). Which lists are health lists is written in the modules' files, which a migration's SQL cannot read.
  No table or column is added, so there is no new migration number.
- **Once.** The data file keeps a mark that it was done (`connections.earlier_ticks` in `core__settings`), saved
  together with the change. A tick given afterwards is never cleared by it, with or without a password.
- **An older backup is cleared as it is put back,** before it is in use: it has no mark, so the same step runs on the
  prepared copy. This also covers Undo of a restore. A restore already takes back every yes (0305); this adds the
  ticks beside the lists.
- **One line in history** for the whole step, naming no connection and no value. **Who gave it what, and when** shows it
  for each connection it was about: "The program turned off some access given before passwords existed".
- **A notice on Settings, Connections,** until **Got it** is pressed: "Some access given before passwords existed was
  turned off. Tick again where you still want it; sensitive details ask for your password."

## Why we chose it
- It is User 1's answer, and it needs nobody to find and untick anything.
- Asking history whether a password was typed is exact. A date would keep a tick made without one.

## What else we considered
- **Pause the ticks until an owner confirms each** (the plan's idea): User 1 chose to turn them off.
- **Clear only the two yeses and leave the list ticks:** one press would then give every health list again, not from
  scratch.
- **A migration for the two yeses and a step for the lists:** two halves that could be done apart.

## What this costs us (the downsides)
- Every connection that used health lists or access hints must be ticked again, and stops reading them until then,
  without the program that uses it being told why.
- Health list boxes start ticked under a part, so a connection that never had the health yes loses those ticks too.
  It could read nothing through them, but the household sees the notice and must tick both to give a health list.
- In a household with no password, ticking again still asks for none, as 0368 says.
- What a program already read cannot be taken back.
- A module that could not be loaded at that start keeps its list ticks, since the program cannot tell which are health
  lists. Nothing is read through them without the health yes, which is cleared all the same.
- A part with only one list has no box of its own, so its list stays given and only the health yes holds it back. No
  such health part exists today.

## How hard it is to undo
Easy: tick again on Settings, Connections. To drop the step, remove its two calls; the mark is then unread.

## We should revisit this if
- Households do not understand why an assistant stopped seeing something, even with the notice.
