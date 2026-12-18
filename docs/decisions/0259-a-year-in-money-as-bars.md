# 0259. A year in Money as bars

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0109 (charts drawn on the server with an equal table), 0147 (a month in Money as bars), 0172 (A year
  in Money)

## In plain words
A year in Money already listed Money in and Money out for each month of the period in a table, after **Show**. Now
the same months are drawn as two pictures above that table: **Money out per month** and **Money in per month**, one
bar a month, with the amount printed beside each bar. Pressing a bar goes to that month's row of the table. A side
with nothing recorded in any month of the period draws no picture. Nothing is drawn before Show, so the page keeps
showing only a count until someone asks for the amounts.

## What we chose
In the A year in Money page, after Show, the server draws each side with the same horizontal bar chart a month in
Money uses (0147), one bar per month of the period in order, each linked to `#month-YYYY-MM`; the By month table's
rows get those ids. The amounts are the table's own numbers, in the chosen currency only. No new stored data.

## Why
A column of twelve amounts is hard to read at a glance; bars show the expensive months and the quiet ones straight
away, which is the first question a household brings to a year. The page already had every number, so this is a
picture of what is there, not a new sum.

## What else we considered
- **One chart with Money in and Money out side by side.** Two colours that must be told apart, and a legend; two
  pictures with the same months keep each one plain and screen readers hear each side whole.
- **A line over the months.** Lines suggest values between months that do not exist, and the other Money pictures are
  bars.
- **Money out minus Money in per month.** A net figure hides both sides and is not what A year in Money reports
  (0172 keeps money back in Money in, never netted).

## Downsides
- A period of more than twelve months is not offered, so the pictures stay short; if longer periods come, the
  pictures grow one row per month.
- A month with very large Money out makes the small months' bars thin, though each still prints its amount.

## How hard to undo
Easy. Remove the pictures from the page; the table is unchanged.

## Revisit if
- Households ask to compare the same months across two years.
