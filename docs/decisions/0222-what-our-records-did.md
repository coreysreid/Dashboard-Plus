# 0222. What our records did: wins the household writes down

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.4 (outcomes: wins "recorded by the person"), 0158 (lists a helper cannot suggest for),
  0169 (an outline per area), 0185 (Month by month: counted only on the household's word)

## In plain words
A new area, **What our records did**, holds the times the household says its records helped: money or time saved,
waste or a shortage avoided, or something caught early. Each win has a day, a kind, a few words on what happened,
which records helped, and, only if the household knows it, an amount in a unit it names. **Add a win** is the only
way in: helpers cannot suggest one, and the program never works one out or guesses an amount. Month by month counts
wins written down, once the household says every win is in for the month.

## What we chose
1. **A small module of its own, not a core table.** DESIGN 10.4 sketched `core__outcomes` holding wins from three
   places. Only the third, *recorded by the person*, is built now, and a plain module gives it the list, form, search,
   export, backup and Month by month with nothing new in the core. It needs no other module.
2. **Only a person writes a win.** The list says `suggestions = false`, so a helper is told "A person fills this list
   in on its own screens" and its send is refused.
3. **An amount is optional, positive and in the household's own unit.** The help says never to guess, and different
   units are never added together; the program does not total amounts at all yet.
4. **Counted like any other outcome.** `[[tables.wins.outcomes]]` makes "Wins written down" a Month by month count,
   shown only once the household says every win is in.

## Why
User 1 felt the program read like a spreadsheet. A household that can see, in its own words, that tracking a pet's
food caught a problem early, or that Stock kept soup kits from going out of date, knows why it keeps records. DESIGN
10.4 asks for exactly this, and the person's own record is the safe first step: nothing is claimed for them.

## What else we considered
- **Wins worked out from records** ("no stock-outs on the essentials list this month"). Needs metrics with a
  direction first, and risks praising a household for gaps in its writing.
- **Wins proposed as questions** ("Did the kits replace takeaway?"). Belongs with the wider question loop (DESIGN
  10.2); later.
- **Links from a win to the records it rests on.** A free-text "which records helped" is enough to start; a link to
  any record of any area needs a general link type the program doesn't have yet.

## Downsides
- A free-text "which records helped" cannot be followed back to the records themselves.
- Amounts in different units cannot be summed, so there is no "you saved this much" figure, by design for now.
- The DESIGN's `core__outcomes` with a status (`proposed`, `confirmed`, `dismissed`) is not built; computed and
  proposed wins would need it, or a status column here.

## How hard to undo
Easy. One module folder that a household can switch off; its records go with Export my records like any other.

## Revisit if
- The question loop starts proposing wins, or metrics with a direction are built (DESIGN 10.4).
- Households ask to link a win to a particular record, or for a total in one unit.
