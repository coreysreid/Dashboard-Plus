# 0253. First entries near a shift

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0171 (Food and weight notes), 0214 (notes on charts), 0219 (When it changed), 0221 (Noticed in
  your records), 0224 (ask and remember), 0234 (the days since a linked shift)

## In plain words
When a pet's food put out shifts, the most likely reason is often already in the records: a new food. Until now
Noticed in your records only asked about notes someone wrote. Now a pet's **first feeding of a new food** within a
week of a clear shift is asked about the same way: "Your records show Pet A's first feeding of “Salmon biscuits” on
3 June. Could they be related?" The answer is kept like a note's, Yes offers the days since that shift on the
Analysis pages, and When it changed lists first entries beside the notes. Nobody has to write a note to say what
the records already show. It never says the food caused the shift.

## What we chose
1. **A table may declare `near_shift`** with `per` (a required link, the record it belongs to), `when` (a required
   date or date-time), `first` (a required text column, not private) and `entry` (a few words before the value,
   such as "first feeding of"). A private, health or money list can't declare it.
2. **A first entry is the first confirmed row of each value** for that record, compared without case or extra
   spaces, so a food seen before is never new, and a first feeding before the shift window counts as seen.
3. **It is a one-day candidate beside notes**, within the same week of the shift, asked one at a time with Yes,
   No, Not sure and That doesn't make sense. The answer is stored with the same note key, so it is never asked
   twice; That doesn't make sense mutes that measure with that list, worded "first entries".
4. **Pet feeding declares it** for Food given, by pet, by Given at, on Food.
5. The Analysis range label now reads **Since the change you linked to a note or entry**.

## Why
Design 10.2 always meant to gather events as well as notes. A new food is the event households most often forget to
write down, and the records already hold it. Using the same question, answers and mutes keeps one way of asking.

## What else we considered
- **Every new value in any text column.** Most would be noise (a new brand of a familiar thing), so a module chooses.
- **A note written for the household automatically.** It would put the program's words where only the household's go.
- **Edits and deletions as candidates.** They say when the record changed, not when life did.

## Downsides
- A Yes to a first entry is not shown under the record's charts, because 0228 shows answers under notes and an entry
  has no note to sit under. It is still kept and used for the Since range.
- Only Pet feeding declares it so far.
- The Since label is longer.

## How hard to undo
Easy. Removing the `near_shift` block from Pet feeding stops the questions; kept answers stay in settings unused.

## Revisit if
- Households answer No to most first entries, or another module (Utilities' supplier, a vehicle's fuel) asks for it.
