# Money stage 1: AU and UK household re-walk

Checked 28 November 2026 against `origin/main` at `10faaed2` (decision 0147). All amounts, names and accounts below are invented. This is a household walk of stage 1, not a bank reconciliation.

## Findings, worst first

1. **A refund-like payment reads as ordinary Money in.** In each household, 28 grocery payments of 10.00 and 20.00 back from Example Grocer show as Money out 280.00 and Money in 20.00. The amount is not silently netted, which is honest, but the month page does not say that a return is currently treated as Money in and cannot be linked to the original purchase. A household reading the two category tables may mistake the 20.00 for income or assume Groceries was 260.00. Add under the month totals: **“Money back from a purchase appears under Money in for now. It is not taken off Money out or linked to the purchase.”** Later, a reviewed refund link should carry the original transaction ID and show gross out, money back and net separately. Decision 0147 already leaves linked refunds for a later stage; this is a stage 1 wording request, not an arithmetic error.

No wrong balance, transfer counted as spending, full-number invitation, 320px overflow or keyboard Show failure was observed in this walk. The common header says **“On this computer only”** on the narrow pages; the amount remains hidden until Show.

## What I walked

| Household | Starting balances | November entries | Expected and observed result |
|---|---|---|---|
| Invented AU, AUD | Everyday 1,000.00; Savings 200.00 | 28 × 10.00 out, 20.00 back in, one 100.00 move to Savings | Everyday 640.00; Savings 300.00; month out 280.00, in 20.00, one move excluded |
| Invented UK, GBP | Everyday 1,000.00; Savings 200.00 | Same invented pattern | Everyday 640.00; Savings 300.00; month out 280.00, in 20.00, one move excluded |

For both separate temporary data folders I created accounts and the 30 November records through the record service, renamed a starter category without changing its key, put away another category, and added the Food tag to repeated entries. The tag reused one row. Accounts, account history, month, categories and add forms all answered 200. The account form explicitly warns against typing a full card or account number, PIN or login; its only number field asks for the last four digits. The month page showed the move count separately and did not count it as spending. The form labels use positive amounts plus **Money in or out**, avoiding a hidden sign convention. The AU and UK category vocabulary is sourced from the shipped regional CSV; the test's custom category name deliberately overrides those words.

At 320px in Chromium, seven Money routes per household returned 200 with document width 320px: Accounts, one account, month, categories and the three add forms. The form controls and Show button were visible to the browser. Focusing **Show amounts** and pressing Enter revealed 24.50 in the correct currency for both households. The targeted browser run used the checked-in app and server with temporary data. The full browser suite was also attempted but stopped before its Money portion at a setup-page 404 reported as a console error; that failure is outside this walk and warrants a separate rerun.

## Limits and next check

I checked the ledger's visible totals against explicit arithmetic, not against an actual bank file. The 28 grocery entries are deliberately repetitive so a wrong count or a counted transfer would stand out. The dedicated tags picker, screen reader narration and long histories beyond this month need a later hands-on pass. The proposed refund wording is based on the shipped stage 1 behavior and decision 0147, checked 28 November 2026; it makes no external financial claim.
