# 0265. A view's picture on Home

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0153 (Arrange Home), 0155 (My views), 0124 (bars over time), 0109 (charts)

## In plain words
Home was all words: a view pinned on Home showed only its name and its panels' titles. Now its card also draws the
view's first chart or bars, small, with its one sentence, such as Rex's weights for the last 3 months, and a link to
the view for the table and dates. A view with anything private in it draws nothing on Home, as before, and neither
does a panel with nothing recorded or one that can no longer be shown.

## What we chose
`my_views_pages.home_picture` renders the first panel of kind chart or bars with the same code the view's own page
uses, and Home shows only its picture and sentence in a figure, with a link to that panel on the view. Views with a
private source are skipped by the same check that names them "Private view". Calendars, timelines, tables and
running costs stay titles on Home. On Home the picture's marks keep their hover words but are not links
(`charts.picture_only`): each mark's link points into the table beside the chart, which is only on the view, and a
picture full of links made Tab cross Home mark by mark and, with a note on the chart, go left along the line. The
link under the picture opens the view.

## Why
User 1 asked for a dashboard that reads at a glance and said the first version "felt like an excel sheet". A
household chooses what it pins, so drawing what it chose puts its own picture on the first page without the program
guessing what matters. Decision 0155 left "a short answer per panel on the Home card" for later; this is the first
part.

## What else we considered
- **Drawing every panel on the card.** Three pictures per view would crowd Home and ask the database more on every
  visit; one picture and the titles keep the card short.
- **Picking a picture for Home ourselves**, such as days of water. That guesses what a household cares about; a view
  is its own choice.
- **Showing a private panel closed, as the view does.** Home has no Show, and its name is already hidden.

## Downsides
- Home asks the database more questions for each pinned view with a chart, every time it opens: 12 for one year of
  a pet's weights in the mixed speed test household (132 to 144), so that page's ceiling goes from 135 to 150.
- The equal table is not on Home; the picture's link opens it on the view.

## How hard to undo
Easy. Stop passing today to `home_cards`; nothing is stored.

## Revisit if
- Households pin many views and Home slows, or ask for a calendar's month on Home too.
