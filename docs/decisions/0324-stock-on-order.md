# 0324. Stock On order

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decided by:** User 1 (what), Claude (how; technical decision delegated by User 1)
- **Builds on:** 0053 (batches add up into an item), 0091 and 0112 (one-use operation numbers and Undo), 0128 (a
  private Stock in price), 0163 (an amount keeps the unit it was saved in), 0205 (Lane B's Stock drafts), 0320
  (amount on hand by day)

## In plain words
Household stock now has **On order**: things you have ordered or paid for that have not arrived yet. They sit in
their own column beside what is on hand and never count as on hand. When something arrives, one press of
**Received** saves an ordinary Stock in dated that day (you can change the amount or the day first), and you can
undo it straight away. An order can be cancelled, with Undo. A late order says how many days late it is, and
nothing more. A Stock in dated after today is refused with "Is this on order? Add it as On order instead."

Decision (User 1, 18 December 2026): "I think drafting future stock is important, that's forecasting. Needs to be
its own column though, possibly 'on order' where it's been paid for and not received?" Answers on the same day:
yes to a reviewed split across batches, a day on the count and the new amount on Review, and keep the double-receipt
warning. This piece builds only On order; those other answers, the forecast line and linking an order to a bill on
Review are later pieces.

## What we chose
- **A new Stock list, On order** (`stock__orders`, migration `0011_on_order.sql`, made with
  `tools/make_migration.py`): the item, how much, the unit it was ordered in, an optional expected date, an optional
  supplier, an optional cost with its currency, a note, and a status of ordered, received or cancelled, with the day
  it was received and a link to its Stock in. "Paid, not received" is simply the note.
- **A declaration**, `[tables.orders.on_order]`, names those columns and the reason a Received Stock in is saved
  with (`bought`). It is checked when the module loads (`modules._check_on_order`): the amount a decimal, the unit
  text, the dates dates, the status a choice of exactly ordered, received and cancelled, the item a link to a table
  of this module, and the Stock in link (`on_delete = "clear"`) to the table of stock in and out for the same items
  (one with `adjusts`, `belongs_to` and `dated_by`), none of them private, and the list not private. A wrong one
  stops the module loading with a plain sentence.
- **On hand counts only what has arrived.** An order never changes an item's amount or its batches. The order keeps
  the unit the item had when it was ordered (orders are added to `unit_change.kept_on`, decision 0163), filled in by
  the program and never typed. Change unit's preview says apart how many orders still on order keep the old unit,
  so they are not counted as earlier stock in and out.
- **Received** (`core/on_order.py`): one press on the item's page or the order's page saves a Stock in of the order's
  amount dated today; **Received, change amount or day** opens a small form with both filled in. It saves through the
  same create path as any Stock in (`Records._create`), so the new batch, the item's total and history are exactly
  as for a Stock in typed by hand, and marks the order received, with that day and the link, as one named operation
  (`on_order_received`) with a one-use number and the order's revision, like Mark done (decision 0091). Pressed twice,
  it saves once; from an old page, it saves nothing. A day after today, an amount of 0 or less, an order that is no
  longer on order, and an order in another unit than its item has now are refused in a sentence; the last says
  "This order is in tins, but Kidney beans is now counted in kg. Nothing was saved. Cancel this order and add it
  again in kg." and nothing is ever converted.
- **Undo Received** puts the order back on order and deletes its Stock in (kept in history, as every delete is),
  which takes the amount back off its batch. It is refused, changing nothing, once the order or the Stock in changed,
  or a later Stock out needs what it added.
- **Cancel** is the order's own one-step button with Undo (decisions 0075 and 0112), shown only while it is on order.
  An order becomes received only through Received: the ordinary form, a helper or an import can't set it.
- **Late, never why.** An order still on order after its expected date reads "6 tins expected 12 Mar, 9 days late".
  It never says missed, never says something ran out because of it, and never guesses ahead.
- **The item's page** has an **On order** card beside its batches: "On hand: 4 tins. On order: 6 tins expected
  12 Mar." in words (several orders soonest first, separated by semicolons, or "Nothing on order."), then an equal
  table of the orders still on order (how much, expected, late, from, notes) with Received today, Change amount or day
  and Cancel on each row, and a button to add an order. The **Stock list** has an **On order** column just after the
  amount on hand and its unit ("6 tins", "6 tins (1 late)").
- **A bought Stock in dated after today is refused** with "Is this on order? Add it as On order instead." and a link to
  a new order with the item, amount and day filled in. A Stock in dated today or earlier is unchanged, and an older
  entry already saved with a later day can still have its notes changed (only a new one, or a change to its day or
  reason, is checked).
- **The cost is private** like a Stock in's price (decision 0128): `sensitive = true, travels = "never"`, so it is
  never on a list, a card or a page before Show, the export, the change log or a helper's reply, and a helper may
  not suggest one. The list itself follows the same sharing and helper defaults as the other Stock lists; no
  consent, sharing or helper file changed.
- **Unchanged on purpose:** Needs attention, Running low, the shopping list (it still fills from Keep at least) and
  Mark done read only what is on hand. Not offered to Analysis and not a new helper route.

## Why we chose it
- User 1 asked for its own column, and for "paid and not received" to be part of it: a list of its own keeps what is
  coming apart from what is in the cupboard, so the amount on hand stays a count of real things.
- Reusing the ordinary Stock in path means batches, use-by dates, Spent, Bought or added, the amount on hand by day
  and history all treat an arrived order exactly like a Stock in typed by hand.
- The refusal for a Stock in after today closes the gap the other way: a future purchase can't slip into on hand.

## What else we considered
- **A status on Stock in and out ("not arrived yet").** Every reader of Stock in (batches, totals, bars, outcomes,
  the amount by day) would need to learn to skip it, and a missed one would count stock that is not there.
- **Received as a Mark done style form action.** The generic form action links the added record back to this one and
  cannot copy a decimal amount as a starting value, refuse an order in another unit, or be pressed once without its
  form; widening it for one list would change every action that uses it.
- **Copying the cost to the Stock in's price.** Useful for Spent, but a price on a Stock in is what a person typed for
  it (decision 0097), and a part-delivery would need the price split; left for a later piece.
- **Showing orders on Needs attention or Running low** ("low, but 6 on order"). That starts the forecast User 1 put
  in a later piece, once a use rate is reliable; this piece leaves both exactly as they were.

## What this costs us (the downsides)
- Received saves the Stock in with no use-by date or place; the household adds them on the new batch if wanted.
- An order whose item changed unit can only be cancelled and added again; nothing is converted.
- A Stock in dated after today can no longer be typed at all, even on purpose; the pointer to On order is the way.
- Deleting the Stock in a Received made leaves the order marked received with no link; Undo Received is the way to
  take one back while it still applies.
- Cancel from the item's table lands on the order's page (where its Undo is), not back on the item.
- One more table and history kind (`on_order_received`, `on_order_received_undo`) for the code to keep.

## How hard it is to undo
Medium. Remove `[tables.orders]` and its sections from Household stock, `orders` from `kept_on`, and the labels, and
add a migration that drops `stock__orders`; the Stock ins that Received made are ordinary Stock ins and stay. The
refusal of a Stock in after today goes with the declaration. Households would lose their orders still on order.

## We should revisit this if
- Households want a forecast line ("you'd be out around...") once a use rate is reliable: the next piece.
- Households want to link an order to a bill or bank line on Review, or carry its cost into Spent.
- Households often need a part-delivery split into two Stock ins on one order.
