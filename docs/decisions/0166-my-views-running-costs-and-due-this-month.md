# 0166. My views: a vehicle's running costs and everything due this month

- **Status:** Accepted
- **Date:** 2026-12-04
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0107 (Things to do), 0115 (optional links), 0140 (sharing choices), 0147, 0154 and 0161 (Money),
  0155 and 0159 (My views and private view titles); Lane B's My views re-walk
  (`workbench/reports/2026-11-30-my-views.md`, `workbench/drafts/my_views/NOTES.md`, batch 26 item 150)

## In plain words
A Money transaction can now say which vehicle it was for (optional). My views has two new kinds of panel. **Running
costs** shows what was paid for one vehicle over a chosen period (this month, last month, the last 3 or 12 months,
this year or last year), by category such as fuel, servicing, registration and insurance. Like Money's own pages,
it shows only how many entries there are until you press **Show details**, and the amounts are never printed. **Due
in one month** is one table of everything with a due date in your switched-on lists (vaccinations, registrations,
renewals, kit checks, home care jobs, routines...), this month or next month, soonest first: the same dates Things
to do uses.

## What we chose
1. **Where a car's paid costs live.** Lane B found that Vehicles keeps dates, odometer readings and service
   *estimates* (quotes, not payments), and that Bills and policies keeps a reminder's amount, not what was paid.
   Money out is the only record of money actually paid, so a transaction gains an optional link,
   `money.transactions.vehicle` (Money migration 0005, `on_delete = "clear"`), offered on the form as "Vehicle
   (optional)". Vehicles is an optional module for Money (0115: kept by ID while Vehicles is off). Nothing else in
   Money changes: balances, month totals, plans, money back and bank files read the same as before; a bank file
   never fills the vehicle in.
2. **A declared source, not a module name in the core.** Money's `ledger` declaration says
   `costs = [{ per = "vehicle", title = "Running costs" }]`. The core checks it (up to three optional, non-private
   link columns of the transactions, each with a title of at most 40 letters) and `records_ledger.costs` adds up
   confirmed, undeleted Money out linked to one record between two days, by category and one block per currency.
   Money in, linked money back (0161) and moves between accounts are never taken off or added, as on Money's month
   page; nothing is converted. Quotes from Service estimates are never counted.
3. **The Running costs panel** (kind `costs`). It is about one record, saved like every subject (local number and
   permanent ID), with one of six periods of whole calendar months (`my_views.COST_PERIODS`, `cost_bounds`). Its
   title is generated, "Running costs · Family car": no amount, payee or category is in a title. Before Show it says
   "3 Money out entries. Amounts are private — press Show details above to see them. They are not printed." After
   the view's Show details (a POST with the session token, `no-store`; `?show=1` does nothing; a reload closes it),
   a small table: What for (category), Entries, Money out, and a total per currency, with the note "Money back is
   not taken off, and moves between your accounts are never counted." The print style hides it even after Show.
   A payee is never shown. A view whose panel reads Money's (public) transactions list keeps its own name, exactly
   as a table with a private column does under 0159: only private *lists* make a view "Private view".
4. **The Due in one month panel** (kind `due`, no list and no record, only `this` or `next` month, decision 0155's
   one filter). It reads `checklist.tasks`, the same open records with a `wording = "due"` date as Things to do, so
   a moved date, a finished job, a deleted record or a module switched off changes it at once. Rows due in the
   calendar month, soonest first (one sort), up to 50: Due (", late" when before today), What, What is due, From and
   Open, five columns. For this month it adds "1 more is late from before this month" with a link to Things to do,
   rather than listing older items as if due now. An empty month says "Nothing you recorded falls due in December
   2026. This does not mean every household task is done." Two due panels of the same month are refused as a
   repeat.
5. **Private items.** The module check already refuses `watch` on a private list, and a record's name never holds a
   private column, so today no private value can reach this table. If a later decision lets a private list keep
   due dates, its rows are counted ("2 private items also due") until a pressed Show, never printed, and the view is
   "Private view" everywhere (0159); a test checks this by marking a list private.
6. **Stale definitions say so**, with 0155's words: a deleted vehicle (or one with the same name but another
   permanent ID) gives "The record this view used is no longer available…", and never the new one's costs; Money
   or Vehicles switched off gives "This part is switched off…"; a due panel shows that only when every list with
   due dates is off.
7. **The builder** offers "Running costs: Money out for one of vehicles, by category (table)" and "Due in one month,
   from every list (table)" in plain words, with a help line for each. Up to three panels, as before.
8. **Example.** The Smiths' three fuel lines now name the Family car (no line added), and a second invented view,
   "The car and this month", not on Home, has the car's running costs for the last 3 months and Due this month.

## Why we chose it
- Money out is what was paid; a link on it is the smallest honest source. A separate vehicle-costs list would ask
  the household to type every fuel stop twice and could disagree with Money.
- Declaring the link in Money's ledger keeps the core free of module names (other modules can declare their own
  link later, such as a pet's vet costs) and lets the module check refuse a private or required link.
- Reading Things to do's own due list means one meaning of "due" across the program, with no copy to go stale.
- Whole calendar months answer Lane B's finding that "next 30 days" is not "this month".

## What else we considered
- **A vehicle cost list inside Vehicles or Vehicle running log**: duplicates Money and would need its own private
  amounts, currency and refund rules; rejected.
- **Counting Bills and policies amounts or Service estimates**: they are reminders and quotes, not payments; a view
  called running costs would overclaim (Lane B's words).
- **Netting linked money back off the costs**: 0161 and 0154 keep Money out gross; a refund stays visible on
  Money's month page.
- **A typed date range**: a typed expression; fixed whole-month periods cover what households asked for.
- **Listing late items in the due table**: they are not due this month; one line and a link to Things to do is
  clearer, and keeps the table about the month chosen.
- **Making every view with a Money panel "Private view"**: hides a name the household chose although no private
  list is read; the amounts themselves stay behind Show and off paper.

## What this costs us (the downsides)
- A household has to choose the vehicle on each transaction (a bank file leaves it blank), so old entries do not
  count until edited.
- A view's typed name is not checked for amounts; a household that types one into the name shows it.
- Running costs are by category only; per-month bars, cost per distance and comparing vehicles are not offered.
- A Money in that is really money back for a vehicle purchase is not taken off, so the total can be higher than
  what the household was out of pocket.
- Show details opens every private part of the view at once, as in 0155.
- The due table lists at most 50 rows; the rest are on Things to do.

## How hard it is to undo
Easy. Remove the `costs` line from Money's ledger, `_check_ledger_costs`, `records_ledger.costs`, the `costs` and
`due` kinds in `my_views.py` and `my_view_panels.py`, their template parts and the Smith view. The vehicle column can
stay unused, or a Money migration can drop it; no transaction's amount or category changes.

## We should revisit this if
- Households ask for running costs per month, per distance, or for other things (a pet, the house).
- Households want linked money back taken off running costs.
- A decision lets a private list keep due dates: then check the closed count and Show again with real lists.
- Households keep a vehicle's costs outside Money and expect them here.
