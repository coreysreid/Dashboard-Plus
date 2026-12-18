# 0283. A wine's tasting notes, counted as bars over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0095 (Wine collection), 0124 (bars over time)

## In plain words
A wine's page listed its tasting notes. Now it also links to **Tasting notes** per month or week: one bar each,
counting the notes written down for that wine, with the same table under it. Wine was the last list with dates and
no picture at all.

## What we chose
One `[[tables.tastings.bars]]` declaration: `per = "wine"`, `measure = "count"` by the tasting day, by month or
week. It uses the bars code every other module uses; no new code. The module goes to version 1.1.0.

## Why
User 1 wants each list's records to be seen, not only read as rows. A count of notes needs nothing guessed.

## What else we considered
- **Bottles over time.** A bottle row's count is typed and changes by hand (decision 0095), with no movements, so
  there is nothing dated to draw without inventing it.
- **Bars of the whole collection.** One wine at a time keeps each bar about that wine's notes.

## Downsides
- A tasting note is not a bottle opened, and a month with no bar only means no note was written; the page says
  only what was written down, and nothing here speaks about drinking.

## How hard to undo
Easy. Remove the declaration; nothing is stored.

## Revisit if
- Households ask for the whole collection's notes on one chart.
