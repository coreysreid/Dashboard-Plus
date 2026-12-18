# 0261. One category per month on A year in Money

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0172 (A year in Money), 0259 (A year in Money as bars)

## In plain words
After **Show**, A year in Money now has **One category per month**: choose one category from the list (for example
Groceries › Fruit and vegetables) and press **Draw this category**. The page draws that category's amount in each
month of the period as bars, with a table of the same months, how many entries each had and the amount. A month with
nothing in that category says 0.00 with 0 entries, because the household recorded nothing there; the page does not
say nothing was spent. The chosen category stays drawn while the household makes its tax time list.

## What we chose
A small form under the By month table, offering the same categories the tax time list offers (only categories with
entries in this period, never one that needs review). The amounts come from the same entries that list would show
for that category, added up by month in the chosen currency. Moves between the household's own accounts are never in
it. The choice is carried in the page's other forms as a hidden field; nothing is stored.

## Why
"How much do we spend on groceries each month?" is the commonest question a household brings to its money, and the
page already knew every entry. One category at a time keeps each picture plain.

## What else we considered
- **A chart for every category at once.** Dozens of pictures, most of them nearly empty; a choice keeps the page short.
- **Several categories on one chart.** Needs colours told apart and a legend; one at a time reads clearly with a screen
  reader too.
- **A separate page per category.** Another address to keep private and another Show to press; the year page already
  has the period, the currency and Show.

## Downsides
- Changing the category is a pressed button, so the page reloads each time.
- The tax time list's ticks are not carried by the Draw button, as with Show before it.

## How hard to undo
Easy. Remove the form and the picture; nothing is stored.

## Revisit if
- Households ask to compare a category across two years, or to draw a whole group.
