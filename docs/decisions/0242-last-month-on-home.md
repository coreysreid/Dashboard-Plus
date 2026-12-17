# 0242. Last month in your records, on Home

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0153 (Home as one card grid with Arrange Home), 0225 (Noticed in your records on Home), 0226 and
  0238 to 0241 (wins worked out from records)

## In plain words
What your records did works out figures such as "3 of 4 Home care jobs done by the date you chose", but a household
had to open that page to see them. Now, in the first two weeks of each month, Home has a card, **Last month in your
records**, with up to three of last month's figures under their titles, such as "Home care jobs done by the date you
chose: 1 of 2 jobs done", and a link to the page. It appears only when there is a figure.

## What we chose
1. **The same working as the page.** Each declared `in_time` for last month, worked out the same way; a rule with no
   dated entries is left out, and so is the card when none has one.
2. **First two weeks of a month only.** Last month's figures are news at the start of a month; a card that sits
   unchanged all month teaches people to skip it.
3. **Up to 3 lines**, then "and N more" linking to the page.
4. **A fixed key, `last-month`**, after Noticed in your records, so Arrange Home keeps its place and a hidden card
   stays hidden.
5. **No verdict.** It says it never calls a month good or bad, as the page does.

## Why
User 1 wanted the dashboard to feel less like a spreadsheet. Results that only exist on a page nobody opens do not do
that; Home is where the household looks every day.

## What else we considered
- **All month.** Stale by mid-month, and the page is one link away.
- **Wins written down too.** Those are the household's own words, already on the page; the card is for what the
  program worked out.
- **Counts against the month before.** Need "every entry is in" for both months; the page says them with that care.

## Downsides
- Home asks the database a few more questions in the first two weeks of a month (one or two per declared rule); the
  speed gates still pass.

## How hard to undo
Easy. Stop passing `last_month` to `home_cards`.

## Revisit if
- Households want to choose how long the card stays, or want it to stay hidden for one month only.
