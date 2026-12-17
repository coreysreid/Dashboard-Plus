# 0272. More names people type for common goods, and exact names first

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1), at User 1's request to fix the slow spots
  and review the items list with a second agent
- **Builds on:** 0200 (catalogue sources), 0202 (several typed words), docs/releases/M1.md (20-item trial)

## In plain words
Typing a stock item's name now finds a common good far more often. In the 20-item trial "Rolled oats" found
nothing, because the list only had "Oats". Now extra words before a name still find it, an exact name such as
"water" or "capsicum" comes before names that only start the same way, and the list has 82 more goods and about
250 more everyday names (toilet roll, cling wrap, nappy wipes, passata, free range eggs and so on). In a review of
742 names a household might type, those with no suggestion fell from 379 to about 100.

## What we chose
- Matching (`core/suggest.py`), for the module's list of goods:
  1. What was typed that is exactly a good's name or one of its other names comes first ("water" offers Bottled
     drinking water before Watermelon).
  2. The rules before are unchanged: start of the name, start of a word in it, start of another name.
  3. Last, a good whose every word is among the typed words, with more typed, is offered ("rolled oats" offers
     Oats; "organic kidney beans" offers Kidney beans).
  Plural "s" is ignored in both new checks. The household's own records still come first.
- `modules/stock/catalogue.csv`: a second agent tried 742 everyday names across every category and proposed fixes.
  The ones both agents agreed were clearly common were added (82 new goods, other names on about 100 goods). Brand
  names were left out, as were medicines by brand and anything only for a health condition. The uncertain ones
  are listed for User 1 in the pull request, not added.

## Why we chose it
- A suggestion fills the kind and unit, which saves the most typing for a newcomer.
- Names on packs carry extra words (rolled, free range, extra virgin) that the old rules could not see past.
- An exact typed name is the strongest sign of what was meant.

## What else we considered
- Only adding other names: fixes the trial's items but not the next "wholegrain mustard".
- Matching any single typed word: "red" would offer every red thing, too noisy.

## What this costs us (the downsides)
- More goods to keep correct, without sources for sizes or shelf life on the new rows.
- The last-resort match can offer a plainer good than the one meant ("lemon juice" offers Lemons); the person can
  keep what they typed.
- Picking a good replaces what was typed with the good's name, as before.

## How hard it is to undo
Easy: remove the two checks from `_score` and the added rows and other names from the CSV.

## We should revisit this if
- Hands-on testing shows wrong first suggestions, or households keep typing names that still find nothing.
