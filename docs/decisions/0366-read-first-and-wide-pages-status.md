# 0366. Read-first and wide pages: what is built, and what is left to ask

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** Claude (a status check; no new behaviour is chosen here)
- **Builds on:** 0148, 0149, 0153, 0155, 0227

## In plain words
User 1's Windows-testing feedback of 28 November 2026 asked for pages that read first, more use of a wide screen and
sections a household can move. All of it is already built. Nothing new was added for this record; two open
questions are written down below so they can be answered before anything is built.

## What User 1 asked
Decision (User 1): "navigation is clunky ... it feels write oriented not read oriented ... maybe there need to be a
toggle in the top for read write? or a balanced mode? ... it also needs use more of the screen where possible ...
do we have a flexible grid in the works? where I can move subsections or create custom layouts and tables"
(BACKLOG, 28 November 2026).

## What is already built
- **Read first, Edit one press away:** a person's, pet's or vehicle's page opens on a summary and cards; the form is
  `?mode=edit` behind a plain Edit link, working without scripts (0148).
- **Wide screens:** record pages (read view), Home and My views use a 160rem limit with an auto-fill card grid:
  four columns at 1600px, one at 320px (0148, 0153, 0155).
- **Move, hide and widen cards:** Arrange this page (0149), Arrange Home (0153), drag and drop (0227).
- **Pages a household builds itself:** My views, with up to 20 named views and Pin to a view (0155, 0340, 0341).
- **The app menu and All modules** are part of the page header and need nothing further for this request.

## What we chose
Build nothing more now. Two things that remain are not decided, so they are left as questions.

## Open questions for User 1
1. **A global Read/Edit toggle.** 0148 chose no toggle: the Edit button is one press away, and a remembered "edit
   mode" would bring back long form-first pages for whoever left it on. Do you still want a toggle at the top?
2. **Wide list pages.** Only record pages, Home and My views use the full width. The list of pets or people, Analysis
   and calendar pages stay at 64rem. Should lists with many columns also use a wide screen?

## Why we chose it
- The request is met by what exists; adding a second way into the form without a decision would undo 0148.

## What else we considered
- A Read/Edit toggle: not built, since 0148 declined it and User 1 only said "maybe".
- Widening every page: could stretch short lists and forms and needs a look at each page first.

## What this costs us (the downsides)
- The "maybe a toggle" idea stays unanswered until User 1 replies.

## How hard it is to undo
Easy. Only a record and an index row were added.

## We should revisit this if
- User 1 answers either question, or still finds a record page a long scroll.
