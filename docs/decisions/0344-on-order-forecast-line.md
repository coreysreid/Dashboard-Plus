# 0344. A forecast line on On order

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (that a forecast line comes once a use rate is reliable); Claude (the build, delegated by User 1)
- **Builds on:** 0324 (Stock On order), 0035 (days of cover), 0213 (who the days are for)

## In plain words
For drinking water, the On order card on the item's page (and an order's own page) now says how long the water would
last with what is on the way: "With 30 litres on the way, you would have enough drinking water until about 5 April."
An order that is late, or that has no expected day, is left out and named: "Not counting late orders." No day is ever
guessed.

## What we chose
- **Only where the program already has a use rate.** Days of cover (decision 0035) is the one rule that turns an amount
  into days, and only drinking water has it (people times litres a day, pets too). Other items get no line: the
  backlog says a forecast waits for a reliable use rate, so none is made up.
- **The sum is the cover's own**: on-hand water (as Home counts it) divided by the daily need, then the orders that
  have an expected day, are not late and arrive before the water would be gone are added, and the day is today plus the
  whole days that gives. Orders in a bottle size are counted in litres by the same rule as water on hand (0271).
- **Left out, and said so:** late orders, orders with no expected day, and orders that would arrive after the water is
  gone ("Not counting late orders or orders with no expected day."). With no household size the line is not shown.
- **Wording** never says run out, missed or forecast; it says "you would have enough ... until about".
- **Nothing is stored**; the line is worked out when the page is read (`core/on_order_forecast.py`). Needs attention,
  Running low and Home are unchanged.

## Why we chose it
- It answers "will the order come in time?" with the rule the household already sees on Home.
- Leaving out what cannot be dated is honest: a late order may never come.

## What else we considered
- A line for every item from its past use: the use is not reliable yet, and the backlog keeps that for later.
- Counting a late order at today's date: that is a guess.

## What this costs us (the downsides)
- Only water has a line for now.
- The estimate is a starting point like days of cover itself, and says "about".

## How hard it is to undo
Easy. Remove `on_order_forecast.py` and its two calls; nothing is stored.

## We should revisit this if
- A use rate for other items becomes reliable enough to say the same for them.
