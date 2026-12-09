# 0168. Due today on the first phone screen, and a record's own date never crowded out

- **Status:** Accepted
- **Date:** 2026-12-09
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
On a phone, the first thing coming up on a pet's or car's page, such as Luna's kidney tablets due today, is now on
the first screen without scrolling. A record with many linked dates now always keeps its own due date (such as a
pet's vaccinations) in the due part of its Summary, lists the three soonest linked ones and says "and 7 more" for
the rest.

## What Lane B found
The re-walk of decisions 0148, 0156 and 0157 (`workbench/reports/2026-12-05-record-summary-rewalk.md`, batch 27
item 157) measured two problems:
1. At 320×640, Garcia's Luna: the linked treatment due today ran from y=639 to 690, past the 640px fold. All three
   example vehicles' first linked dates ended at y=664.
2. With one later own date and 10 earlier linked dates, the own date was pushed out of
   `watch.coming_up(..., limit=10)` before `summary()` looked for it. It then showed as a plain date under "About",
   without its "due" words.

## What we chose
- **Own date picked from every date.** `record_page.summary` asks `watch.coming_up` for every date
  (`limit=None`, now allowed) and takes the record's own watched date from that full list. Linked dates are then
  capped at `COMING = 3`, soonest first, so an overdue or due-today one is always listed first. The rest are counted
  in a new `more` value, shown under Coming up as a muted line "and 7 more".
- **Tighter phone spacing, Summary only.** Under 30rem wide: the record tools and the grid below them have half the
  space between them, the Summary's small headings (Coming up, About <name>) are body-sized with small margins, and
  its fact rows sit a little closer. Nothing else on the page or on wider screens changes. The order from 0157 is
  kept: measures, own watched dates, Coming up, then About <name>.

## Measured (Chromium, 320×640, page positions before scrolling)
| | Before | After |
|---|---|---|
| Garcia, Luna: "Kidney support tablets: due today" ends | 690px | 633px |
| Garcia, Luna: latest weight ends | 488px | 470px |
| Garcia, Luna: own vaccinations date ends | 569px | 545px |
| Every example vehicle: first linked date ends | 664px | 607px |
| Smith, Rex: first linked date ends | 639px | 582px |
| Summary top | 364px | 348px |

The browser check now fails if Luna's first Coming up line is not "Kidney support tablets: due today", does not end
on the first 320×640 screen, or does not follow the weight and her own date. It also checks every Garcia vehicle's
first linked date ends by 640px.

## Why we chose it
- What is due today is what needs doing; it should be readable as soon as the page opens.
- A record's own date is about that record. It must not depend on how many linked records there are.
- Spacing is the smallest change that gains the 50px needed without moving lines out of 0157's order, hiding words or
  shortening them.

## What else we considered
- Moving a due-today linked date above the record's own date: faster for that one case, but it breaks the reading
  order 0157 set and User 1 accepted.
- Putting the label and value on one line on a phone: gains more room, but long values wrap badly at 320px and it
  looks unlike every other list of facts.
- Linking "and 7 more" to a full list: there is no single page for one record's linked dates yet; the linked cards
  further down already list them.

## What this costs us (the downsides)
- The phone Summary is a little denser; the small headings are less set apart.
- Luna's due-today line ends 7px above the fold. A longer treatment name or a bigger system font can still push it
  past; the browser check will say so.
- `summary()` now reads every linked watched date for the record, not the first 10. For a household-sized list this
  is a handful of rows.
- "and 7 more" is not a link.

## How hard it is to undo
Easy. Remove the 0168 `@media (max-width: 30rem)` block in `base.html`, and the `more` line in `form.html`; set
`COMING` back to a slice of `due` in `record_page.summary`.

## We should revisit this if
- A household often has more than three linked dates and wants to see them all in one place.
- The header or the record tools grow on a phone and the due-today line falls below the fold again.
