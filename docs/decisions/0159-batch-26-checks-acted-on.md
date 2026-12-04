# 0159. Batch 26 checks acted on: bank-file numbers, private view titles, Money plans on a phone, hidden Needs attention

- **Status:** Accepted
- **Date:** 2026-12-04
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Four fixes from Lane B's batch 26 checks. A short account number in a bank file is now left out completely, and a
left-out column's heading is never repeated. A view that shows a private list is called "Private view" everywhere, so
its name cannot give away what it is about. Money plans read properly on a phone and print without buttons. When
Needs attention is hidden on Home, the line that says so is near the top.

## What we chose
1. **Bank files (decision 0150).** Lane B's patch `0001-money-import-redaction.patch`, adapted. `fraud_guard.mask_for_import`
   now finds an account, card, policy, member, customer, ID, BSB, routing or sort code, PIN or CVV label followed by a run of 3 to 7
   digits (spaced, dotted or dashed too, any letter case) and leaves the whole cell out with the fixed words it already
   uses. Longer numbers keep their last 4 digits as before; dates, amounts and quantities stay as they are. A dropped
   column is recorded only as one fixed notice, never its heading, on the first screen and when the page is carried
   to the next step. A carried page whose left-out list holds anything else (at most 32 fixed notices) is treated as
   expired, without repeating what it held. The Review page now says "Not brought in: 2 columns of account, card or
   branch numbers or other private details", and the masking notes say short numbers and codes keep no digits.
2. **Private view titles (decision 0155).** Lane B's patch `0002-private-view-titles.patch`. A view is private when any
   of its panels reads a private list, a list that is switched off or gone, or the view was saved by a newer program.
   A private view is called "Private view" on Home, Arrange Home, My views, its own page (closed, `?show=1` and after
   a POSTed Show), its Change and Add panel pages, the browser title, print and every button label. Lists are sorted by
   the name shown, so the hidden name does not set the order. The Change page leaves the Name box empty: blank keeps
   the saved name, typing replaces it. A view with only public panels keeps its own name.
3. **Money plans at 320px (decision 0154).** Each plan value cell has its column name in `data-label`, so the phone
   layout reads "Planned: 400.00 AUD" instead of ": 400.00 AUD". On a phone a chart table's caption takes the full
   width, and a full-width note row has no leading colon. Printing the plan hides the site header, the month links,
   Show and Hide amounts and the change and add links, and keeps "Outside these plans" in one piece.
4. **Hidden Needs attention (decision 0153).** The one-line reminder now sits under the Home heading and the Arrange
   Home button, above the cards, instead of after them.

## Why we chose it
- The privacy rule (0141) says full bank account numbers are never kept. A 7-digit account number is full, so keeping
  its last 4 digits, or the heading that named it, still kept most of it.
- A view's typed name is written by the household and can name the person or topic of a private list, which the
  closed page is meant to keep out of sight.
- A phone row that starts with a bare colon cannot be read; the desktop table already had the column names.
- On a phone the reminder followed about two dozen long cards, so in practice it could not be found.

## What else we considered
- Keeping the last 4 digits of a short labelled number: rejected, that is most of the number.
- Showing a left-out heading after masking it: rejected, a heading can still name an account holder or type.
- Showing a private view's own name after Show: rejected for now. Show reveals private rows, not the title, and the
  title would then reach print and the Change page. Lane B's conservative proposal is followed.
- Moving the reminder into the arrangeable grid: rejected, the household chose to hide that card.

## What this costs us (the downsides)
- A description such as "Card 100" or "ID 2024" now loses the whole cell, not just the number. The row is still
  brought in, its words replaced with the fixed "details left out" words.
- The Review page no longer says which column was dropped; only how many.
- A household cannot read their own private view's name anywhere in the program; they can rename it.
- A view with no panels yet still shows its typed name if pinned on Home: until a panel is added, nothing says it
  is private.
- Details already saved before this change stay in history and older backups; this is not an erasure.

## How hard it is to undo
Easy. Each part is a few lines in `fraud_guard.py`, `records_ledger_import.py`, `my_views_pages.py` and three
templates; no stored data changed shape.

## We should revisit this if
- Households report ordinary shop names being left out of bank-file imports.
- Households ask to see their private view's own name after Show.
- A private-erasure decision is taken (see `workbench/drafts/private_erase/`).
