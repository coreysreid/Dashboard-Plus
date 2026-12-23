# 0338. Recent activity

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (the page, "There should be a recent activity page"); Claude (the technical shape, delegated)
- **Builds on:** 0100 (the history of every change), 0121 (private lists wait for Show), 0123 (a pressed Show, never an
  address), 0145 (health lists), 0112 (named actions and Undo), 0323 (pages with Newer and Older), 0140 (sharing is
  consent based), 0141 (no fraud-grade details)

## In plain words
Decision (User 1): "There should be a recent activity page."
**Recent activity** (Home has a quiet link to it) lists what was added, changed, marked done or removed in the last 30
days, newest first and grouped by day. Each line is one plain sentence with a link to the record: "Added ‘Kidney
beans’ to Stock items", "Marked ‘Clean the gutters’ done", "Removed ‘Candles’ from Stock items" (with **Undo**, which
puts it back). It never shows what was written: no amount, note or other detail, only the list, the record's name and
the kind of change. Changes to private, health and money lists are left out until **Show** is pressed, on that page
only; before that it says how many are left out. Fifty lines are on a page with **Newer** and **Older**. With nothing
to list it says "Nothing has happened in the last 30 days."

## What we chose
- A page `/recent` (`src/dashboard/web/recent_pages.py`, `recent.html`) read from the history (`core__audit`) as it is;
  only the kind of change, list, record and day are taken from a line, never `before` or `after` values.
- A record's name is its own name column, or its list and number ("Batches #4"); never the longer words a list builds
  from other fields, which can hold an amount. A private, health or money list is "List #number".
- Kinds: added, changed, removed, put back and a pressed action ("Marked ‘X’ done", "returned", or "Skipped … this
  time" for a skip). An action's own change to its record, the entry its form added, and an action later undone are not
  told twice. The same kind of change to one record on one day is one line, "(3 times)". A record still waiting on
  Review, or gone for good, is left out.
- The day is the household's own day (its time zone setting). The window is the last 30 days including today.
- **Undo** is the existing restore of a removed record (`/t/<list>/<id>/restore`); no new undo was made.
- Show is a pressed POST with the session check and the reply is never cached, as on every other private page.
- Nothing is stored and no migration. Sharing, helpers, export and the sheets are unchanged. Help: a section in Month
  by month, linked from the page.

## Why we chose it
- A household can see what changed lately without opening each list.
- Showing only names and kinds keeps the page safe to glance at, and the private-list rule is the one already used.

## What else we considered
- **Showing the fields that changed.** Left out: even a field's name can say something private, and values are never shown.
- **A chooser for how many lines a page holds.** Not asked for; 50 is fixed here.

## What this costs us (the downsides)
- A change made by a helper and accepted shows like any other. A change a list makes by itself to another record
  (such as Stock's total after a batch changes) also shows as "Changed".
- Only 30 days are covered; an older change is on the record's own history.
- Undone presses vanish and the Undo's own reverse changes show as "Changed".

## How hard it is to undo
Easy. Remove the page, its link and Help section; nothing is stored.

## We should revisit this if
- Households want a longer window, a filter by list, or the time of day on each line.
