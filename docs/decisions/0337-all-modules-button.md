# 0337. An All modules button in every page's header

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (request of 22 Dec 2026), built by Claude

## In plain words
Every page has a grid-of-nine-dots button at the top left, named **All modules**. It opens one plain page that lists every page and every area the household has switched on, as links, like the app grid in other office suites. Helpers (where an app or assistant is connected) is third in the list, high up.

## What we chose
- Decision (User 1): "The home or main menu page should show all the modules including app connections which should be reasonably high up on the list"; "The main page should be accessible too, right, as almost like an app drawer? Kind of like g suite, m365, and salesforce. Trying to leverage muscle memory".
- The button is a plain link to `/all-modules`, so it works with no script and the strict page rules (decision 0139) are untouched. The page is a full page, not a pop-up panel, so there is no focus trap, no Escape handling and nothing that can fail at 320px.
- The page lists: the always-there pages (Home, Things to do, Helpers, Needs attention, My views, Review, and the Shopping list when Stock is on), each switched-on area (one link to its main list, then its other lists), and Settings, Help and Save and exit. The areas come from the same grouping Home uses.
- Project decision: Connections keeps today's address `/settings/helpers` and today's label **Helpers**. Renaming the label would touch helper, consent and sharing files that this piece does not edit; it is a separate decision.
- The icon is nine dots drawn in the text colour (so it follows dark colours and forced colours), hidden from screen readers, with the accessible name on the link. It is a 32px target.

## Why we chose it
Muscle memory from app grids, with the least that can go wrong: a link, a heading and lists.

## What else we considered
- A `details`/`summary` panel in the header: it would be pushed around by the header's wrapping on a phone, and a long list of areas needs a page anyway.
- A script-driven pop-up: more to get wrong for the Tab key and a screen reader, and it needs script.

## What this costs us (the downsides)
- One more click and a page load rather than a floating panel.
- One more item in an already full header; at 320px it sits on the name's line.

## How hard it is to undo
Easy: remove the link in `base.html`, `all_modules_pages.py` and its template.

## We should revisit this if
- The label Helpers becomes Connections, or a household wants the panel to float over the page.
