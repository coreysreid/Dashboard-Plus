# 0273. Brand names people type, and the goods User 1 picked from the unsure list

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** User 1 (which groups), Claude (the rows and other names in each group)
- **Builds on:** 0272 (names people type for common goods), 0200 (catalogue sources)

## In plain words
Typing a brand that people use as the everyday word now finds the plain good: Weet-Bix finds Wheat biscuits,
Milo finds Hot chocolate mix, Glad Wrap finds Cling film, Blu Tack finds Adhesive putty. The list of goods also
gains pest control, baby things, car care, a few common medicines and some regional foods. It now holds over 900
goods.

**Decision (User 1):** add all four groups from the unsure list: brand names; pest, baby and car care; medicines;
regional foods (18 December 2026).

## What we chose
- Brand names become other names on the plain good, never goods of their own: Weet-Bix, Weetabix, Milo, Nutella,
  Glad Wrap, Saran Wrap, Kleenex, Cup-a-Soup, heat beads, Blu Tack, Polyfilla, Spakfilla, WD-40, Scotch tape,
  Sellotape, Vaseline and Stanley knife. Picking one still saves the plain name, such as "Wheat biscuits".
- New goods (20): fly spray, mouse traps, ant bait, cockroach bait; baby bottles, dummies, baby wash; engine oil,
  jumper leads; adhesive putty, wall filler; multivitamins, anti-diarrhoea tablets, travel sickness tablets;
  golden syrup, molasses, turkey, frozen pies, lard, mixed spice.
- No new kinds of goods. Each new good uses the nearest kind already there: pest control under cleaning, baby
  bottles and dummies under other, baby wash under toiletries, engine oil under fuel, jumper leads under other,
  medicines under first aid.
- "Wood filler" is not another name for wall filler: it is a different product.
- The rest of the unsure list (about 30 entries, such as paint, smoke alarm and chicken feed) is not added.

## Why we chose it
- People type the brand, not the plain name, for these goods; without it they find nothing or the wrong good.
- A brand as another name keeps the household's records in plain words, so a later change of brand changes nothing.
- New kinds would change every place that lists the kinds (filters, Home, exports) for a handful of goods.

## What else we considered
- New kinds for pest control, baby and car care: clearer to browse, but a wider change for nine goods.
- Leaving brands out (decision 0272): kept the list plain, but missed what people actually type.

## What this costs us (the downsides)
- Brand names can change or mean other things in other countries (Milo, dummies, heat beads).
- Pest control sits with cleaning and baby things with other, so a kind filter shows them among unrelated goods.
- More goods to keep correct, still without sources for sizes or shelf life on the new rows.

## How hard it is to undo
Easy: remove the rows and other names from `modules/stock/catalogue.csv`.

## We should revisit this if
- Households ask for pest control, baby or car care as kinds of their own.
- A brand name offers the wrong good in another country.
