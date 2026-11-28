# 0150. Money, stage 2: bringing in transactions from a bank's CSV file

- **Status:** Accepted
- **Date:** 2026-11-28
- **Decided by:** User 1 (Finance is the next big piece, 2026-11-28; stage 2 is the bank file); Claude (the
  technical shape, delegated)
- **Builds on:** 0137 (Bring in earlier entries: preview, one transaction, one Undo), 0080 (the file read in memory
  only), 0140 (sharing choices), 0141 and 0143 (no fraud-grade details), 0147 (Money stage 1); Lane B's plan
  `workbench/drafts/finance/` (PLAN.md, NOTES.md and the invented example CSV)

## In plain words
On an account's page in Money there is now **Bring in from a bank file**. You download a CSV file from your bank's
website or app yourself, press Show, and choose it. The program reads it on this computer, guesses which column is
the date, the description and the amount, and shows every row as it will be saved. Rows that look already recorded
start unticked, and so do rows before the account's starting date; rows that can't be read say why. You tick or
untick rows, optionally choose what each was for, and press **Bring in the ticked rows**. One Undo takes them all off
again. A full card or account number in the file is masked to its last 4 digits before anything is shown, and a
column of account numbers or BSBs is never brought in at all. The file itself is never saved, and the program never
logs in to a bank.

## What User 1 asked
Stage 1 (0147) said "Bringing in a bank's spreadsheet file is the next stage." This is that stage, following Lane
B's plan item 4: a file the person downloaded, mapped to one existing account, previewed with possible repeats,
added at once with one Undo, never keeping the file.

## What we chose
1. **Pages** (`web/ledger_import.py`, `ledger_import.html`) at `/ledger/<module>/account/<id>/bring-in`: a Show
   step first (every later step is a POST carrying `shown`, `no-store`, nothing private in an address), then the
   file, the columns and the preview on one page, then a summary with Undo. A closed account takes nothing. The
   account page links here. Helpers have no way in: these are ordinary pages behind the session cookie and page
   token, and every Money table still says `suggestions = false`.
2. **The file stays in memory.** `UploadRequest` keeps uploads to these paths in a `BytesIO`, never a temporary
   file, with their own limits. `read` decodes it (UTF-8, or the Windows letters many banks use), refuses OFX, QIF,
   PDF and binary files in plain words, reads the CSV (comma, semicolon or tab; with or without a heading row) and
   screens it at once. What travels between the steps inside the page is that **screened sheet**, never the file;
   each step screens it again, so a changed page cannot slip a number past the screen.
3. **Screening** (`fraud_guard.mask_for_import`): every heading and cell. A full card number keeps only its last 4
   digits (••••1111), and so does any other run of 8 or more digits in groups of 3 or more (an account number with
   no word before it). If the cell still holds a full bank account, an ID number or a code after its word, every
   long number is cut to its last 4 digits, then a code's digits are hidden (DOOR CODE ••••); if anything is still
   found, the cell becomes "[details left out]". Dates and amounts are never touched. A column whose heading names
   an account, card, BSB, sort code, routing, IBAN or SWIFT number, or whose every cell is a long bare number, is
   dropped whole. The preview says plainly which columns were left out and which rows were masked.
4. **Columns** (`records_ledger_import.Layout`): the date, the description (it becomes "Who or what it was"), and
   either one amount column with a minus sign or separate Money in and Money out columns; the date order
   (DD/MM/YYYY, MM/DD/YYYY or YYYY-MM-DD) and what the minus sign means (money out, or money in as some card files
   do). The guess comes from the headings, then the cells; the date order is the only one every date fits, else the
   household's country, and the page says when every date could be read either way. Dates with the month in words
   (3 Nov 2026) or the year first read the same in any order; "24.00 DR", "(24.00)", "$1,234.50" and "24,50" are
   understood. A balance column is never brought in. A currency column that names another currency refuses that
   row: nothing is converted.
5. **Remembered per account** in Money's own table `bank_layouts` (module migration 0002, no core migration),
   declared to the core as the ledger's optional `layouts` (checked at load: fixed columns, Only on this computer,
   no helper suggestions, one per account). Only column headings and the two choices are kept, never a row. A later
   file whose headings include all the remembered ones uses them; otherwise the page guesses again and says so.
6. **Preview** (the dry run): each row with its day, description, Money in or Money out, amount and a place to type
   a category (optional, offered from the household's own category words, checked against the list). The rows the
   household would bring in are run through the real create path and rolled back first (`check_create`), as 0137
   does. **Likely repeats** start unticked: the same account, day, direction and amount as a recorded transaction
   with a similar description (the same words, one inside the other, half the words shared, or nearly the same
   letters), or as a recorded move between accounts. Each recorded entry matches one row at most, so a second real
   bus fare on the same day is not taken for the first. Two such rows within one file are only noted; both stay
   ticked. Rows before the starting date start unticked and say they would not count. Rows that can't be read, dated
   after today or in another currency say why and can't be ticked.
7. **Bring in**: ticked rows are added in one database transaction through the ordinary create path (each with
   its own history, actor `import:bank-file`, never the file's name), the layout is remembered in the same
   transaction, and one history line (`bank_file`) lists the ids. A page pressed twice adds once (its one-use
   operation number). If the household's records changed since the preview (a repeat appeared or went), the page
   checks again instead. **Undo** removes exactly those transactions (each restorable from history), and is refused
   if any was changed since.
8. **Limits**: 2 MB and 5,000 rows, each refused with what to do ("download a shorter period from your bank").
9. **Tests and examples**: three invented layouts in `tests/bank_files/` (AU signed amount DD/MM with a card number,
   a code and an account number column; US separate debit and credit MM/DD with a routing number column; UK signed
   amount with a balance column) and an overlapping later AU download; never a real statement. The browser check
   uploads a two-row file into the Smiths' Everyday account, checks the masking words, brings it in and undoes it.

## Later stages
- OFX and QIF files: separately tested parsers with external-entity and network refusal and version limits.
- Merchant rules that suggest a category from the description, shown for the household to accept.
- Moves between two of the household's accounts matched automatically from both files (today a row that is a move
  is either unticked as a likely repeat of a recorded move, or brought in as money in or out).
- Then, as 0147 lists: splits, budgets, Bills links and refund links.

## Why we chose it
- It is Lane B's plan item 4 with the privacy boundary NOTES.md asks for: screened before any preview, nothing of
  the file kept, a refused file adds nothing.
- Reusing 0137's shape (preview, one transaction, one history line, one Undo, a one-use number, a fingerprint of
  what was checked) means the household meets the same steps it already knows from Bring in earlier entries.
- Masking to the last 4 digits, instead of refusing the file, lets a normal bank file through: banks print card
  numbers in descriptions, and the household should not have to edit the file first.
- A per-account layout by heading survives a bank reordering its columns and asks nothing the next time.

## What else we considered
- **Refusing a file that holds a card number** (as Import from a spreadsheet does, 0080): safe but unhelpful, since
  many bank files carry one in every card purchase.
- **Carrying the raw file text between steps** (as 0137): the file would go back to the browser with its account
  numbers. The screened sheet goes instead.
- **Keeping a bank's own transaction ID to spot repeats exactly** (Lane B's preference when a tested format has
  one): most CSV exports have none; a later stage can add it for named bank profiles.
- **A select of 120 categories on every row**: a page of 5,000 rows would carry 600,000 options. One shared
  type-ahead list (a datalist) is used instead; typing a category's words works without it.
- **Requiring a fresh Check after every tick**: safer against a stale count but tiresome; the ticks and categories
  are read as they are when Bring in is pressed, and the fingerprint covers the file, the columns and the repeats.

## What this costs us (the downsides)
- Masking is a pattern match: an account number written in an unusual way could still get through, and a harmless
  long reference or phone number is cut to its last 4 digits.
- Similar descriptions are a guess; a repeat with a very different description is missed, and two different shops
  with similar words on the same day and amount start unticked. The household sees and decides every row.
- The Bring in button names no count, because the count changes as boxes are ticked without a script.
- A 5,000-row preview is a long page.
- The ledger declaration has one more optional key and table for module authors to read.
- Bank files that put the preamble (account details) above the heading row are read with that preamble as
  headings; the household sees odd column names and chooses again.

## How hard it is to undo
Easy: remove `web/ledger_import.py`, its template and blueprint line, `core/records_ledger_import.py`,
`fraud_guard.mask_for_import`, the `layouts` key in `modules.py`, `records_ledger.py` and Money's `tables.toml`, and
the bank-file paths in `UploadRequest`. Money's `bank_layouts` table holds only headings and can be dropped by a
later migration. Transactions already brought in are ordinary transactions and stay.

## We should revisit this if
- A household's bank file is masked wrongly or a number gets through: tighten `mask_for_import` with that shape.
- Repeats are often wrong in either direction: add bank profiles with a transaction ID.
- Households bring in from two accounts that move money between them every month: build the move matching.
