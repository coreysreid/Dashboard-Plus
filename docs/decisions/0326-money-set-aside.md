# 0326. Money: set aside for once-a-year costs, and careful budget wording

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (the option and the wording, 2026-12-18); Claude (the technical shape, delegated)
- **Builds on:** 0117 (Bills and insurance), 0128 (the household currency), 0141 (no fraud-grade details), 0154 (Money
  plans and carry), 0208 (the question about "under budget")

## In plain words
A bill or policy that comes once a year now shows **Set aside**: how much to put aside each week, fortnight or month to
have the money by its date. It is on the bill's own page and on the Money plan page, and the amounts appear only after
**Show**. The Money plan page may now say **Under budget**, with one line that a live budget is only as accurate as
what is entered.

## What User 1 asked
**Decision (User 1): "sure add set aside"** (yearly bills), and **"simple wording change, tracking under budget is fine,
I think people can understand a live budget tracker is only as accurate as their keying"** (18 December 2026). The
recorded answer adds that a page says how much is set aside so far, and that the existing carry setting stays.

## What we chose
1. **A checked `set_aside` declaration** (tables.toml): the private `amount`, the `due` date, the `how_often` choice and
   which choice is `yearly`, and an optional start date (`from`). Bills and policies declares it. A module whose amount
   is not private and never travelling does not load.
2. **The amount to put aside** (`core/set_aside.py`): the cost divided by the whole weeks, fortnights and calendar
   months that fit between the first day and the due date, rounded up to the next cent. With less than one period left
   it is the whole amount, "all at once". Due today and a date that has passed say so in words and give no figure, and
   nothing is ever negative. The program has no setting for how often a household is paid, so all three are shown.
3. **From today, or from a chosen day.** With no start the figure counts from today as if nothing is set aside, so it
   rises as the date nears, and the page says so. **Putting money aside from (optional)** (Bills migration 0003, one
   date) keeps the figure steady and shows what it adds up to by now. A start more than a year before the due date is
   read as the year before that date, so typing next year's date needs no new start.
4. **Where it shows.** A Set aside card on the bill's own page, and "Set aside for once-a-year costs" on this month's
   Money plan page. Bills amounts have no currency of their own, so they are in the household's usual currency and are
   left out while the page shows another. The rows are not added together or counted in a plan.
5. **Private.** Before Show only the due date and what is missing are said. Show is a pressed button with the page's
   token, answered `no-store`. No figure is saved, exported, printed on a sheet, put on Home or given to a helper.
6. **Money plans.** A plan that carries and has a last month (what "A cost that comes once a year" saves) says "Set
   aside so far in this plan: 600.00 AUD", which is what is left in it. That page also says what starting today would
   take. How carry is worked out, and its setting, are unchanged.
7. **The wording.** "Under budget: 190.00 AUD left in this plan" once something is recorded and something is left. With
   nothing recorded, or nothing left, it says only what is left. Going over stays "30.00 AUD more recorded than planned".
   "A live budget is only as accurate as what is entered." is on the page once, whenever there is a plan.

This replaces two parts of 0154: that pages never say "under budget", and that nothing is read from Bills. A bill still
never counts as Money out.

## Why we chose it
- It answers "how much a week?" from two facts the household has already typed.
- A start day gives "so far" without storing any amount, or claiming to know what is in an account.
- One declaration keeps the core free of anything about bills, so another module can use it.

## What else we considered
- **Storing how much has been put aside**: one more private amount to keep current, and it would look like a balance.
- **Only a monthly figure**: many households are paid weekly or fortnightly.
- **A new pay rhythm setting**: three short rows do the same with nothing to set up.
- **"Under budget" on every plan with money left**: with nothing recorded it praises an empty page.

## What this costs us (the downsides)
- "Adds up by now" assumes every share was put aside. The program can't know, and says it does not check.
- Without a start day the figure rises over time for someone who is already putting money aside.
- A yearly cost both in Bills and in a Money plan appears twice on the Money plan page, in two separate places.
- Bills has one more optional field, and the Money plan page reads another module's list.
- A yearly bill in another currency is shown in the household's usual one, because Bills keeps no currency.

## How hard it is to undo
Easy: remove `core/set_aside.py`, `web/ledger_set_aside.py`, the `set_aside` declaration and its check, the card and the
table in the two templates, and the wording in `left_words`. The date column can stay unused; no amount was ever saved.

## We should revisit this if
- Households ask to see one figure in their own pay rhythm, or record what they really moved to savings.
- "Under budget" is read as "we can afford it" by people who had not finished recording the month.
