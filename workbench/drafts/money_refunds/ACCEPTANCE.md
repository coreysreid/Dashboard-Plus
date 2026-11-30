# Refund links: acceptance checks

Batch 26 item 151, planned 30 November 2026. These are proposed checks, not
shipped behavior. Use invented Money and Stock records only. Each amount uses
whole minor units and one explicit currency; verify visible words before and
after pressed Show as well as the saved association.

| # | Invented setup and action | Expected result |
|---|---|---|
| 1 | Record 210.00 AUD Money out in May and 20.00 AUD Money in in June. Choose **Money back for an earlier Money out?** and select the May entry. | Review names both dated entries and their amounts after Show; one link is saved only after a person confirms. Neither ledger entry, date or account balance changes. |
| 2 | Open May and June month summaries and the May plan. | May gross Money out remains 210.00 AUD and its plan's Left remains based on gross. June shows 20.00 AUD Money in with 20.00 AUD identified as linked back. A separate across-time purchase line may say 190.00 AUD after linked back; no month silently rewrites May. |
| 3 | Add another 30.00 AUD Money in linked to the same May purchase. | Two partial links coexist; linked-back total is 50.00 AUD, and the purchase's after-back figure is 160.00 AUD. Neither Money in is counted twice as ordinary income and linked back. |
| 4 | Try to link one Money in to two purchases, or link it to itself. | Refuse without saving; the original entries and any earlier link remain. |
| 5 | Try a Money in and Money out with different currencies or an amount in a different account of the same currency. | Different currencies are refused with a currency-specific explanation; different accounts of the same currency are allowed after review. No conversion is guessed. |
| 6 | Offer a refund total greater than the original paid amount. | After Show, show original, previously linked and proposed totals; require a separate explicit **Yes, this is more than was paid** choice. Stock's independent over-paid tick cannot answer it. Never silently clamp or create a negative purchase. |
| 7 | Choose an earlier Money out with a different category or a category later renamed/put away. | Review shows the original accepted category at linking time; later pages resolve its stable key and do not rebind by label. A mismatch asks the person to check, not a helper to guess. |
| 8 | Link an existing private Stock money-back record to a priced Stock-in event and to the same Money in. | Review shows the optional Stock record after its own Show gate. Saving adds no new Stock refund, movement, Money entry or account transfer. The three records keep their own histories. |
| 9 | Try reusing that Stock refund for another Money in, a Stock refund of another currency, or a Stock refund whose priced movement has gone. | Refuse the optional association or return it to Review; no duplicate financial or Stock event is made. |
| 10 | Save a link, then **Undo link** immediately. | Only the association is removed. Both Money entries and any Stock money-back record remain; the month and plan views recompute from the now-unlinked entries. |
| 11 | Enter an ordinary Money in, link it afterward, then try to delete or Undo that entry. | Refuse while linked, point to **Undo link** first, then allow the existing Money-in deletion or Undo. A link-only Undo never deletes a transaction. No combined create-and-link action is offered in this version. |
| 12 | Correct the amount, date, category or currency of either linked Money entry; try to delete and restore one endpoint. | Revalidate before saving a correction; refuse one that breaks currency or cumulative confirmation until the link is fixed or the new over-original choice is made. Recompute affected months for a valid correction. Refuse deletion while linked; after unlink and deletion, a later restore never silently reattaches to a same-name/new-ID entry. |
| 13 | Correct, delete, restore or Undo the Stock money-back record. | A correction must preserve amount/currency equality or first unlink Stock from the Money link. Refuse deletion/Undo while linked. Neither Money entry changes, and a restored Stock record never invents another refund. |
| 14 | Import the same Money in again through the bank-file preview or a helper suggestion. | Existing repeat checks still run; neither path creates or guesses a refund link. A later reviewed import can be linked only by a person. |
| 15 | Try a card repayment, transfer, ordinary gift or income entry as a refund candidate. | The flow asks, never assumes. A transfer remains a move outside spending; no account balance is changed by a link. |
| 16 | Open Home, Needs attention, list, the Money-out picker and its raw HTML, print, export, helper read and a paired member before Show or before consent. | No link count, candidate label, account, category, linked amount, payee, Stock record or inferred private subject leaks through HTML, search, aggregate, title, error, URL or notification. The link stays local with Money and private Stock data until explicit sharing rules exist. |
| 17 | Use keyboard only, scripts off and a 320px screen to pick, Review, Save and Undo. | Both entries and the optional Stock association are readable in date order; focus lands on the confirmation/undo notice, and no horizontal document scroll hides a refusal or amount. |
| 18 | Restore a backup containing an invalid link after a schema upgrade; separately import a bank file containing a forged endpoint ID. | Restore validation refuses or quarantines the invalid link before it can affect totals; it is never executed as a query or rebound by name. Bank-file import ignores link-like columns entirely and creates only ordinary reviewed Money entries. |

The first version uses the explicit over-original confirmation in check 6.
Every month and plan display keeps **Money out recorded** as gross
until a separate household decision changes that formula; linked back is an
additional named measure, never a hidden subtraction.
