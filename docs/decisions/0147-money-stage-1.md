# 0147. Money, stage 1: accounts, transactions, moves between accounts and a month summary

- **Status:** Accepted
- **Date:** 2026-11-28
- **Decided by:** User 1 (Finance is the next big piece, 2026-11-28); Claude (the technical shape, delegated)
- **Builds on:** 0100 (permanent IDs and what travels), 0121 and 0123 (Show is a pressed button), 0124 (bars),
  0128 (prices, the household currency), 0133 (money back), 0140 (sharing choices), 0141 (no fraud-grade details);
  Lane B's plans `workbench/drafts/finance/` (batch 24 item 130), `workbench/drafts/finance_categories/` (item 131)
  and `workbench/drafts/roadmap_next/PLAN.md` row 7

## In plain words
There is now a **Money** module. It is off until a household switches it on in Settings. You add your own
accounts (everyday, savings, credit card, cash, loan or other) with a starting balance and its date, the currency
and, if you like, only the last 4 digits. You record money in or out of an account, say what it was for from 120
starter categories in your country's words, and add any tags you like. **Move money between my accounts** saves
one move that changes both balances and is never counted as spending or income. **Accounts and balances**, each
account's entries newest first with the balance after each, and **Money in and out this month** show amounts only
after you press **Show**. It never connects to a bank, and every Money list stays on this computer until you
choose to share it. Bringing in a bank's spreadsheet file is the next stage.

## What User 1 asked
"How's the finance module looking? There are tonnes of features that could be added to finance and 1000's of
possible tags or labels for transaction tracking etc." On 2026-11-28 User 1 chose Finance as the next big piece.
This is its first stage, kept small and finished: one honest ledger before imports, budgets or automation.

## What we chose
1. **A module named `money`** (household word "Money"), five tables, migration 0001: **Accounts** (name, kind,
   last 4 digits with `guard = "last_digits"`, currency, starting balance, starting date, open or closed, private
   notes), **Transactions** (day, account, Money in or Money out, amount, who or what it was, category, tags,
   private notes), **Moves between accounts** (day, from, to, amount, private notes), **Your category changes**
   (a starter key, the household's own name, put away) and **Tags** (a name). Amounts are the existing `money`
   type: whole cents, always positive, with the direction saying which way; a blank amount is refused, never zero.
2. **A generic `ledger` declaration** on the transactions table (DESIGN.md 5.16) names the other four tables and
   which kinds of account read a minus balance as owed. The core checks the fixed column names, that every amount
   is private and that all five tables say `travels = "never"` and `suggestions = false`; a ledger that could
   travel, take helper suggestions or show an amount does not load. `core/records_ledger.py` works out balances, entries
   and a month; the record service calls its checks on every save (`records._check_ledger`), so the forms, the
   example loader and any later path all meet the same rules.
3. **Balances.** Starting balance (blank is 0.00) plus money in, minus money out, plus or minus moves, counting
   accepted, undeleted entries dated on or after the starting date. An earlier entry is listed with "Before the
   starting date, not counted". A credit card or loan below zero reads "250.00 AUD owed". Every page says the
   balance is worked out from what was recorded and should be checked against the household's own statement.
4. **Moves between accounts** are one paired record: one save, one row, both balances change, nothing to fall out
   of step. They are never in the month's money in or out, which is read from transactions only; the month says
   how many moves it left out. Both accounts must be different and in the same currency (stage 1); a closed
   account takes no new transaction or move, though old ones can be corrected.
5. **Currency** is each account's own three-letter code, from Settings' household currency when left blank
   (0128), refused if none is known, and fixed once money is recorded in the account. Nothing is converted; the
   month shows one currency at a time with the others offered beside it.
6. **Starter categories**: Lane B's 15 groups and 120 categories are copied unchanged into `modules/money/`
   (`groups.csv`, `categories.csv`) and checked when the module loads (unique keys, a known group, a name for each
   region). A transaction stores the stable key. The words follow the household's country: Australia, United
   States or United Kingdom; any other country reads the UK words. **Money categories** lets the household give
   one its own name or put it away: only those changes are stored, by key, and the key can never change, so every
   past transaction keeps its category. A put-away category is not offered for a new transaction. Blank is
   **Not sorted yet**, counted and said on the month page. Adding brand-new categories is left for later.
7. **Tags** are typed freely in one box, separated by commas; the form offers the tags used before while typing
   (a small addition to `form-helpers.js`; without a script the box still works). A name is matched to an
   existing tag whatever its case, otherwise a new tag is made in the same save. At most 10 on a transaction and
   40 letters each, so a pasted statement line cannot make hundreds; a tag's name goes through the card guard.
   Renaming a tag on the Tags list keeps it on every transaction.
8. **The pages** (`web/ledger_pages.py`): `/ledger/money` (accounts and balances), `/ledger/money/account/<id>`
   (newest first, Money in, Money out and Balance after), `/ledger/money/month` (money in and out by group and
   category, with 0124's server-drawn labelled bars from `charts.bar_chart` and an equal table) and
   `/ledger/money/categories`. Adding and changing use the ordinary forms, so history, delete and restore, the
   private-detail Show on a saved amount and the never-echoed refusal all come for free; the category field is a
   picker grouped by the household's group words. Adding from an account's page comes back to it. Home's Money
   card links Accounts and balances and Money in and out this month.
9. **Privacy and sharing.** Amounts, starting balances, who or what it was, last 4 digits and notes are private
   (`sensitive`): off lists, sheets, the export and helper reads, and on the Money pages only after a pressed Show
   (a POST with the page token, `no-store`, `?show=1` does nothing). Every Money list starts **Only on this
   computer** (`travels = "never"` on each table, 0140), so no change-log line is written until the household
   chooses and confirms sharing; each private column says `travels = "never"` so it stays choosable, not fixed.
   Records still get permanent IDs, like every other module. Helpers cannot add anything (`suggestions = false`);
   a household that ticks Money for a helper lets it read only non-private details. Decision 0141 holds:
   no full card or account number, PIN or login anywhere, and the labels never ask for one.
10. **Switched on only when chosen**: a new `starts_on = false` in module.toml leaves Money off in every household
    that already exists and unticked in the first-run wizard, so finance never appears on Home uninvited.
11. **Example**: the Smith household (Australia) has four accounts in AUD, 27 transactions over about two months,
    four moves (two to Savings, a card payment, cash out), two tags and one transaction not sorted yet. Every
    amount, payee and last 4 digits is invented.

## Later stages, following Lane B's plan
- **Next: bringing in a bank's spreadsheet file (CSV)**, read in memory only, screened for forbidden details before
  any preview, mapped to an existing account with its date order and signs checked, every row previewed with
  possible repeats, added at once with one Undo, never keeping the file.
- Then splitting one transaction across categories, monthly budgets (a chosen meaning for refunds and unsorted
  rows), links from a payment to a Bills reminder (one-to-one, never a second payment or reminder) and a refund
  linked to the payment it came back for. Later still: more bank layouts, OFX and QIF files, moves between
  currencies with both amounts typed, household merchant suggestions for Review, printing and exporting money with
  a separate choice. None of these is in stage 1.

## Why we chose it
- It is the smallest ledger a household can trust: balances that can be checked against a statement, moves that
  cannot double count, and categories whose keys never shift under past records.
- One paired record for a move makes "both sides or neither" true by construction instead of by careful code.
- Reusing the ordinary forms and the `money` type keeps history, Undo-by-restore, privacy and the card guard the
  same as everywhere else; a generic declaration keeps the core free of a hand-written Money module.
- Starting off, private and local matches what the plan and User 1's consent rule ask for financial history.

## What else we considered
- **Two linked transaction rows for a move** (one leg each): closer to a bank statement, but every save, delete and
  restore must then keep two rows in step. Left for when bank imports need to match one leg.
- **Signed amounts** (minus for money out): shorter, but the plan asks for a clear direction, and a typed minus is
  easy to miss. Kept positive with Money in or Money out.
- **All 120 categories as rows in the database**: simple links, but 120 records per household that are not the
  household's, and a data update would need a migration. Only the household's changes are stored.
- **A `choice` column with 120 fixed choices**: no regional words and no household names.
- **Showing amounts without Show**: quicker, but on a shared screen a balance is exactly what should not be
  visible by default (0121, 0128).

## What this costs us (the downsides)
- Every Money page needs a press of Show to see amounts, and moving to another month or account hides them again
  (the month page keeps them while moving between months).
- Amounts are left out of the spreadsheet export, like every private detail; a household cannot yet take its
  ledger to another program. A separate, explicit export choice is needed.
- A move between two currencies cannot be recorded as a move yet; it has to be money out and money in.
- New categories cannot be added; Lane B's "Other" leaf in each group stands in.
- The datalist type-ahead differs a little between browsers; the typed names always work.
- `starts_on` is a new module.toml setting and one more thing for module authors to read.
- One more generic declaration (`ledger`) with fixed column names, checked at load.

## How hard it is to undo
Easy while households have little money history: switch Money off (records are kept), or remove `modules/money/`,
`core/records_ledger.py`, `web/ledger_pages.py`, the four `ledger_*.html` templates, the `ledger` checks in `modules.py`,
the two record-service calls, the display and form hooks for category and tags, and `starts_on`. The money tables
are the module's own; nothing else links to them.

## We should revisit this if
- Households want to see balances at a glance more than they want them hidden: a per-household "show amounts"
  choice is one setting.
- Bank imports need one leg of a move to match a bank line: split moves into two linked rows then.
- People ask for their own categories, or for a category per household member.
- Sync stage 2 arrives: a member computer must say its Money totals are partial unless the whole ledger is shared.
