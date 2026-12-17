# 0250. Things lent out back by their Due back date

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0073 and 0075 (Things lent out and Mark returned), 0226 and 0238 (`in_time` wins worked out from
  records), 0240 (garden jobs by their Due on date)

## In plain words
What your records did now says, for Things lent out too, how many of the month's things marked returned came back on
or before the Due back date on the loan, and how many after. A thing still out is never counted. It is the
household's own count of its own lending, never a word about the borrower.

## What we chose
1. **One `in_time` declaration on loans:** loans marked returned, by Returned on, against the loan's own Due back
   date. Like a garden job (0240), a loan is one record that comes back once, so nothing new needs keeping.
2. **The same rules and words as 0238**: on the day counts as by it; every entry listed; no judgement words such as
   late or overdue.

## Why
It is the question a household asks after lending things ("do our things come back when we agreed?"), and the loan
already holds both dates. It is one more win worked out from records, the M4 part still to come.

## What else we considered
- **Pet treatments given by their Give again by date.** Treatments given are a health list (0145), and health lists
  are never shown on What your records did until the household's sharing answer.
- **Keeping the first Due back date.** A date moved later with the borrower's agreement is the one that counts now;
  keeping the first would need a new column and could read as blaming the borrower.

## Downsides
- A Due back date changed after the thing came back is the one compared.
- With few loans a month, the count is small; it is shown as a count, never a rate.

## How hard to undo
Easy. Remove the declaration from `modules/lent_out/tables.toml`.

## Revisit if
- Households want the first agreed date kept, or ask for this to be left off.
