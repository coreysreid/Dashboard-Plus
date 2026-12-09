# 0170. Bring in a receipt: a household types or pastes one receipt, and it goes through Review

- **Status:** Accepted
- **Date:** 2026-12-09
- **Decided by:** Claude (technical decision delegated by User 1)
- **Refines:** 0097 and 0105 (receipt lines and Review), 0133 (a price only a person types), 0164 (Undo on Review)
- **Answers:** gap 3 of `workbench/reports/2026-12-01-current-app-intent-review.md` ("keep the pantry current after
  shopping"), journey J2 in `docs/JOURNEYS.md` (M2: "Sam can type the receipt as one purchase") and
  `docs/VISION.md` lines 26 to 31

## In plain words
Stock items and Stock in and out now have a **Bring in a receipt** button. The household types or pastes the
lines of one shopping receipt ("Kidney beans 400g x3 2.40"), with the shop and the date. The next page shows how
each line was read and what it was matched to, with a choice and an amount for each line. **Send to Review** puts
it on Review as one receipt, the same way a helper's receipt arrives: rows to accept, lines to choose an item for,
the "this may be the same receipt again" check and Undo. Nothing is added to Stock until the household accepts it.

Card, payment, approval and total lines are left out before anything is shown or kept. Photos of receipts are not
read yet.

## What we chose
- **One page, two steps** (`web/receipt_pages.py`, `/receipt`): a box for the lines, the shop (optional, 80
  characters at most) and the date on the receipt (the household's own date style, today filled in to check; a
  date after today is refused). **Check the lines** shows every line as read; **Send to Review** stages it.
  "Change the lines" reads everything again from the start. The box's text is never saved: between the steps it
  travels inside the page, already cleaned, and each step reads it again. Pages are never cached. Only the
  household's own pages reach it (session cookie and page token); the helper API has no way in.
- **Reading a line** (`core/receipt_intake.read_line`): a price at the end ("2.40", "$2.40"); "N @ price" as N
  at a price each; a count written "x3", "3x", "3 ea" or a leading "3 Lemons"; a weight or volume ("2kg", "1.2 kg",
  "500ml", "15oz"); a size ("400g" beside a count, "24pk", or a multipack "6 x 2L"); the rest is the name. Nothing
  is worked out: a multipack is never multiplied, a weight is used only for an item counted in that same measure
  (g is never turned into kg), and a pack size is never taken for a count. A countable item with no count on the
  line gets 1, with "No count on the line, so 1 is filled in. Check it." A line with no name in it (just "12.40"),
  or longer than 200 characters, is **not read as a good**: it is shown, left out by default, and the person can
  change it and check again, or send it to Review as it is.
- **Matching** (`receipt_intake.match`): a line is matched to a Stock item only when the names are the same
  (ignoring case, accents, punctuation, a bracketed size and a plural ending), and only if exactly one item has
  that name. Up to 4 close items of the household's own (sharing a word) and up to 4 catalogue goods (decision
  0048's list, by name or another name for it) are offered in the line's choice, never chosen for the person.
  Each line's choice is one of: a Stock item, "New Stock item: <catalogue name>", "Decide on Review (Choose item
  there)" (the default for a line that did not match) or "Leave this line out".
- **Sending** (`proposals.stage_receipt`): one batch of kind `import` with the fixed source name
  `/typed-receipt` (no file name can start with "/", so no spreadsheet can be taken for one), `receipt_json`
  holding the date and shop, and one row per line with `source_row` = the line's number and `source_json` = the
  line and its price as text. A matched line is a bought Stock in on that date; a catalogue choice is a new Stock
  item and its Stock in pointing at it (`{"ref": n}`), which Review shows as "Added together" (0097); "Decide on
  Review" is an unmatched receipt line (`entry_kind = 'receipt_line'`) with the count or measure as hints, which
  Review's existing Choose item and Skip line handle (0105). Every record row is dry-run first with the same check
  as an import. No migration: every column already existed.
- **Review** says "Your receipt" and "You typed this receipt from Example Market, bought on 05/12/26", "Line 3
  would add to", "As you typed it", and "This line did not match one of your Stock items" instead of a helper's
  words; Choose item says "As you typed it from the receipt". An accepted row's history names "You" (`person`),
  not an import. The possible-repeat check needs nothing new: the batch is a receipt, so a second copy with the
  same date, items, amounts and units waits for Reject this copy or Keep this as another purchase, and the check
  page already warns "These lines look like a receipt put on Review on ...". Undo after Accept (0164) works as for
  any other row.
- **Privacy** (decisions 0141, 0146, 0150, 0159, 0167): a line is left out, counted but never shown, when it
  starts like a total, tax, change, card, payment, approval, authorisation, terminal, merchant, reference or
  thank-you line, holds a partly hidden card number ("XXXX XXXX XXXX 1234"), is a negative amount (a discount or
  refund), or holds a full card number anywhere. Every other line goes through the bank file's guard
  (`fraud_guard.mask_for_import`): a long number keeps only its last 4 digits, and a line the guard would leave out
  whole is left out. The shop's name is refused, and never echoed, if it holds a card, account or ID number. The
  page carries the 0146 line beside the box and again on the check page.
- **Prices and Money.** The line's price is kept as text with the row, shown on Review "for checking only", and
  never saved as the Stock in's price: the person types a price on Review if they want one (decision 0133), as for
  a helper's receipt. No Money entry is made: the existing receipt flow makes none, and a Stock in's price never
  becomes a Money out by itself (decision 0147).

## Why we chose it
- The household already trusts Review for helper receipts and spreadsheets; reusing it means one place to accept,
  one repeat check, one Undo, and no second way into Stock that could skip them.
- Reading only what a line says, and matching only an exact name, keeps "nothing is guessed" true: a wrong match
  would put the wrong goods in Stock without anyone noticing, while an unmatched line costs one choice.
- Leaving payment lines out before display (rather than masking them) means a pasted receipt never shows or keeps
  card, approval or terminal details, even as last digits; they are not needed for Stock.

## What else we considered
- **Fuzzy matching ("TOM SPECIAL" to Tinned tomatoes):** quicker for some shops' abbreviations, but it guesses;
  close items are offered instead.
- **Adding straight to Stock from the check page:** one step fewer, but a second accept path without the repeat
  hold, group rules and Undo that Review already has.
- **Copying the typed price into the Stock in:** the household typed it, but a receipt's price may be the total
  or each, include a discount, or be in another currency; decision 0133's single place to type a price stays.
- **Creating a Money out for the receipt:** Money is off for most households and has its own accounts and
  categories; doing it here would need an account choice and a duplicate check against the bank file (0150).
- **A new batch kind "receipt":** clearer in the database, but the kind has a CHECK constraint and would need a
  table rebuild; the fixed source name does the same job.
- **Requiring a choice for every unreadable line:** safer in theory, but pasted receipts carry headers, addresses
  and dates; they are shown, left out by default, and easy to send instead.

## What this costs us (the downsides)
- **Money gap:** the receipt's spending is not recorded anywhere unless the household types a price on each row
  on Review, or records the shop in Money separately. A "record this receipt's total in Money" step is later work.
- **No photos:** local photo or OCR reading of a receipt is out of scope and left for later; the page says so.
- The line patterns are simple. Shop abbreviations ("TOM SPECIAL"), weighed goods printed over two lines, and
  receipts in other layouts read less well and fall back to "Decide on Review". A good whose name starts like a
  payment word ("Card game") is left out as a payment line; the person can type it another way.
- A header line with letters (the shop's name) is read as a good and defaults to "Decide on Review"; the person
  must choose Leave this line out.
- Choose item on Review adds a line's Stock in outside 0164's Undo, as for a helper's line (unchanged from 0105).
- A batch with lines still waiting is never an exact repeat (0105), so a receipt sent twice with unmatched lines
  only gets the softer "Some lines look like an earlier receipt" until the lines are decided.

## How hard it is to undo
Easy. Remove `web/receipt_pages.py`, its template, the blueprint line in `app.py` and the link in `grid.html`;
batches already on Review keep working because they use the existing row kinds. `proposals.author`,
`typed_receipt` and the Review wording can stay or be folded back.

## We should revisit this if
- Households leave most lines on "Decide on Review" (matching is too strict), or accept wrong matches.
- Timing an invented weekly basket (the review's suggestion) shows typing a receipt is slower than Stock in.
- Households ask to record the receipt's total in Money, or for photo reading.
