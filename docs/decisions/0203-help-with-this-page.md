# 0203. Help with this page

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Every page now has a small "Help with this page" link at the top right, under the menu. It opens the help page
that fits, at the part that fits: on a Stock batch's Count page it opens Stock and batches at "Count this batch".
A page with no help of its own yet opens the Help index. The link is quiet, does not move anything else on the
page, fits a phone and is left off when you print.

## What we chose
- **One table in one file.** `help_page.py` holds the whole mapping, next to the topics it points at:
  - `PAGE_HELP`: a page (its Flask endpoint) to a topic, or a topic and section (`"stock-and-batches#change-unit"`).
    `None` means the Help index on purpose (Settings, and moving a reminder between lists, which has no topic yet).
  - `LIST_HELP`: for pages that show one list or one of its records (the list, a record's page, Add and Edit forms,
    a record's small action form, the daily pages), the list (`"pets__weigh_ins"`) first, then its module (`"pets"`).
  - `SHEET_HELP`: a printable sheet by its module, else "Print a sheet to keep handy".
  - `help_target()` reads them in that order; anything not named falls back to the Help index, never an error.
- **Placement.** `base.html` puts one `<p class="page-help">` right after the skip target, positioned in `main`'s
  existing top padding at the right. It takes no space, so no page grows and the first screen at 320px is unchanged
  (0168's due-today check still holds). It is muted, underlined like any link, and `display: none` in print. A
  context processor in `help_page.py` fills it in; the help pages themselves show none.
- **Section ids.** The help topics' `<h2>` headings gained `id`s made from their own words (lower case, joined by
  hyphens, apostrophes and quotes dropped). No words changed.
- **The routes and topics, in short:**

| Pages | Help |
|---|---|
| Home, `/start` | Getting started |
| `/setup` | Getting started, Your first ten minutes |
| `/close` | Getting started, Save and exit |
| `/settings` | the Help index |
| `/attention` | Needs attention |
| `/supplies/*` | Needs attention, What shows there, and why |
| `/to-do`, `/to-do/{week,month,year,no-date}` | Things to do, Today, this week, this month, this year |
| `/to-do/seasonal` | Things to do, Seasonal checklists |
| `/to-do/calendar` | See the month on a calendar |
| `/calendar/*` | Calendars, Calendars for one pet or person |
| `/charts/*`, `/bars/*`, `/compare/*`, `/compare-months/*` | Charts: A pet's weight, Bars over time, Food and weight, and the top of Charts |
| `/timeline/*` | What happened |
| `/t/*/count`, `/t/*/unit` | Stock and batches, Count this batch / Change unit |
| `/shopping*`, `/receipt`, `/review/line/*` | Stock and batches, Shopping list / Bring in a receipt |
| `/views*` | My views (Make, Kinds of panel, Change, print or delete) |
| `/outcomes*` | Month by month (How a number was worked out, Print and keep) |
| `/ledger/*` | Money: Accounts and each month, Monthly plans, Bring in a file from your bank, Money back, A whole year |
| `/bring-in/*`, `/settings/import` | Bringing in an old tracker |
| `/questions*`, `/drills*` | Emergencies, Questions to think through / Practice |
| `/exit-sketch*`, `/set-up-home` | Emergencies, The way-out sketch and Home layout |
| `/country-pack` | Emergencies, Your country pack |
| `/sheet/people/*`, `/sheet/stock/*`, `/sheet/grab_list/*`, `/sheet/home_layout/*` | Emergencies: The emergency sheet, A grab list, The way-out sketch |
| any other `/sheet/*` | Getting started, Print a sheet to keep handy |
| `/review`, `/review/batch/*` | Helpers and Review, Checking what a helper sent |
| `/settings/helpers` | Helpers and Review, Add a helper and its key |
| `/settings/sharing` | What your other computers get |
| `/settings/export`, `/settings/backups*` | Backups (Where the copies are, Look at a copy first, Undo a restore) |
| `/tidy` | What Dashboard Plus never keeps |
| `/moves/*` | the Help index (no topic yet) |
| `/t/<list>...` and `/daily/<list>...` | by list: Stock lists to Stock and batches (Stock in and out for its movements, What you paid for money back); people, pets, vehicles and their running log to Records (weigh-ins and feeding to Pets: weights and food, visits to Visits, medicine plans and doses to A medicine plan, important details to Private details and Show); routines, home care and garden to Things to do; Money's lists to Money; readiness, Grab list, Home layout, Medical kits and Site plans to Emergencies; Bills, Collections, Documents, Home inventory, Lent out, Utilities and Wine to Records, A record's page |

- **Tests** (`tests/test_help_links_0203.py`): every GET route in the app's own route list is either opened at a real
  address and shows exactly one link equal to the table's answer, or named with a reason (the helper API, scripts,
  the launcher's ping, the help pages, two in-page fragments, and five pages reached only straight after a pressed
  button, whose entries are still checked); every target in all three tables is a topic that exists with a heading
  that has that id; every shipped list has a topic; an unknown page, a list from a new module, a missing page and a
  route added after start all get the Help index.

## Why we chose it
- One table is easy to read and to check: a test can walk the app's routes and the topics' headings, so a renamed
  heading or a new page cannot leave a broken or missing link.
- Pages built from module declarations are many (every list); a rule by list and module covers them, and a new
  module still gets a working link (the index) before anyone maps it.
- Using the top padding keeps the link quiet and keeps every page's layout and first phone screen exactly as it was.

## What else we considered
- A link written into each template: scattered over a hundred files and easy to forget on a new page.
- A second "Help" in the menu bar: the menu already has Help, and on a phone it would wrap the menu onto another line.
- A line of its own above each page's heading: pushes every page down by a line on a phone.

## What this costs us (the downsides)
- Endpoint names are written as text in the table, so renaming a route means changing its row (the test says so).
- The link sits at the top right, where a long page heading on a narrow screen could come close to it; it is in the
  padding above the heading, so they do not overlap, but the gap is small.
- Section ids are made from heading words: changing a heading's words means changing its id and the table (the
  test fails until both match).
- A few pages have no good topic yet (Settings, moving a reminder) and get the whole index.

## How hard it is to undo
Easy: remove the line in `base.html` and the tables in `help_page.py`; the heading ids are harmless.

## We should revisit this if
- Households miss the link or find it in the way on a phone.
- New help topics are written: Settings, moving a reminder and Bills could then point to their own.
