# 0412. The Stock page opens on what needs action, and says when something is getting low

- **Status:** Accepted
- **Date:** 2026-12-30
- **Decided by:** User 1 (findings 16, 20 and 22 of [the connector test](../plans/connector-test-recommendations.md): the four views and their order, what each row shows, Needs action every time Stock is opened, and a "getting low" state at the limit); Claude for how it is done (delegated)
- **Builds on:** 0053 (batches), 0177 (Shopping list), 0324 (On order), 0394 (filters), 0406 (how food is sorted)

## In plain words
Stock used to open as a spreadsheet. It now opens on what to use up and what to buy, with the same things by place, by
category, or as the old table one press away.

## Decision
- **`/stock`, with four views in this order:** Needs action, By place, By category, Table. The menu, Home, All modules and
  "open on Stock" all lead to Needs action. No view is remembered: the view, category and search are in the address only.
- **Needs action** is Use soon (a batch past or within the use-by warning, soonest first), then Buy more (below Keep at
  least, then exactly at it). An item in both is listed once, under Use soon, with both words beside it.
- **Every row says it in words:** name, state, place, amount with its unit and the limit. The bar with its line at the limit
  repeats them and is hidden from screen readers. No state is shown by colour alone.
- **By place goes by batch,** so rice in two cupboards is under both, with how much is in each.
- **Categories with counts, and search by name, are in every view.** On the Table they are the list's own filters, so its
  sorting, saved views and printing work as before.
- **An item's page leads back to the view it was opened from,** also after Edit and Save. Only the Stock page's own
  addresses are accepted.
- **Getting low** is an amount exactly equal to Keep at least. It has its own lines on Needs attention and Home, and its own
  list (`getting_low`) for a connection. Running low still means below, so counts kept from earlier days compare.
- **Every low line has the item's unit:** "0.5 kg left, keep at least 1 kg". A list says where its unit is with
  `unit_from` in its `running_low` rule.

## What this costs us (the downsides)
- With more than 200 rows, By place and By category open one group at a time.
- Add what is running low, on the Shopping list, still adds only what is below its limit: at the limit there is no amount
  to suggest.
- An item with no Keep at least has no bar and is never listed to buy.

## How hard it is to undo
Easy: nothing is stored for it. The list of Stock items is still at its old address.
