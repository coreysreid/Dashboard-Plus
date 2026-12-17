# 0225. Noticed in your records on Home

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.2 (ask, with a small budget), 0153 (Home as one card grid with Arrange Home), 0179 (This
  week at a glance), 0221 (Noticed in your records), 0224 (Could they be related)

## In plain words
While Noticed in your records has a shift to ask about, Home shows a card for it, after This week at a glance: "1 shift
to look at", then each shift (up to 3) as a link to its question, such as "Pepper: Food put out · shifted around
21/10/26", with "asks about your note" when a note near it will be asked about. It says it never gives a reason. Once
every shift is answered or set aside, the card goes. Arrange Home can move or hide it like any other card.

## What we chose
1. **The same check as the page**, run when Home opens: the same measures, Holm's correction, last 3 months, budget of
   3, set-aside and answered shifts left out. It took well under a tenth of a second for 16 measures over a year.
   To keep Home's database questions down, a page that keeps reads (decision 0199) now asks once per list for its
   records' rows, readings, notes and "every entry is in" statements, and keeps each record's share, where it
   asked once per record. The check went from 60 questions to 14 in the mixed household of decision 0207, and
   Home from 106 to 120. Home's ceiling there goes from 120 to 135, and the Noticed page gets its own (30).
2. **A card only when there is something to ask.** No "nothing noticed" card; the quiet link at the bottom of Home
   stays for anyone who wants to look.
3. **Names and days only.** The numbers and the question stay on the page; the card says where to go.
4. **A fixed key, `noticed`**, so Arrange Home keeps its place and a hidden card stays hidden.

## Why
User 1 wanted the dashboard to feel less like a spreadsheet. A household that never opens Analysis would never see
that something shifted; Home is where they look every day, and the card only appears when it has a question.

## What else we considered
- **Showing the headline with numbers on Home.** Long for a card; the page shows it.
- **Working it out once a day and keeping it.** Not needed at today's speed; revisit if Home slows.
- **Always showing the card, empty or not.** A card that usually says "nothing" teaches people to skip it.

## Downsides
- Home does a little more work each time it opens, growing with the number of lists and measures (not years).
- Reading a whole list once and keeping one record's share reads more rows than it needs on a page that shows only
  one record; the rows are a year at most, and the page that reads ahead was already doing this for other reads.
- A shift can appear on Home the moment a record is added, before the household thinks it is "done" entering.

## How hard to undo
Easy. One card kind on Home and a few lines in `app.py`; the reading-once change can stay or go on its own, and the
test that pages read ahead show exactly what they show read one by one now covers the Noticed page too.

## Revisit if
- Home's time to open grows noticeably (time it with `tools/time_pages.py`), or households hide the card often.
