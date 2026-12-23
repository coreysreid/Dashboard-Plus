# 0343. Received can say the use-by date and the price

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** Claude, as a proposal that User 1 has not yet confirmed (that Received can carry a use-by date and a private price into Stock in). User 1 did decide that Received makes an ordinary Stock in dated that day (BACKLOG, 2026-12-18)
- **Builds on:** 0324 (Stock On order), 0128 (a private Stock in price), 0053 (batches)

## In plain words
When an order arrives and you press **Received, change amount or day**, you can now also say its **use by** date and
**what you paid**, both optional. They go onto the Stock in that Received saves, so the new batch has its use-by date
and the price is kept as privately as any other Stock in price. The one-press Received is unchanged.

## What we chose
- The small Received form gains **Use by (optional)** and **What you paid (optional)** with the same two choices as a
  price on Review (the total, or the price for each) and an optional currency. Nothing new is stored: they are the
  Stock in's own use-by, price, price basis and currency columns.
- A blank field adds nothing. A price that does not say what it means, a bad currency or a bad date is refused in a
  sentence next to its field, saving nothing, exactly as a Stock in typed by hand would be.
- The price is never prefilled from the order's cost, and never appears in the Received notice, the history sentence
  or the order's page. It is shown only after Show, like every Stock in price.
- `on_order.receive` takes `expires` and `price` and passes them to the same create path as every Stock in.

## Why we chose it
- A tin that arrives with its use-by date printed on it should not need a second trip to the batch to say so.
- Reusing the Stock in's own columns adds no new field and no new privacy rule.

## What else we considered
- Copying the order's cost into the price automatically: a price on a Stock in is what a person typed for it, and a
  part delivery would need the cost split. Left for the person to type.

## What this costs us (the downsides)
- The form is longer. A household that never uses use-by dates or prices can ignore both.
- A price typed here is for the amount that came, so a part delivery needs its own price.

## How hard it is to undo
Easy. Remove the two fields from the form and the two arguments from `receive`; nothing is stored apart from the
Stock in's own columns.

## We should revisit this if
- Households want the order's cost carried over, or a place chosen for the new batch as well.
