# 0245. Bring in earlier treatments given and vet visits

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0137 (Bring in earlier entries), 0145 (a pet's health records), 0163 (Record it given)

## In plain words
User 1 wanted to track pets' weights and medication again from an old tracker. Weigh-ins, feedings and people's
medicine doses could already be brought in from a spreadsheet; a pet's **Treatments given** and **Vet visits** could
not, and 0137 listed them as "not yet". Now both lists have **Bring in earlier entries**, with the same preview,
names to choose, possible repeats and one Undo. When two treatments have the same name, such as two pets' "Flea and
tick", the choice list says whose each is: "Flea and tick (Biscuit)" and "Flea and tick (Rex)".

## What we chose
1. **Declarations only for the two lists.** `bring_in` on `pets.given` (per treatment, by the day given) and on
   `pets.vet_visits` (per pet, by the day). Nothing new is made: a treatment, pet or vet must already be recorded,
   or the person chooses one, or leaves the rows out.
2. **No due date moves.** A time given that is brought in is a Treatments given entry, like one added straight into
   that list; Give again by changes only through Record it given (0163).
3. **Same-named choices are told apart for every list.** On the choice list, records with the same name get the name
   of the record they belong to (their first required link that is not private) after it, and any still the same get
   "(1 of 2)", as private medicine details already did. Before, two people called the same or two pets' same-named
   treatments showed as two identical lines.
4. **Health lists keep their rules.** Both lists are a pet's health records (0145): if the household marks them
   private, Bring in asks for Show first, as it does for medicine doses.

## Why
These were the last two of a pet's dated health records a household could not move from an old tracker, and they
are the ones a vet asks about.

## What else we considered
- **Matching a treatment by a Pet column in the file.** Treatments given has no pet column of its own; one choice per
  name applies to every row with that name, so a file with the same treatment for two pets is best brought in one
  pet at a time, or with the treatment named differently.
- **Moving Give again by from the latest time brought in.** Changes a reminder from a file; left to Record it given.

## Downsides
- A file with one treatment name for two pets needs splitting, as above.

## How hard to undo
Easy. Remove the two `bring_in` lines and `told_apart`; entries already brought in stay ordinary entries.

## Revisit if
- Households ask for a Pet column to pick the treatment, or for treatments to be made from a file.
