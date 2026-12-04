# 0161. Linked money back: a refund linked by a person to the purchase it came back for

- **Status:** Accepted
- **Date:** 2026-12-04
- **Decided by:** Claude (technical decision delegated by User 1); the household words are Lane B's
- **Builds on:** 0121 and 0123 (Show is a pressed button), 0133 (Stock money back), 0140 (sharing choices), 0147
  (Money stage 1), 0150 (bank files), 0154 (Money plans); Lane B's plan `workbench/drafts/money_refunds/`
  (CONTRACT.md, FLOW.md, NOTES.md and the 18 checks in ACCEPTANCE.md, batch 26 item 151) and the batch 25 item 138
  re-walk (`workbench/reports/2026-11-28-money-stage1-rewalk.md`)

## In plain words
On a Money in's page there is now **Link this money back to a purchase**. After **Show** you choose the earlier
Money out the refund was for and, if you recorded the same money back in Household stock, that record too. You
review it (amounts again only after Show) and press **Link money back**. Nothing is ever linked for you, and a
helper can't do it. The month page then says "Of Money in, 20.00 AUD is linked money back from earlier purchases",
in the month the money came back, and what each is linked to. The purchase keeps its own month and amount, and a
plan's **Left** and carry never change; a separate line beside the plan says what came back. If refunds add up to
more than was paid, you answer **Yes, this is more than was paid** yourself. **Undo link** removes the link and
nothing else. The list of links stays on this computer until you choose to share it.

## What we chose
1. **A private links table in Money's own migration 0004** (`money__money_back`, no core migration), declared to
   the core as the ledger's optional `money_back` and checked at load: `money_in` and `money_out` (required links to
   transactions, `on_delete = "restrict"`), optional `stock_refund` (a link into Stock, an optional module for Money
   per 0115, also restrict) and `more_than_paid` (the person's own yes, private). The table must say `private =
   true`, `travels = "never"` and `suggestions = false`, or Money does not load. Only permanent record IDs are kept:
   never an amount, day, payee, category or Stock item name. Two hand-added partial unique indexes allow one live
   link per Money in and per Stock record, so even two saves at once can't double up.
2. **Checks on every save, correction and restore** (`core/records_ledger_money_back.py`, called from the record
   service): both transactions still saved, a Money in and a different Money out, the same currency (different
   accounts are fine; nothing is converted: "These records use different currencies. Choose a Money out in AUD or
   leave this Money in unlinked."), one link per Money in, and, when the money back linked to one purchase would
   pass it, the person's yes on that link. Stock's own over-paid tick (0133) never answers it. A Stock record must
   be saved, on a Stock in that still has a price, in the same currency and the **same amount** as the Money in, and
   in no other live link ("These amounts do not match. Check both records or leave the Stock money back unlinked.").
3. **Corrections hold together.** A linked transaction can't change direction or move to another currency, a
   Money in can't stop matching its Stock record, and an amount change that would put the linked money back above
   its purchase without an earlier yes is refused ("This purchase changed. Review its money-back link first." /
   "The amount or day changed. Review this money-back link."). A linked Stock record can't change amount. Deleting a
   linked Money in, Money out or Stock record is refused with "Undo the money-back link first. The linked records
   will stay as they are." A bank file whose rows are linked can't be undone until the link is ("This bank file
   includes Money in linked to a purchase. Undo that link first, then undo this bank file."). A restored transaction
   never brings a link back; a link restored from history is checked again against the records as they are now.
4. **Totals.** Every total is worked out from the records each time. A link only counts when it is live and still
   fits its rules (so a broken link from an old backup is left out of every total, not guessed at). Money out
   recorded, the 0154 plan's Left and its carry stay gross, exactly as before. **Linked money back** is a named part
   of Money in in the month it was **received**: "Of Money in, X is linked money back from (earlier) purchases. Other
   Money in: Y.", each linked entry with the day and category of the Money out it is linked to, then "Money out after
   linked money back received this month: Z", or, below zero, "More linked money back came in than Money out was
   recorded this month" with both figures. On the plan page, after Show, a plan whose categories cover the original
   Money out gets "Linked money back received this month for Groceries: 20.00 AUD." and "After linked money back
   received this month: 30.00 AUD.", saying when it is for an earlier month's purchase and that Left and carry do
   not change. The plan scope comes from the purchase's stable category key, never its words or the refund's own
   category.
5. **The pages** (`web/ledger_money_back.py`, one template): a Money in's page has **Link this money back to a
   purchase**, a Money out's page **Money back for this purchase**, the same whether or not a link exists. The page
   `/ledger/<module>/money-back/<id>` starts "Private. Show amounts to see transaction details."; Show (a POST with
   the page token, `no-store`; `?show=1` does nothing) opens the link, or the picker "Which Money out was this money
   back for?" (same-currency Money out in any account and month, newest first, with a search box that is posted,
   never put in the address, and the optional "Does this also have a Stock money back record?"). **Review the link**
   starts closed even after the picker and has its own Show, then Lane B's words, the original, earlier linked and
   proposed totals, the over-original question when needed, **Link money back**, **Cancel** and **Change Money
   out**. Saving says "Linked this Money in to the earlier Money out. No transaction was added or changed." **Undo
   link** asks "Remove this link? Both Money transactions will stay as they are." (with "The Stock money back
   record will stay too." when there is one); one press removes it: "Link removed. Both Money entries are still
   here." Every form is a plain POST that works with the keyboard and without scripts; each step's form lands on its
   own part of the page (a fragment on a focusable heading or notice), so the notice is where the keyboard is.
6. **Privacy and sharing.** Being a private table, the links are never on Home, a sheet, the spreadsheet export or
   a helper read, and their list shows rows only after a pressed Show. Money's helper grant (0158) never reaches
   them. The list starts **Only on this computer** and has its own choice on the sharing page (0140); no change-log
   line is written until the household chooses. Printed Money pages carry nothing about links before Show.
7. **Example:** the Smiths have one invented refund: 6.80 AUD back on the credit card, linked to the grocery Money
   out of 148.60 from four days earlier, with no Stock record.
8. **Batch 25 item 138's sentence** on the month page is now accurate: before Show it says linked money back is
   private and never taken off Money out; after Show it names the linked part, or says none is linked.

## Why we chose it
- It is Lane B's plan with its exact words: a link is a person's statement about two records they already made,
  so it adds no money, moves nothing and never rewrites the purchase month.
- Keeping gross Money out, Left and carry unchanged means no earlier month or plan can look cheaper because of a
  later refund, and a correction or Undo can never leave a stale number behind.
- IDs only, plus restrict on every endpoint, makes a dangling or renamed link impossible by construction; the
  partial unique indexes make "one link per Money in" true even under a double press.
- A private table reuses the program's existing promises (no helper, no export, rows only after Show) instead of a
  new set of rules.

## What else we considered
- **Taking linked money back off Money out or the plan's Left:** shorter, but it hides the refund and changes old
  months; 0154 and Lane B both keep gross. It needs its own household decision.
- **Matching refunds automatically** by amount, payee or day, or offering it on bank-file Review: a guess would be
  saved after one tap; Lane B asks for a person's choice every time.
- **Copying the amounts into the link:** they would drift from the corrected records.
- **One Money in across several purchases or Stock records:** needs a split feature first; the picker does not
  pretend, and says to leave it unlinked if none fits.
- **A combined "create and link" form:** Lane B's first version links only existing records.

## What this costs us (the downsides)
- One more table, migration, optional ledger key and set of checks for module authors to learn.
- Review has two Shows (the picker's and Review's own), as Lane B asks; it is a few more presses.
- A correction to a linked entry can be refused until the person undoes the link, which is stricter than other
  Money records.
- A Money in covering several purchases can't be linked yet.
- If the household later shares the link list but keeps Money transactions here, a member computer would receive
  link rows naming record IDs it does not have. Money does not travel by default; when member computers arrive, the
  link must be withheld unless both transactions (and any Stock record) travel there, as Lane B's contract says.
- The generic list of links (`/t/money__money_back`) says how many links there are before Show, like every private
  list; Money's own pages say nothing about links before Show.

## How hard it is to undo
Easy. Remove `core/records_ledger_money_back.py`, `web/ledger_money_back.py`, its template and blueprint line, the
`money_back` key and check in `modules.py`, the role in `records_ledger.py`, the three hooks in `records.py`
(delete, restore, Stock correction), the bank-file Undo line, the month and plan lines, the record-page button, the
Smith refund, and add a Money migration that drops `money__money_back`. No transaction or Stock record changes.

## We should revisit this if
- Households want a linked refund to reduce a category's Money out or a plan's Left: decide net spending then, with
  its own migration tests.
- People often have one bank credit covering several purchases or Stock lines: build splitting first.
- Member computers arrive (sync stage 2): add the "both ends travel" rule before any link leaves this computer.
- Households ask for refunds to be suggested from bank-file rows: still never linked without Review.
