# 0351. What is sensitive: one tag with a reason, and a household can mark more

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 for the design (accounts, devices and connections, decision 0334, stage 1); Claude for how it
  is built (delegated).
- **Builds on:** 0074 and 0158 (helpers never get a private detail), 0120 (private lists), 0141 (no fraud-grade
  details), 0301, 0305 and 0308 (health lists, access hints and list ticks), 0307 (a restore never loosens)

## In plain words
Settings has a new page, **What is sensitive**. It lists every detail Dashboard Plus already treats as private, with the
reason: medical, money, a serial, registration or account number, or personal. If something else feels private to your
household, tick it there and press **Mark as sensitive**: no helper is sent it from its next request. Until you mark
something, nothing changes.

## What we chose
- **One tag, one place.** `core/sensitive.py` gives every private detail (`sensitive = true`) and every private or
  health list one of four reasons. A `tag` in `tables.toml` states it where the rule cannot tell; otherwise a money
  detail is money, a detail of a health list is medical, and the rest is personal. A tag on anything not private, or
  one the program does not know, stops the module loading with a plain message.
- **Nothing given before is taken away or added.** A tag names a reason. What was private stays exactly as private.
- **Household marks** (`core__sensitive_marks`, core migration 0025) hold a list name and a detail name, never a
  value. A marked detail is held back from every helper by the same rule as a private one: not in a list's
  description, a record, the guide or what needs attention, and refused in a suggestion or a change.
- **What needs attention repeats names,** so a list with a mark, or one linked to it, is left out of it whole. The
  words of a refused suggestion can also repeat a name or an amount, so there a helper gets one short general reason.
- **It holds from the next request.** A suggestion checked before a mark cannot be saved after it.
- **A module's own tag can never be taken off.** A household's mark can, after a page that names each helper that
  would be sent the detail again.
- **A restore, and its Undo, never take a mark off,** as with a yes taken back (0307).
- **Marks are about helpers only.** The household's own pages, printed sheets, export and the sharing choices for
  other computers are unchanged, and the page says so. No computer is paired today, so nothing is sent there.
- **Builder's checks:** a new amount, price, serial, registration or account detail without a tag fails a test. So
  does any change to what a key, export or sheet gives each example household, against answers recorded on the
  program before this change (`tests/connection_answers.json`).

## Two details that stay ordinary for now
The design says prices are sensitive from the start. `wine__bottles.price` and `pets__vet_visits.cost` (in a health
list) have never been marked private, and this step promises that no key's answers change. They are named in the test
and a household can mark them. Making them private is a separate choice for User 1.

## What else we considered
- **Tag those two now.** Stricter, but a helper would lose details it has today with nobody having chosen it.
- **Let a mark also narrow sheets, exports and sharing.** Those are the household's own acts with their own choices;
  a mark that quietly emptied a printed sheet would surprise people in an emergency.
- **A free-text reason for a household's mark.** It could itself say something private.

## What this costs us (the downsides)
- A total or a days-left figure worked out from a marked detail is still sent unless it is marked too. The page says so.
- Whether a suggestion is accepted for checking at all can still hint at a hidden value. The daily limit bounds it.
- Notes are not read: a diagnosis typed in an ordinary note stays an ordinary note.
- Marking a detail a new record needs, such as a name, stops helpers suggesting new records in that list.
- What a helper read before a mark cannot be taken back.

## How hard it is to undo
Easy. The page and the marks can be removed; the table can stay unread. The tags change nothing by themselves.

## We should revisit this if
- Households mark the same detail again and again: it should then be private from the start.
- Programs are offered sensitive details (stage 6 of the design), which needs its own yes for each connection.
