# 0330. A page for each clinic or doctor

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (the page, 2026-12-18); Claude (the technical shape, delegated)
- **Builds on:** 0181 (Doctor and other visits), 0121 (private lists say only how many until Show), 0123 (a pressed Show,
  never an address), 0145 (health lists ask first), 0140 (sharing is consent based), 0141 (no fraud-grade details)

## In plain words
Decision (User 1): a clinic or doctor in People gets a page of the visits where they were seen, "yes".
A clinic or doctor's page in People now has **Visits here**, a link to a page that lists the visits where they were
seen, newest first, as a table of the day and who was seen. Like every private list it says only how many ("3 visits
recorded.") until someone presses **Show**. The reason and notes are never on it; they stay on each visit's own page
behind their own Show. With nothing yet it says "Nothing in visits yet." A visit's own page, once shown, links back to
its clinic or doctor's page.

## What we chose
- A new page `/clinic/<person>` (`src/dashboard/web/timeline_clinic.py`, `clinic_visits.html`), words and an equal
  table with no chart. A GET says the count; a POST with the session check (never an address) lists the newest 100
  visits (day and the person who went), the rest on the Visits list.
- A "clinic or doctor" is a person whose relationship is professional, or who has doctor or dentist in Who to call.
  Their record page gets a card with a link and no private word. The page itself works for any person chosen as who
  was seen, so a visit's own page can link to it.
- No stored field, no migration, no change to sharing, helpers, export or the sheets: the page reads Visits as it is.
  Visits stay a private health list kept here until the household answers the sharing question.

## Why we chose it
- It is what User 1 asked for, and a household can already record who a visit was with.
- Reusing the private-list rule (count first, Show to list, no names in an address) means no new privacy question.

## What else we considered
- **The existing "listed under" panel.** It skips private lists on purpose (0121), so it could not show visits.
- **Listing the kind or reason.** Left out; the page answers "when and who", and the rest stays behind Show.

## What this costs us (the downsides)
- The card appears only for professionals and doctors or dentists in Who to call, so a friend who is a doctor has no
  card until their relationship or role is set (the page still opens from a visit).
- The count before Show says how many visits a clinic has seen, as every private list says how many.

## How hard it is to undo
Easy. Remove the page, the card and the link; nothing is stored.

## We should revisit this if
- Households want the kind of visit or a year filter on the page, after Show.
