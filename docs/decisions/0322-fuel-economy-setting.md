# 0322. Fuel economy in the household's chosen unit, drawn month by month

- **Status:** Accepted
- **Date:** 2026-12-20
- **Decided by:** User 1 (the unit); Claude (the build, delegated by User 1)
- **Builds on:** 0197 (Fuel and distance: the month-by-month comparison, exact conversion, the household's units),
  0111 (the odometer unit), 0165 (a unit per reading and a household choice until Settings says), 0151 (the week
  axis and its dots chart), 0124 (bars over time)
- **Amends:** 0197's item 7, "Metric households see L per 100 km; any other pairing is distance per one volume
  unit", and its "A third chart of the rate" refusal (the rate is now a dots chart with no line)

## In plain words
Settings has a new choice, **Fuel economy is shown in**, next to "Fuel is usually put in". It offers litres per
100 km, kilometres per litre, miles per US gallon and miles per UK gallon. Fuel and distance says each compared month
in that unit, and a third chart, **Fuel economy**, draws one dot for each compared month. A month that is not
compared, or has nothing recorded, has no dot. The chart never says better, worse or missed and uses no colour
verdict. Until a household chooses, it sees miles per US gallon in the United States and litres per 100 km
everywhere else.

## What we chose
**Decision (User 1, 20 December 2026):** "Choose per household, litres per 100 km to start."

1. **A household choice, `fuel_economy`** (`settings.HOUSEHOLD_CHOICES`): `l_per_100km`, `km_per_l`, `mpg_us`,
   `mpg_uk`. Until chosen, `household_choice` gives `mpg_us` for the United States and `l_per_100km` for every
   other country, the United Kingdom included.
2. **The gallon is split.** "Miles per gallon" is two different numbers, because a US gallon is 3.785411784 L and a
   UK gallon is 4.54609 L, so the same car reads about 29.4 with one and about 35.3 with the other. A single
   "miles per gallon" would be wrong for one of them, so the setting says which gallon, and the page says it too
   ("miles per US gallon", "miles per UK gallon").
3. **The rate comes from the economy setting, not from the odometer and fuel units.** `compare_months.rate` takes the
   month's exact litres and exact kilometres and the chosen way, using only the exact definitions in
   `settings.EXACT_SIZES` (1 mi = 1.609344 km, 1 US gal = 3.785411784 L, 1 UK gal = 4.54609 L). It is rounded once,
   when shown. A household whose odometer is in miles and whose fuel is in US gallons, and that chooses litres per
   100 km, sees litres per 100 km; the fuel and distance beside it still read in its own units.
4. **A third chart, Fuel economy** (`charts.week_dots_chart` on the existing `WeekAxis`, with the two charts above).
   It is drawn only once a month is compared. One dot for each compared month, at the middle of the month, on a scale
   from 0, **not joined** by a line. A month not compared, or with nothing recorded, gets no dot, never zero. The
   dot's words and the table's rate column are the same text, each dot links to its table row, and the chart
   has a title and a description for screen readers. No colour verdict, and none of the words better, worse or
   missed.
5. **Settings** (`web/setup.py`, `templates/setup.html`): the field shows only while a list asking for fuel in the
   household's unit (Fuel put in) is loaded, like "Fuel is usually put in". A value that is not one of the four is
   refused with "Choose one of the listed ways." and nothing is saved.
6. **Nothing is stored per month and no record changes.** The choice is one setting; every month's rate is read fresh
   as before. Saved fuel, readings and checks, Analysis and the helper API are untouched.

## Why we chose it
- It is User 1's decision, and households do say fuel economy in different ways in different countries.
- Splitting the unit from the odometer and fuel units lets a household with a car in miles and a pump in litres see
  the figure it knows.
- Using the exact definitions only, and rounding once, keeps every figure the same whichever way it is said.
- Dots with no line and no colour keep 0197's promise: a record of what was written down, not a verdict, and no month
  is guessed between.

## What else we considered
- **Keeping the 0197 rule** (litres per 100 km only where both units are metric). It tied the way a rate is said to
  two other settings and could not give kilometres per litre or a UK gallon.
- **One "miles per gallon" choice.** Wrong for one of the two gallons; split instead.
- **A line through the dots.** It would look like a trend and imply the months between; refused, as in 0197.
- **A colour or a "good" range.** It would be a verdict on the car or the driving; refused.
- **Storing each month's rate.** It would go stale when a fill changes; it is read fresh instead.

## What this costs us (the downsides)
- A household with its odometer in miles and its fuel in UK gallons that has not chosen moves from miles per UK
  gallon (0197's rule) to litres per 100 km, which differs from 0197. It switches back on Settings, under "Fuel
  economy is shown in".
- Households that drive in one unit and read economy in another may compare the number with the wrong gallon; the
  words always name the unit.
- One more setting, shown only while Fuel put in is loaded, and a third chart on a page that already had two.
- Four ways of saying one thing, to test and keep correct.

## How hard it is to undo
Easy. Remove `fuel_economy` from `settings.HOUSEHOLD_CHOICES` and `household_choice`, the economy argument of
`compare_months.rate` (back to 0197's `per_hundred`), the third chart and `ECONOMY_WORDS` in `compare_month_pages.py`
and `_compare_month.html`, and the field in `setup.py` and `setup.html`. A saved `household.fuel_economy` setting is
then ignored; no record needs changing.

## We should revisit this if
- Households say the economy does not match what their car reports (often fuel put in is not fuel used; 0197's
  words say so).
- A household needs a different unit for different vehicles (it is one choice per household here).
- Another country's usual way is missing (for example, litres per 100 miles).
