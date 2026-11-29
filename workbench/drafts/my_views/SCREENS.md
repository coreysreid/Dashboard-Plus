# My pages: household screen flow

Batch 25 item 147, planned 29 November 2026. This is a proposed flow for
household-built dashboard pages and simple tables. It is **not a shipped
screen**. Decision 0148 ships read-first record cards; decision 0149 ships
**Arrange this page** for records of one list, such as all pets. Decision
0153's Home arrangement was still an open pull request when this was drafted.
The My pages flow needs its own core work even if that Home change lands.

## Entry and first page

Proposed Home link: **My pages**. The first visit says:

> No pages made yet. Choose a picture or a list you already use, then put
> it where it helps you.

Buttons: **Make a page** and **Make a table**. The latter opens the same new-page
builder with a table as its first card; a table uses one of the page's three
card places. A small line below says
**These pages use your saved records. Making a page does not copy or change
them.** No chooser offers a switched-off module or a source the household
cannot open. No typed title or caption is offered in version 1; the page has
a neutral generated title such as **My page 1**, while each public card uses
its source's checked wording. A whole private page has the neutral closed
title **Private page** before Show.

The list of saved pages shows a generated title or **Private page**, the
source count if the source itself permits a count, **Open**, **Arrange** and
**Remove page**. It never puts a private subject name in the list, address,
link tooltip, search suggestion or browser title. The link uses an opaque
random page ID, not a subject or source name.

## Make a dashboard page

1. **What would you like on this page?** The chooser groups available
   declared pictures and lists by part, such as Pets or Things to do. It
   offers only source-owned shapes and their source-owned words. An invented
   example can choose **Rex's recorded weights**. A private source is
   **Private view** until a fresh **Show choices** action; an allowed count
   can be shown without identifying the person. This is a session-checked
   POST, not a link parameter or a remembered setting.
2. **Choose a record**, only when that source declares one. The builder
   keeps the subject's stable ID, never a name match. **Choose dates** offers
   declared choices such as **Last 3 months** or a checked fixed range.
   Its preview says **Last 3 months, through today** or the two fixed dates
   in the household's date order. **Choose how to show it** offers only the
   declared dots, bars, calendar, timeline or short latest-value card.
   Unavailable shapes explain why: **This list has no line chart.**
3. **Preview this page** puts the answer in words before any graphic: source,
   subject if public, period, unit, what is missing, the source caveat and
   **See the same values as a table**. A period with no accepted records
   says **Nothing recorded in this period.** A partial period says **So far**;
   it is never presented as a full month or a zero. The graphic and equal
   table come from the same source calculation and current accepted records.
4. **Add another card** can add a second or third declared panel or table. At three,
   the button is replaced by **This page has three cards. Make another page
   to add more.** The preview numbers cards in reading order and keeps each
   source's own unit and caveat. It never combines pet weight with food put
   out on one unexplained scale or computes a cause.
5. **Save page** asks **Show this page on Home?** with **Yes, show on Home**
   and **Keep under My pages**. It saves configuration only. The notice says
   **Page saved. Your records have not changed.** A Home card has one short
   source answer and **Open page**; it does not place an entire long table
   on Home. **Remove from Home** keeps the saved page. **Remove page** asks
   **Remove this page? Your records and original charts stay as they are.**

## Arrange and reset

On a saved page, **Arrange this page** lists each card in current reading
order. Each has **Move earlier**, **Move later**, **Hide**, and **Width: 1,
2, 3**, with names including the card's safe title. A private card's closed
name remains **Private view**. Buttons work with scripts off and a keyboard,
post with the session token and announce **Moved Recorded weights before
Feeding calendar.** The DOM, keyboard, screen-reader, skip-link and print
orders all follow the saved order. There is no dense visual packing that
would make the visible order disagree with reading order.

**Hidden on this page** lists hidden cards with **Show card**. Hiding one
changes this page only; it does not delete records or remove the source's
original chart. **Put back as it was** restores this page's usual order and
widths after a confirmation that names only these choices. It does not
reset another page or the shipped per-list record layouts from 0149. When
a source is switched off, its card stays in the saved plan but shows the
neutral **This part is switched off. Its records are kept.** A deleted
subject says **This record is no longer available. Choose another record
or remove this card.** A same-name record is never substituted.

When Home arranging from 0153 is available, a saved public page can appear
as one Home card with a stable key. Moving, hiding or widening that Home
card does not reorder the page's inner cards. A Home card for a private page
must use the neutral title and allowed count before Show. The existing
0149 **Arrange this page** applies to per-list record pages; it cannot by
itself create a new dashboard page, table or Home card.

## Make a simple table

The first question is **Which list do you want to see?** Choose one
switched-on, permitted source list. The invented example uses **Recorded
weights for Rex**. Then **Choose columns** offers source-approved, readable
columns, such as Date and Weight, in a checked order. **Show only** offers
one source-approved, typed condition such as **Date is on or after
01/08/26**; **Sort by** offers an approved column and **Newest first** or
**Oldest first**. The preview says the chosen list, date order, columns,
unit and result count where that count is allowed. **Save table** saves
the choices, not a copy of rows. A correction, deletion or Undo in the
source is reflected when the table is opened again.

The builder refuses a private or unavailable filter/sort column even if
the household did not choose to display that column: row membership and
order can expose a private value. Exact message: **That column cannot be
used to narrow or order this table while it is private. Choose a visible
column instead.** There is no typed formula, join, SQL, free title or
second list. A table with no matching accepted rows says **No records
match these choices. Change the date or clear the filter.** An empty
source says **Nothing recorded in this list yet.** Neither says zero,
missed or overdue without the source's own rule.

## Phone, keyboard and print

At 320px the builder is one step per screen: **Choose source → Choose
record → Choose picture or columns → Choose dates/filter and order → Preview
→ Save**. **Back** keeps checked choices but never keeps a private Show.
The preview puts its title, period, unit, caveat and text answer before a
compact graphic. A table presents each row as labelled fields or another
accessible one-column form; no document-wide sideways scroll is required.
On Home, a saved page is one card per row. Every control has a visible
keyboard focus mark; moving cards works without drag. After a move, focus
returns to that card's notice. At 200% text zoom, titles and buttons wrap
without clipping.

**Print this page** first opens a preview. The default copy keeps private
cards closed even after an on-screen Show. It includes each public panel's
title, source, date span, units, caveat, legend and equal table, with table
headers repeated on continuation pages. It omits Edit, Arrange, Show and
Move controls. A separate **Print these private details** flow would list
the exact details that will be on paper and ask again; until that exists,
the print preview offers only neutral placeholders or source-approved
counts for private cards. A saved table prints its visible source-approved
columns and the applied filter/sort words, not hidden columns.

## Sharing and closing

The first version says **This page layout stays on this computer.** A
record's existing sharing choice still applies to its source data; sharing
that record does not share a page layout or make a closed private card
open elsewhere. A later layout-sync choice needs a separate household
decision and explicit consent. Export, helper descriptions, change logs,
notifications and a paired computer must not receive a private subject
name or the saved selector merely because a page was made. A screen Show
is fresh, session-checked, no-store, and closes on reload, Back and Home
revisit. Printing shown private details requires its own confirmation.

All example names and values here are invented. This document was checked
against decisions 0148, 0149, 0140 and the existing My views plan on
29 November 2026; it makes no household health or safety claim.
