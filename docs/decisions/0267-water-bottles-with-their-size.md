# 0267. Water can be counted in bottles when the unit gives their size

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1), at User 1's request to fix the slow spots
  found in the 20-item trial
- **Builds on:** 0046 (days of water shown with its working), 0109 (drinking water chart), 0163 (Change unit)

## In plain words
Water no longer has to be worked out in litres. A household can count its bottles and say their size in Unit, like
**bottles of 1.5 L** or **600 ml bottles**, and the days of drinking water count 12 bottles of 1.5 L as 18 litres.
Picking "Bottled drinking water" while typing now fills the unit "bottles of 2 L", which can be changed to the size
on the label. Anything unclear, like "24 x 600 ml" or plain "bottles", is still left out and named, as before, so a
guess is never counted.

## What we chose
- The `supply` watch rule takes `sized_units`: size words and how much of the supply's unit each holds. Stock
  declares `{ l = 1, litre = 1, litres = 1, liter = 1, liters = 1, ml = 0.001 }`.
- A row whose unit is not the supply's own unit counts as amount × size when the unit has exactly one number and
  that number is followed by one of those words ("bottles of 1.5 L", "600 ml bottles", "10 litre casks",
  "bottles (1,5 L)"). With no number, two numbers, or no size word it stays "wrong unit".
- The working, the water chart and the Not counted note use the litres. The chart still shows the row as it was
  entered ("12 bottles of 1.5 L") beside "18 litres counted".
- Wording: the Amount on hand help, the getting-started help, Home's left-out line and the chart's left-out reason
  now say a unit with a size also works.
- The catalogue's Bottled drinking water fills "bottles of 2 L" (its observed typical size) and also answers to
  "water", "drinking water" and "spring water".

## Why we chose it
- People count bottles, not litres; multiplying in your head was the slowest step for water in the trial.
- The size sits in the unit the household already sees and types, so nothing new is asked and no table changes.
- Only one exact reading is accepted, so a slab or an unclear unit is never guessed at.

## What else we considered
- A separate "size of each" field on Stock items: a new column and migration, and one more box on every item.
- Counting plain "bottles" at a default size: a wrong guess would overstate days of water, which matters in an
  emergency.

## What this costs us (the downsides)
- A typed size can be wrong; the row shows both the bottles and the litres so it can be checked.
- Only litre and millilitre words are understood; "gallon jugs" stays left out until written in litres.
- Changing an item's size after batches exist goes through Change unit (0163), as any unit change does.

## How hard it is to undo
Easy: remove `sized_units` from the Stock rule and sized rows go back to being named as "not counted".

## We should revisit this if
- Households often write sizes the rule cannot read, or a size word in another language is needed.
