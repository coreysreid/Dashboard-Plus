# 0172. A year in Money: the yearly view and a temporary list for tax time, with no export yet

- **Status:** Accepted (the view and the list). The private export waits for User 1's five answers below.
- **Date:** 2026-12-09
- **Decided by:** Claude (technical shape, delegated by User 1); User 1 still to answer the export questions
- **Builds on:** 0121 and 0123 (Show is a pressed button), 0140 (sharing choices), 0141 (no fraud-grade details),
  0147 (Money stage 1), 0154 (Money plans), 0159 and 0167 (Money print), 0161 (linked money back); Lane B's plan
  `workbench/drafts/money_year/` (batch 26 item 153: `YEAR.md`, `ACCEPTANCE.md`, `NOTES.md`; batch 27 item 160:
  `EXPORT_DECISION.md`). Also rewords one Vision non-goal (gap 6 of the 1 December 2026 intent review).

## In plain words
**Money → A year in Money** adds up what the household recorded over a calendar year, a 12-month year starting in
a month they choose, or their own first and last day, in one currency at a time. Before **Show amounts** it says
only how many entries there are. After Show it lists Money out and Money in by group and category, each month's
figures, the moves between accounts it left out, and anything unsorted or needing a check. The household can then
tick categories to look through together for tax time and take single entries off that list. The list is not
saved anywhere and never calls anything deductible. There is no download yet.

## What we chose
1. **The period.** Three choices on one plain GET form: **Calendar year** (1 January to 31 December), **A year
   starting in the month you choose** (the first of that month for 12 months; April 2027 runs to 31 March 2028) and
   **Choose my own dates** (both days included, typed in the household's date order and read by `dates.parse`). The
   month has **no country default**: Lane B's plan says the program does not name or infer a country's legal tax
   year, so the page says "Dashboard Plus does not decide which year counts for tax" and the household picks. The
   choice lives in the address, so a household can bookmark it; nothing is remembered in Settings yet. A last day
   before the first day is refused in plain words and nothing is shown.
2. **The arithmetic** (`core/records_ledger_year.py`), always from live records: accepted, undeleted transactions
   dated in the period, in accounts of the chosen currency. Money out and Money in are added by direction and never
   netted; a correction, delete, restore, late bank-file row or category change is picked up the next time the page
   opens, with no stored yearly figure. Each entry goes in exactly one row: its group and category in the starter
   order; **Not sorted yet** when blank; **Category needs review** when the key is unknown (its amount still counted);
   **Outside the usual Money out groups; check its category** (or the Money in words) when a category belongs to
   the other direction's groups. A renamed category shows its current name; a put-away one says "Put away for new
   entries". Entries before an account's starting date are counted once and named: "Before an account's starting
   date: listed here, not counted in that balance." A **By month** table adds up to the same totals. One plain line
   repeats the figures, in Lane B's words ("200.00 AUD Groceries; ... 260.00 AUD Money out recorded. 20.00 AUD Money in
   recorded. 1 move left out.").
3. **Currencies** are never added or converted: one currency per view, the others offered in the period form.
4. **Moves** between the household's accounts are said only as "Moves between your accounts left out: N", after
   Show, with no amount.
5. **Money back (0161)** stays Money in. After Show the page says how much of Money in was linked to a purchase and
   that Money out recorded stays the same. Monthly plan Left and carry figures are not used or summed.
6. **Privacy.** Before Show the response has the period, the currency and one count ("5 entries recorded in this
   period."), with no amount, category, payee, move or tax time choice; `?show=1` does nothing. Show, Review, Remove
   and Clear are pressed POSTs with the page token, answered `no-store`. **Print** follows the existing Money rule
   (0159, 0167): paper carries what is on screen, so a closed page prints only the count and a shown page prints its
   figures, while the site header, forms, Show, Hide and Remove buttons are hidden. Home and the lists only link to
   the page; no figure appears on Home, My views, sheets, the spreadsheet export or helper reads.
7. **"For tax time"** is a collection tool, after Show only, in Lane B's exact words: **"Choose categories to look
   through for tax time"**, **"Choose the categories you want to review. This does not decide what you can claim or
   report. Check each entry and ask your accountant if you need advice."**, **Review chosen entries**, **"Remove this
   entry from this list"**, **"Entries outside these choices are not in this list."** and **"Group and category
   subtotals are review aids, not tax figures."** Money out and Money in are ticked separately; Not sorted yet is
   its own box; nothing is pre-ticked; Category needs review cannot be chosen. A typed choice that is not on offer is
   ignored. The chosen entries are listed in date order with direction, category, who or what and amount, with a
   subtotal such as "60.00 AUD of entries chosen to review". Removing an entry changes only this list. The list lives
   only in the page's own form fields: nothing is written to the database, so leaving or hiding the page clears it,
   and **Clear this list** empties it at once. A short mark of the period's entries travels with the list; if
   anything changed since, the page says "These Money entries changed since you made this list. Check it again."
   and lists the live entries. The words Deductible, Tax owed, Refund expected and Claim total never appear.
8. **No export.** The page links to no download. Lane B's one-time private ZIP needs User 1's answers first (below).
9. **Links:** Home's Money card, the Money lists, Accounts and balances and the month page link to the page. Money
   switched off gives no link and a 404.
10. **Vision wording (gap 6).** `docs/VISION.md`'s two non-goals "Mobile apps" and "Real-time sync across devices"
    become one: this release runs on one computer and listens on it only; other computers and phone apps joining as
    members are the accepted direction (0089, 0100, roadmap M3 and M3b), built in stages behind a security review
    and the household's sharing choices; opening the program to the home network by a setting is not part of it.

## Open questions for User 1 (the private export, from `EXPORT_DECISION.md`)
1. **Format:** is a one-time ZIP of ordinary CSV files with a plain-text read-me the right first handoff?
2. **Contents:** should Money in, moves, unsorted entries, payees, tags and account labels be separate
   off-by-default choices, or some left out entirely? Lane B recommends chosen Money out rows only at first.
3. **Where it goes:** is the browser's Downloads or Save As place acceptable for an unencrypted private copy, with a
   shared-computer warning? The app cannot choose or take back that copy.
4. **Period and completeness:** offer calendar year and own dates without naming a legal tax year (this view now
   also offers a year from a chosen month)? Should a partial-history warning block the download or ask for an
   acknowledgement?
5. **Linked returns:** keep 0161's linked money back out of the first export except as separately chosen ordinary
   Money in, with gross Money out unchanged?
Lane B also asks for a formula guard stronger than the generic export's (leading spaces and line breaks) and a
0141 screen of every exported text cell before any free-text column is offered.

## Why we chose it
- It is Lane B's plan for the view, item by item, and adds nothing the plan leaves for later.
- Recomputing from live rows means a correction can never leave a stale yearly figure.
- Keeping the tax time list in the page itself makes "temporary, local, private and clearable" true by
  construction: there is nothing to save, share, Undo or leak in a backup.
- No country default avoids the program implying which year is a tax year.

## What else we considered
- **A default start month by country** (July in Australia, April in the UK): quicker, but it would name a tax year,
  which the plan rules out; the UK's 6 April start is not a month start anyway, so own dates serve it better.
- **Remembering the chosen month in Settings:** handy, but it is one more stored preference; left for later.
- **Saving the tax time list:** reusable next year, but it needs a private table, migration, Undo and a sharing
  choice (NOTES.md item 2). Not in the first version.
- **Keeping amounts open while moving between periods** (as the month page does): a changed period starts closed,
  which the plan prefers.
- **A chart:** the month page has bars; the year keeps to equal tables and one plain line for now.

## What this costs us (the downsides)
- The tax time list is lost when the page is left; a household must tick again next time.
- After changing the period, the household presses Show again.
- A member computer with only part of the history cannot exist yet (Money is Only on this computer, 0147); when
  Money can travel, this page must say "This computer has only part of the Money history" before any total.
- The "changed since" check is a mark of the entries, not a lock: the list always shows the live entries.
- No download, so a household still copies figures by hand or prints the shown page.

## How hard it is to undo
Easy: remove `core/records_ledger_year.py`, `web/ledger_year.py`, `templates/ledger_year.html`, its blueprint line,
the four links and the browser check. Nothing is stored. The Vision wording can be put back from history.

## We should revisit this if
- Households ask to keep the tax time list, or to remember their year's start month.
- User 1 answers the export questions: build the one-time private file then, against ACCEPTANCE.md checks 11 to 15
  and 18.
- Money starts to travel to member computers.
- Households find "Outside the usual Money in groups; check its category" wrong for money back typed with the
  purchase's category (the Smith example's linked refund shows it): Lane B's plan asks for the symmetric rule, so it
  is followed here, but a refund-shaped Money in could be named as money back instead.
