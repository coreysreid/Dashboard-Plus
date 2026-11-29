# 0156. Record pages fit the screen: facts first on a phone, no blank column

- **Status:** Accepted
- **Date:** 2026-11-29
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
On a phone, a pet's, person's or car's page now shows its summary straight under the name and the Edit button.
The other Add buttons and Arrange this page sit under one **More** button beside Edit. On a laptop or a wide
screen, the cards now fill each row: at 1280px the summary sits in one column beside the weight chart instead of
leaving an empty column. A width the household chose in Arrange this page is kept as it is.

## What was found
Lane B's batch 25 item 146 re-walked the read-first record pages (0148) in three invented households
(`workbench/reports/2026-11-29-read-first-pages.md`):
- at 320px the Summary started 707 to 783px down a pet's or car's page, after the Add buttons, Arrange this page
  and four lines of Skip to links, so the facts needed a scroll;
- at 1280 and 1440px the grid has three columns, and Summary and the chart each took two, so the chart wrapped
  and a column beside Summary stayed blank.

## What we chose
1. **On a phone (40rem and narrower)** the row under the name keeps Edit and any one-step button (such as Mark
   returned) in view. The record's other Add buttons and Arrange this page fold under a **More** disclosure in the
   same row (a plain `details`, no script); its name for a screen reader is "More: add something linked or arrange
   this page". On a wider screen the buttons sit beside Edit as before (0135's fold for more than four is kept).
   Both groups are in the page; CSS shows one and `display: none` removes the other from the tab order and from
   screen readers, so nothing is heard twice. The phone copy of Arrange has its own id (`arrange-page-more`).
2. **Skip to on a phone** stays in the same place in the page but is visually hidden until it has the keyboard
   (`:focus-within`), like the "Skip to main content" link. A screen reader still reads it in order.
3. **Cards fit the grid's columns.** The page works out, for every column count from 2 to 8, how many columns
   each card spans (`page_layouts.fit`), and writes it in a `data-fit` attribute (`"2:2 3:1 4:2 …"`). Container
   queries on the card grid pick the right one (n columns fit once the grid is 23n−1rem wide: 22rem cards and 1rem
   gaps). The rule: keep the reading order; leave no blank cell before the last row; then change as little as
   possible. A card without a chosen width may shrink to one column (Summary shrinks first, so it sits beside a
   chart at three columns) or a one-column card may grow to two to close a gap. The phone stays one column.
4. **Chosen widths are kept.** A width pressed in Arrange this page is now saved even when it equals the card's own
   width, so pressing "2" on Summary keeps it two wide at every width (the other cards then fit around it).
   Arrange this page says "Now: fits the screen" for a card with no chosen width, and marks no width button as
   pressed. Earlier saved layouts are read the same way: a stored width is a chosen width. Put back as it was
   forgets every choice. Home (0153) keeps its own widths for now.

## Measured (Chromium, invented Smith, Garcia and Taylor households)
| Page | Before | After |
|---|---|---|
| Pet, Summary top at 320×640 | 783px | 364px |
| Pet, first fact bottom at 320×640 | 883px | 463px |
| Vehicle, Summary top at 320×640 | 707px | 364px |
| Person, Summary top at 320×640 | 493–560px | 364px |
| Pet first row at 1280 and 1440 (3 columns) | Summary 2, 1 blank | Summary 1 + chart 2 |
| Vehicle first row at 1280 and 1440 | Summary 2, 1 blank | Summary 1 + chart 2 |
| Pet first rows at 1600, 1920 | full | full (unchanged) |
| Pet at 800–1024px (2 columns), Food put out today | 1 column, 1 blank | 2 columns |

## Why we chose it
- It answers both findings with the card order unchanged, so what is read aloud is still what is seen.
- Edit is still the first thing after the name on every width; More is beside it, not elsewhere on the page.
- Working out the spans on the server from the cards actually on the page handles every module and every saved
  layout, where a fixed CSS rule ("Summary is one column at three columns") would leave new gaps on pages with
  other cards, such as a person whose Summary is followed by one-column cards.
- Container queries measure the grid itself, so a scroll bar or the page's side padding does not shift the
  column counts.

## What else we considered
- Moving the Add buttons below Summary on every width: on a laptop they are useful beside Edit (0148), and the
  report only found a problem on a phone.
- One `details` for every width, opened on a wide screen by CSS (`::details-content`): too new to rely on, and
  closed content is not reliably read by screen readers.
- Dense grid packing: it reorders cards on screen away from the reading order (0135, 0148).
- Two columns at 1280px with every card one column: the chart would be no wider than Summary, and three-column
  cards could not be chosen.

## What this costs us (the downsides)
- The phone's Add buttons are one more tap away, behind More.
- The tools row is in the page twice (one hidden by CSS); a change to it must be made in both.
- Pressing a card's own width in Arrange this page now saves a choice (and a history line) where it did nothing.
- A browser without container queries (before Chrome and Edge 105, Firefox 110, Safari 16) shows one-column cards
  on a record page.
- A card shown one column wide by the fit, such as Summary at 1280px, has less room for long facts.

## How hard it is to undo
Easy. Remove the `fitted` class and `data-fit` from `form.html` and the record cards go back to the span classes;
remove the `tools-more` details and its CSS for the phone row. Saved widths stay valid either way.

## We should revisit this if
- People on phones cannot find Add or Arrange this page under More.
- A household finds Summary too narrow at 1280px and sets it to 2 on many lists: make two the default there.
- Home shows the same blank columns: give it the same fit.
