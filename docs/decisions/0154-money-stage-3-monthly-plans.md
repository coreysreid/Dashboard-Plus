# 0154. Money, stage 3: monthly plans beside the Money out you recorded

- **Status:** Accepted
- **Date:** 2026-11-29
- **Decided by:** User 1 (Finance is the next big piece, 2026-11-28; budgets are a later stage of 0147); Claude (the
  technical shape and the open choices, delegated)
- **Builds on:** 0121 and 0123 (Show is a pressed button), 0124 (bars), 0128 (the household currency), 0140 (sharing
  choices), 0141 (no fraud-grade details), 0147 (Money stage 1), 0150 (Money stage 2); Lane B's plan
  `workbench/drafts/money_budgets/` (PLAN.md and NOTES.md, batch 25 item 140) and the batch 25 item 138 re-walk
  (`workbench/reports/2026-11-28-money-stage1-rewalk.md`)

## In plain words
Money now has a **Money plan**. You choose an amount for each month for one group, such as Groceries, or one
category, such as Vehicle registration, in one currency. The **Money plan** page shows each plan beside the Money
out you recorded that month: **Planned**, **Money out recorded** and **Left in this plan**, or "30.00 AUD more
recorded than planned". It says how many days are left in the month. Moves between your own accounts never count,
and money back is shown beside the plan, never taken off. You can choose to carry an unused amount into the next
month. **A cost that comes once a year** works out a monthly share, such as "1,200.00 over 12 months is 100.00 a
month", and can save it as a plan. Amounts appear only after **Show**, and plans stay on this computer until you
choose to share them. A plan never moves or keeps money aside: it is a number to compare with.

## What User 1 asked
On 2026-11-28 User 1 chose Finance as the next big piece. Decision 0147 left monthly budgets for a later stage,
"with a chosen meaning for refunds and unsorted rows". Lane B planned it in detail (batch 25 item 140), with the
exact household words this decision uses.

## What we chose
1. **A Money plans table** in Money's own migration 0003 (`money__budgets`; no core migration), declared to the
   core as the ledger's optional `budgets` and checked at load: fixed columns, a private amount, Only on this
   computer (`travels = "never"`) and no helper suggestions. Columns: `scope` (a category key, or `group:<key>`
   for a whole group), `currency`, `amount` (whole cents, 0.00 allowed for "plan no spending"), `starts_on`,
   `ends_on` (optional) and `carry` (**No, start fresh each month** first, or **Yes, carry the unused amount into
   the next month**), and private notes. Both months are saved as the first day of their month.
2. **Saving a plan** uses the ordinary form, history, delete and restore. The picker (**One group or one
   category**) offers only Money out groups, each with **All of Groceries** first and then its categories in the
   household's words; income groups never. The currency comes from Settings when blank and must be a three-letter
   code. One plan per scope, currency and month: a whole group and one of its categories can't both be planned in
   the same months, refused with Lane B's words ("Getting around already has a plan for this month. Change that
   plan or end it before planning Vehicle registration separately."), so nothing is counted twice. A put-away
   category can't get a new plan; an existing one stays readable and the page says so.
3. **Money out recorded** = the sum of accepted, undeleted transactions with Money out, dated in the month, in an
   account of the plan's currency, with a category the scope covers. Each counts once. Never counted: moves
   between accounts (another table), Bills due amounts and Stock prices (other modules, never read), Money in.
   **Money in** in the same categories appears on its own line with "Money back is shown separately for now; it
   has not reduced Money out." An entry before its account's starting date still counts in its month, with Lane
   B's caveat. Recorded out is worked out from the records each time, so a correction, delete or restore changes
   every month it touches; old months keep their planned amount and say "Based on records as they stand now."
4. **Left in this plan** = planned + carried in − Money out recorded. Above zero: "190.00 AUD left in this plan";
   below: "30.00 AUD more recorded than planned"; a 0.00 plan with nothing recorded: "Nothing recorded against this
   plan yet". No colour, grade, "failed", "under budget" or claim about what the household can afford. The page
   says "N days left in November, counting today", or that the month has ended or not started.
5. **Outside these plans** is always listed in words: entries not sorted yet, Money out with a Money coming in
   category ("Outside this plan; check its category"), Money out in groups without a plan (its total after Show),
   Money in to a credit card or loan ("Check whether this payment is a move between your accounts"), moves left
   out, and that Bills reminders and Stock prices are never counted. The note "This shows only transactions
   recorded in Money. A month with missing entries can look lower than it was." is always there.
6. **Carrying an unused amount** (the simplest reading of Lane B's formula): a month passes on max(0, planned +
   carried in − Money out) only when its own plan says carry and the next month is planned for the same scope in
   the same currency. An overspend carries 0.00, never a debt; a month with no plan stops the chain; nothing crosses
   currencies. It is worked out again from the records on every page, never saved, so a corrected transaction
   changes every later carry. The page reads "Planned 400.00 AUD + 190.00 AUD unused from May = 590.00 AUD
   available".
7. **Changing a plan from a month** (`/ledger/<module>/plan/<id>/change`): a new amount from one month on, or for
   that month only. The plan is ended the month before and a new plan with the same scope, currency and carry
   takes over, in one save, so earlier months keep their amount. A carry passes across the change, because the
   chain follows the scope, not one record. Ending or stopping a plan is its Last month on the ordinary form.
8. **A cost that comes once a year** (`/ledger/<module>/plan/irregular`): Lane B's set-aside option. The household
   types the group or category, the amount it expects, the month it expects to pay and how many months to spread it
   over (1 to 36). The page says "If you want to plan across 12 months, that is 100.00 AUD a month." Each month is
   rounded up to the next cent and the small difference is said ("12 × 83.34 = 1,000.08 AUD, 0.08 more than
   1,000.00"). It can save **one plan of that share a month, carrying the unused amount**, from the first month to
   the due month, or **one plan for that month only**. It says "Setting aside in this plan does not move money.
   Check your accounts to see what you actually have." Nothing is read from Vehicles or Bills, no due date is
   guessed, and no transaction, move or reminder is made. The payment, when recorded, counts once in its month.
9. **The page** `/ledger/<module>/plan`: the month and currency choice (each currency on its own, never added or
   converted), a row per plan, and after a pressed **Show** (a POST with the page token, `no-store`; `?show=1` does
   nothing) one bar per plan from `charts.bar_chart` (Money out recorded, "210.00 of 400.00 AUD" printed beside it)
   with the same facts in the table. Before Show the plan names and entry counts are visible, every amount reads
   Private. Home's Money card, Money's lists and the month page link it.
10. **Batch 25 item 138**: the month page now says, when there is Money in, "Money back from a purchase appears under
    Money in for now. It is not taken off Money out or linked to the purchase."
11. **Example**: the Smith household (AUD) has four invented plans: Groceries 600.00 and Eating out 40.00 (whole
    groups), Fuel 150.00, and Vehicle registration 75.00 a month carrying the unused amount (an invented 900.00 a
    year).

## Left for later, as Lane B's notes say
- **"I've finished recording this month"** with Undo, and its reset when a bank file is brought in later: it needs
  its own versioned record, and until then the page never says "all spending" or "under budget".
- **A member computer with only part of the Money history**: Money does not travel yet (every list is Only on this
  computer), so no partial copy exists. When sharing arrives, the plan page must say so and show no household total.
- **Refunds linked to a purchase** and whether a linked refund reduces Money out; a real reserve or savings pot;
  household-made categories.

## Why we chose it
- It is Lane B's plan with its exact words: a comparison with what was recorded, never a claim about money held.
- Working everything out from the ledger each time (no saved totals or carries) means a correction can never leave
  a stale number behind; the cost is a few small queries per plan, fine for a household.
- Refusing a group and its child in the same months is the simplest rule that makes "count once" true by
  construction, instead of subtracting overlaps.
- Ending a plan and starting another for a new amount keeps history honest with the ordinary record service, and
  needs no separate table for one-month amounts.
- Rounding a share up keeps the twelve months from adding up to less than the bill.

## What else we considered
- **Taking money back off Money out** (net spending): shorter, but it hides a refund inside a smaller number, and
  stage 1 cannot tell a refund from other money in. Lane B and the item 138 walk both ask for it separately.
- **A separate table of one-month amounts** (overrides): one more table and rule for module authors; ending and
  starting plans does the same with what exists.
- **Carry only within one record**: simpler to explain, but changing an amount from a month would silently lose the
  carried amount. Following the scope keeps it.
- **Carry by default**: Lane B asks for **No** first, so an unspent month never quietly grows the next.
- **Reading Bills or Vehicles due amounts** for a yearly cost: a reminder is not a payment (Lane B NOTES); the
  household types its own amount and month instead.
- **Saved monthly totals** for speed: a snapshot could disagree with corrected records.

## What this costs us (the downsides)
- A plan's amount change made on the ordinary form changes every month of that plan, including past ones; only the
  **Change from a month** page keeps earlier months. Both are offered, and the page says which keeps history.
- Spreading a yearly cost only adds up by the due month if carry is on; with carry off each month starts fresh, and
  the page says so. A payment made before the due month carries nothing negative, so the shares gather again.
- A card repayment typed as Money in to a card is only flagged, never treated as a move.
- A whole group plan covers its categories as they are today; Money cannot add categories yet, so this is stable.
- Carry is read back month by month (at most 50 years), a few more queries on a long plan.
- One more optional ledger key (`budgets`) with fixed columns for module authors.

## How hard it is to undo
Easy: remove `core/records_ledger_plans.py`, `web/ledger_plans.py`, its three templates and blueprint line, the
`budgets` key and check in `modules.py`, `records_ledger.py`'s budgets role, the scope hooks in `display.py`, the
links, the Smith plans and Money's `budgets` table (a later Money migration can drop it). Transactions are untouched.

## We should revisit this if
- Households want a linked refund to reduce a category's Money out: decide gross, money back and net then.
- Households ask for one-month amounts often: an override table may be clearer than ending and starting plans.
- Money starts to travel to member computers: add the partial-history wording before any total is shown there.
- Households ask "did I finish recording?": build the month-complete mark with its reset on later imports.
