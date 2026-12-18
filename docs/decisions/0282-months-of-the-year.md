# 0282. Months of the year in Analysis

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0217 (Days of the week), 0215 (Compare two measures), 0137 (bringing in earlier entries)

## In plain words
Analysis could already say whether a measure tended to differ by day of the week. Now **Months of the year** does
the same for the twelve months, every year together: a pet that eats more in winter, a meter that reads higher in
summer. It shows each month's average as bars and in a table, and names the highest and lowest month only when one
test says the difference is clear. It never says why.

## What we chose
- `analysis.by_month_of_year` groups a measure's days by calendar month and keeps which years each month's days
  came from. The test is Kruskal–Wallis over the twelve months, the same one Days of the week uses.
- Nothing is said until **every month has at least 3 days with a value from at least 2 different years**, and at
  least 20 days in all. With one year, each month's average is one season and one year at once, so a slow change
  over the year would look like a season.
- The page looks at all dates unless fewer are chosen, since a year or less can never be enough. It has the same
  "every entry is in" form, notes left out and caveat as Days of the week, and is linked from Compare two
  measures and Days of the week. It is not added to the links under every chart, which stay four.

## Why
User 1 wants to see results and changes in the household's own records. Old spreadsheets brought in (decision
0137) often hold years of weights, feedings and meter readings, which is where seasons show. DESIGN 10.3 left
month-of-the-year averages for later.

## What else we considered
- **Allowing one year.** Simple, but it cannot tell a season from a steady change across that year.
- **Taking out a trend first.** More exact, but harder to explain and to check by hand; the caveat names the risk
  instead.
- **A fifth link under every chart.** Most households will not have two years for a while; the link would mostly
  open a page that says not enough yet.

## Downsides
- Most households will see "Not enough days" until they have two years of records or bring in older ones.
- A slow change over several years can still make some months look different; the caveat says so.

## How hard to undo
Easy. Remove the page and the function; nothing is stored.

## Revisit if
- Households with two years of records ask for it under each chart, or a trend should be taken out first.
