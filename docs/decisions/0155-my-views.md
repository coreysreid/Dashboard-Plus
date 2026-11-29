# 0155. My views: pages the household builds itself

- **Status:** Accepted
- **Date:** 2026-11-29
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
**My views** (in the top menu) lets the household make its own page, such as "Rex this season", from up to three
panels. Each panel is one picture the program already draws (Rex's weights, the feeding calendar, food put out by
week, food and weight, or what happened) for one pet, person or car and a period, or a simple table of one list:
choose up to six of its columns, one filter (such as "Pet is Rex" or "Give again by: in the next 30 days or
earlier") and an order. A view can have a card on Home. It only shows records; it never changes them. Every change,
and deleting a view, can be undone straight after.

## What User 1 asked
On 28 November 2026: "do we have a flexible grid in the works? where I can move subsections or create custom layouts
and tables". 0148 made the card grid and 0149 arranging (stages 1 and 2). This is stage 3, following Lane B's plan in
`workbench/drafts/my_views/` (PLAN.md and NOTES.md, batch 24 item 133). No separate batch 25 item 147 notes existed
on `main` when this was built.

## What we chose
1. **One table, core migration 0013.** `core__views`: a random key (never made from the name), the definition's
   `version` (1), the name (1 to 60 letters), `on_home`, `panels` as JSON (checked to be a JSON array), and created,
   updated and deleted times. A panel holds only choices: its kind, the list and declared key it reads, the subject's
   local number **and** permanent ID (0100), the period, and for a table its column names, one filter and a sort.
   Never a value, a total, rendered HTML, a formula or SQL. Each change is a line in `core__audit` (table
   `core__views`, record the view's id; actions `create`, `update`, `delete`, `restore`, `undo`) with the definition
   before and after, the pattern of 0140 and 0149.
2. **Only declared choices.** The builder lists what the switched-on modules declare: dots charts (0109), calendars
   with a `per` subject (0119), bars with a `per` subject (0124), food and weight (0151) and record timelines (0126),
   each with its own periods (a chart's declared ranges; this month or last month; the bars' day, week or month; 26
   or 52 weeks), and every list for a table. A table's columns are the list's declared columns except many-links,
   files and long notes; its filter is one declared link (a record of that list), choice, yes/no or date column with
   fixed day counts (today or earlier, the next 7, 30 or 90 days or earlier, the last 30, 90 or 365 days); its sort
   is one column either way, or newest or oldest added. Nothing is typed except the view's name. Lane B's plan allows
   three panels, so three it is.
3. **Drawn by the source's own code.** Each panel calls the same view function its own page uses (`dots_view`,
   `month_view`, `bars_view`, `compare_view`, `timeline_view`) and the same template part, so the words, caveats and
   equal tables are identical. A table counts accepted, undeleted records only, at most 50 shown with a link to the
   list for the rest.
4. **Checked when saved and every time shown.** A saved panel is checked against the live declarations at each
   render. It never guesses; it says, in the plan's words:
   - a switched-off module: "This part is switched off. Its records are kept; turn it on to see this view again."
   - a deleted record (or one whose permanent ID differs, so a new "Rex" is never shown instead): "The record this
     view used is no longer available. Choose another record or remove this panel."
   - a column, choice or period no longer offered: "This panel used a choice that is no longer offered…"
   - a declaration gone altogether: "This panel used a chart or list that Dashboard Plus no longer has…"
   - a definition from a newer program: it says so and shows nothing.
   The view and its other panels stay; Change offers Change and Remove for the broken one.
5. **Private stays behind Show.**
   - A private column (`sensitive`) in a table is a Show button for that one value, the existing POST of 0123; it is
     never a filter or a sort, whose words or order would give it away.
   - A private list (0121) in a table shows only how many records it has until **Show details**, a POST with the
     session token on the view (never an address; `?show=1` does nothing), answered `no-store`; a reload closes it.
   - A private display (the dose calendar or bars) is drawn exactly as on the person's page, closed, and its Show
     goes to its own page. Its title is "Private view" on the view, the list of views and Home.
   - No private list is ever a subject, and a link into a private list is never a filter.
   - **Print** is closed by default, even after Show: the print style hides a shown private list and every private
     cell ("Private, not printed") and prints a line saying private details are never printed from a view. The
     plan's separate private-print confirmation is left for later.
6. **The name goes through the fraud guard (0141).** A card number, a code or password after its word, a full bank
   account or an ID number is refused, and the refused name is never put back in the form. There is no other text.
7. **Home: an arrangeable card.** Each view pinned on Home is one of Home's cards (decision 0153), keyed
   `view:<id>` (its number, never its name, so a rename keeps its place), with its name, its panels' titles and
   **Open view**. Arrange Home moves, hides and widens it like any other card; unpinning a view takes the card away
   and its saved place is kept, as 0153 does for every card that comes and goes. The menu gains **My views**.
8. **Plain forms.** Make, Add a panel (choose what, then which one and the period, or the columns, filter and
   order), Change, Move earlier and later, Remove, Save, Delete, Undo and Show details are ordinary forms with the
   session token; no script is needed and none is inline (0139). Panels sit on 0148's card grid, so nothing scrolls
   sideways at 320px; a table becomes one labelled card per row on a phone.
9. **Example.** The Smiths have one invented view on Home: Rex's recorded weights for the last 3 months and the pets'
   treatments due in the next 30 days (`[[my_views]]` in `smith.toml`, loaded by `load_example.load_views`).

## Why we chose it
- It gives User 1 "custom layouts and tables" without a formula language or a query box, which would be hard to
  explain, easy to get wrong and a place to leak private details or store a code.
- Reusing each source's own view keeps one meaning per picture: a view can never say something its source page
  does not.
- Keeping choices, not values, means a corrected or deleted reading changes the view exactly as it changes the
  source page, and a stale view can say precisely what went away.
- Keeping the subject's permanent ID as well as its number means a deleted Rex is never replaced by a new Rex.

## What else we considered
- **A free title and caption on every panel** (as the brief allowed): more personal, but each is another place for a
  code or a medicine name; the view's own name, fraud-guarded, is enough for stage 1. Panel titles come from the
  source, as the plan asks.
- **Saving views as a page kind of 0149's `core__page_layouts`.** Layouts are card keys of a page the program builds;
  a view is a definition the household builds. Moving panels earlier and later on the Change page covers ordering.
- **Typed date filters** ("before 1 March"): more flexible, but a typed date is a typed expression; fixed day counts
  move with the household's day and cover "due soon" and "recently".
- **Showing a short answer for each panel on the Home card**, as the plan sketches: it would draw every panel on each
  Home visit. Titles and Open view for now.

## What this costs us (the downsides)
- Views live on this computer only. They are not in the sync change log or the export; a layout that names a private
  source needs its own consent decision before it travels (the plan's advice).
- A table cannot add up, compare two lists, or filter on two things; some households will want that.
- A private display's Show opens its own page, not the view; and a private list's Show opens every private table of
  that view at once.
- Printing shown private details is not possible from a view at all until the confirmation flow is built.
- The Home card names each panel but does not summarise it.
- Calendars of a list's own records (Garden jobs, Bills) and whole-list bars (Spent per month) are not offered yet,
  because each needs no subject and a slightly different chooser.
- The web index's line limit was raised from 40 to 45 to make room for the new row.

## How hard it is to undo
Easy. Remove the `my_views_pages` blueprint, the `view:<id>` cards in `home.home_cards` and the menu link; the table can stay unused or a
later core migration can drop it. No household record is touched by a view.

## Later stages
- The plan's private-print confirmation ("Print these details"), and a short answer per panel on the Home card.
- Own-record calendars and whole-list bars as panels; a second filter; layouts that travel, with their own consent.
- Arranging the view's own panels with the width buttons of 0149 and 0153.

## We should revisit this if
- Households try to type sums or formulas into the name, or ask for totals in a table.
- A stale-panel message is seen often after ordinary use (then declarations are changing too much).
- Someone prints a view and expects the private details on paper.
