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
household, tick it there and press **Mark as sensitive**: no helper is sent it from its next request. What you paid for
wine and what a vet visit cost are now private too, as every other price already was.

## What we chose
- **One tag, one place.** `core/sensitive.py` gives every private detail (`sensitive = true`) and every private or
  health list one of four reasons. A `tag` in `tables.toml` states it where the rule cannot tell; otherwise a money
  detail is money, a detail of a health list is medical, and the rest is personal. A tag on anything not private, or
  one the program does not know, stops the module loading with a plain message.
- **A tag only names a reason.** What was private stays exactly as private. Apart from the two amounts below, nothing
  given before is taken away, and nothing is added.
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
  program before this change (`tests/connection_answers.json`), apart from the two named below.

## Decision (User 1): prices and costs are private by default
Asked whether prices should stay readable by helpers, User 1 answered "Private by default" (December 2026). Two amounts
were still ordinary. Both are now private with the reason money, like every other price:
- `wine__bottles.price` (Price paid)
- `pets__vet_visits.cost` (Cost)

A search of every module found no other price, cost or amount paid that a helper could read. For these two, and nothing
else:
- No helper is sent them, whatever yes it has, and a helper suggesting one is refused. A yes for sensitive details,
  ticked by a person, is stage 6 of the design. Until it is built no helper can be given them.
- They wait behind Show on the household's own pages.
- The spreadsheet export leaves them out, as it does every private detail. Decision 0095 had wine prices in it.
- They stay on this computer, even where the list itself is shared with the household's other computers. Lines an
  earlier version left waiting to go to another computer may hold these amounts. Nothing sends those lines today, and
  the next start takes the amounts out of them (decision 0300). A test checks both lists.
- Saying yes to sharing wine bottles or vet visits with another computer now asks "are you sure" first, as for any
  list with a private detail.

The records keep every amount already typed. The test's old answers are kept as they were, with these two as its only
named differences. A new amount or price without a tag fails a test, with no exceptions left.

## What else we considered
- **Leave those two ordinary until a household marks them.** This was the first build, because nobody had chosen to take
  them from helpers. User 1 has now chosen.
- **Hide them from helpers only.** They would then be the only prices still in the export and shown without Show.
- **Let a mark also narrow sheets, exports and sharing.** Those are the household's own acts with their own choices;
  a mark that quietly emptied a printed sheet would surprise people in an emergency.
- **A free-text reason for a household's mark.** It could itself say something private.

## What this costs us (the downsides)
- A helper that used wine prices or vet costs loses them with no way yet to get them back, and a household that added
  them up in the spreadsheet export must now read them on the page or from a full backup.
- A price typed in an ordinary note, such as a tasting note, is still an ordinary note.
- A total or a days-left figure worked out from a marked detail is still sent unless it is marked too. The page says so.
- Whether a suggestion is accepted for checking at all can still hint at a hidden value. The daily limit bounds it.
- Notes are not read: a diagnosis typed in an ordinary note stays an ordinary note.
- Marking a detail a new record needs, such as a name, stops helpers suggesting new records in that list.
- What a helper read before a mark cannot be taken back.

## How hard it is to undo
Easy. The page and the marks can be removed; the table can stay unread. The two amounts are one line each in their
modules, and no record was changed.

## We should revisit this if
- Households mark the same detail again and again: it should then be private from the start.
- Programs are offered sensitive details (stage 6 of the design), which needs its own yes for each connection.
