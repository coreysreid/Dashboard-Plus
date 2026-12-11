# 0189. Help pages in the app, checked against the app's own words

- **Status:** Accepted
- **Date:** 2026-12-11
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
There is now a **Help** link at the top of every page and in Settings. It
opens nine short pages, one task each: getting started, private details and
Show, what the app never keeps, sharing with other computers, calendars,
charts, the timeline, what you paid, and bringing in an old tracker. They
work without the internet and print without the menu. A test fails if a page
names a button or heading the app no longer has, so help cannot quietly go
out of date.

## What we found first
The app shipped no help for households. The decisions index has a helper
guide for AI assistants (0102, 0138), but nothing a person opens to learn the
app; `docs/` holds plans and decisions, not user help, and the README's
Windows section covers download and updates. Lane B wrote ten guide pages in
`workbench/drafts/guide/` on 17 and 27 November 2026. Checked against today's
templates, most of their names were still right, but some had gone stale:

| Draft said | The app now |
|---|---|
| a **Safe to drink** box for water | asks **Is this water safe to drink now?** with two answers |
| correct the amount, or open the item and Count this batch | amounts live in **Batches**; **Count this batch** is on a batch |
| choose dates "either way" by ticking each | one tick: **These dates are read the way I meant**, then Check again |
| a helper's price is saved if typed before Accept | typed under **Save a price with this Stock in?**, never copied in |
| Show hides again on going back or reloading | it hides on leaving or reopening the page; **Hide details** hides sooner |
| sharing had no health question | health lists ask **Share them or keep them here?** (0145) |
| the Dose calendar shows doses only | a medicine plan's times show as **Not recorded yet** (0184) |
| Food and weight, doctor visits, Shopping list, receipts | not in the drafts; mentioned briefly where they belong |
| download steps with the project's hosting address and screenshot links | left out: Help is read inside the app, so it needs no download steps and no outside links |

NOTES.md is Lane B's hand-off note, not a page, so it was not shipped.

## What we chose
- A small blueprint, `web/help_page.py`, serving `/help` (the index) and
  `/help/<topic>`; an unknown topic is the ordinary 404 page. Each page is a
  plain Jinja template in `templates/help/`, extending one frame with a
  **Help** trail and an "Other help pages" list.
- **Help** in the header next to Settings, and a ninth section, **9. Help**, in
  Settings. `/help` needs the usual session like every page; it is not behind
  the setup questions, so it opens during first setup too.
- Each page was rewritten against the current templates, in short plain
  words, with examples from the made-up Smith household (Rex, Bob Jones).
- Bold is kept for names of controls, headings and fields. `help_page.TOPICS`
  lists, per page, every name its bold text quotes. The test
  (`tests/test_help_pages_0189.py`) checks both ways: a page's bold words are
  exactly its list, and every listed name still appears in the app's own
  templates, code or module labels (the help files themselves left out).
- Every page works offline (no outside script, style, image or link), fits
  320px (the browser check's 320px sweep now opens the index and all nine
  pages, and the sweep's page limit went from 60 to 70 so it reaches as many
  other pages as before), and prints without the header, footer and topic list.

## Why we chose it
- Help inside the app is where a household looks, and it needs nothing else
  installed or online.
- The curated list is practical: one line per page, and a name that changes in
  a template fails a test that says which help page to fix.
- Plain templates keep the words easy to edit, like every other page.

## What else we considered
- Shipping the Markdown drafts and rendering them: needs a Markdown library
  (a new dependency) and still leaves names unchecked.
- Checking every quoted phrase automatically, with no list: help uses ordinary
  words in quotes too ("nothing recorded", "so far"), so it would either miss
  names or flag plain sentences.
- Help text beside each control instead of pages: the app already does that
  in field help; these pages explain how the parts fit together.

## What this costs us (the downsides)
- Words in help can still drift where they are not bold: a changed
  behaviour with unchanged names is not caught. The test only proves a name
  exists somewhere, not that it is on the page the help describes.
- A name made up in a template from parts (such as "Bring in 12 weigh-ins")
  cannot be quoted in bold, so the help says "the Bring in button".
- One more link in the header; on a phone the header may wrap one more line.
- Nine more pages to keep current when screens change.

## How hard it is to undo
Easy. Remove the blueprint, the `help/` templates, the header and Settings
links, the test, the README line and the help paths in `browser_check.py`.
Nothing is stored.

## We should revisit this if
- Households ask for help on a page that is not covered (Money, Review,
  My views, helpers, the way-out sketch are not covered yet).
- The control check gets in the way of ordinary wording changes often.
- A second language is added: the pages would need translating with the app.

## Questions for User 1
1. Should **Help** stay in the header for everyone, or only in Settings once a
   household has used the app for a while?
2. Which topics next? Candidates: Review and helpers, Money, My views,
   Things to do, the Shopping list and receipts, backups and restore.
3. Should Help link to the screenshots gallery or the project's page online
   for download and update steps, or stay fully offline as now?
4. Lane B's draft folder `workbench/drafts/guide/` can now be removed from the
   workbench (Lane A does not edit it). Remove it, or keep it as a record?
