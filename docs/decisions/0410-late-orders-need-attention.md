# 0410. Late orders show on Needs attention

- **Status:** Accepted
- **Date:** 2026-12-28
- **Decided by:** User 1 (finding 15 of [the connector test](../plans/connector-test-recommendations.md): late orders on Home and to a connection, with item, supplier and days late); Claude for how it is done (delegated)
- **Builds on:** 0324 (On order)

## In plain words
An order that did not arrive said it was late only on its own page. Now Home and Needs attention say so.

## Decision
- **Orders not here yet** is a section of Needs attention, above Running low, only when an order is late: the item, how
  much, who from, the day expected and how many days late. The latest is first. Home's card counts them and shows them first.
- **Late** means past the expected day and still on order. One due today, or with no expected day, is not listed.
- It says how late, never why (0324).
- `/attention` has a new list, `late_orders`, with `supplier` and `days_late`. A connection that was not given Stock items
  reads "An order" in place of the item's name.

## How hard it is to undo
Easy: nothing is stored.
