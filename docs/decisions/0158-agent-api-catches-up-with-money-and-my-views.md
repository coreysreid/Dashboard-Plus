# 0158. The helper API catches up with Money, Money plans and My views

- **Status:** Accepted
- **Date:** 2026-12-04
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0066-0069 and DESIGN section 9 (the helper API), 0138 (the helper guide), 0143 and 0146 (checked
  sends, `NEVER_STORE`), 0140 and 0145 (sharing, health lists), 0147, 0150 and 0154 (Money: helpers never add to
  it), 0153 and 0155 (Arrange Home, My views)

## In plain words
Money, Money plans and My views arrived after the helper API was planned. We checked what an assistant with a key
can see of them. It could never see an amount. But it could read how each bank's file is laid out, which can tell
it which bank you use. That is closed now. The assistant's starting message now has a short Money part, saying what
it may read and that helpers cannot add to Money ("ask the household"), and it is told that My views and Home's
arrangement are only for a person to look at. A list it cannot fill now gives the same reason everywhere. Settings,
Helpers says in one line what a helper sees of Money. Nothing new was allowed.

## The audit: what was planned and what is shipped

| Planned (0066-0069, DESIGN 9) | Shipped | Gap found and what was done |
|---|---|---|
| A key made on Settings, Helpers, shown once, kept only as a fingerprint outside the database (0066, 0093) | Yes, with Make a new key | None |
| Only `/api/v1/` takes a key; an `Origin` header is refused; cookies, the address and form fields never read for a key (0067) | Yes | Now a test calls every other route with a key alone: only the launcher's ping answers, and it shows no record |
| Module scope, Look only or Look and suggest; private columns never returned or accepted (0067) | Yes | Bank file layouts (0150) had no private column, so a helper given Money read the bank's column headings. Now never a helper's list |
| No routes to decide, change, delete, read history, see helpers, settings, backups, files or keys (0067) | Yes | Held by the same new test |
| New records only: 50 a call, 200 a day, `request_key`, `why`, all or nothing, a dry run, a waiting place (0067, 0068) | Yes, plus Allow 200 more (0101), a Review limit (0085), refs and receipt lines (0097, 0105) | None |
| Modules may not be named `core` (0069) | Yes | None |
| The routes table in DESIGN 9 | All nine routes, plus `GET /guide` (0102) | `/guide` was missing from the table, and `/batches` did not say newest first: both added to DESIGN |
| One published description, held to the code by a test (0084) | Yes | `/guide` had `description` written twice, so a JSON reader kept only the second and the "read again before each batch" sentence was lost; merged into one, and a test now refuses any key written twice. `/batches`' `after` said "next page" with no word that it goes to older batches; the records routes said nothing of what is left out; `worked_out` said "never suggest" although a new record's starting amount may be (0102); `reason` listed no reasons. All corrected |
| The guide, tools and description say the same (0138, 0146) | Yes | Nothing about Money, Money plans or My views: added below |

**What the newer features mean for helpers.**
- **Can a look-only helper read Money?** It reads what is not private, as 0147 chose: account names, kinds,
  currencies, starting dates and open or closed; each transaction's day, account, in or out, category and tags;
  each move's day and accounts; category changes; tags. Never an amount, starting balance, payee, last 4 digits or
  note: the ledger check at load refuses a Money list whose amount is not private, and `record_out` drops every
  private column. It could read **Bank file layouts** (column headings such as "Debit Amount", date order, minus
  sign): these name a bank's file format and serve only the person's Bring in page. Now left out (below).
- **Money plans:** readable without the amount or notes: which group or category, which currency, which months, and
  whether unused amounts carry. **My views** (0155) and **Arrange Home** (0153) keep their choices in `core__views`
  and `core__page_layouts`, which no helper route reads; a view's name never reaches a helper (tested).
- **The guide** named Money's lists as "look only" with the general reason, and said nothing of Money, plans or
  views in "Never for helpers". Fixed below.
- **Refusal words** differed: `/tables` said "This table needs a private detail, so helpers cannot add to it." while
  a refused send said "Helpers cannot add to this table, because it needs a private detail."; three such pairs.

## What we chose
1. **Bank file layouts are never a helper's.** `helpers.allowed_registry` leaves out every ledger's `layouts` table
   (new `helpers.machinery`), so `/tables`, records, the guide and `/attention` never show it, a read answers 404
   `not_found` exactly like a list that does not exist, and a send to it is refused the same way. `proposals`
   now asks `allowed_registry` instead of repeating its rules, so the two cannot drift.
2. **One set of refusal words** in `core/helpers.py`: `NOT_SUGGESTED`, `NOT_SUGGESTED_MONEY` ("Helpers cannot add
   to Money: the household types in every account, amount and plan itself. Ask the household."), `NEEDS_PRIVATE`,
   `NEEDS_FILE` and `NEEDS_HIDDEN_LINK`, used by `/tables`' `reason`, the guide and a refused send. They say "list",
   as every screen does. Error codes are unchanged.
3. **The guide** has a MONEY section for a helper given Money: which Money lists it may read, without amounts,
   balances, payees or notes; that plans show scope and months, never how much; that helpers cannot add to Money
   ("ask the household"); never to work out a balance or total. "Never for helpers", shown to every helper, adds
   Money and says calendars, bars, timelines, My views and how Home is arranged are only for a person to look at.
4. **One Money rule**, `connector/tools.py` `NO_MONEY`, word for word in the MCP server's instructions, the guide,
   suggest and both record tools, and the published description (`info`, `/guide`, `/tables`, both records routes
   and `/proposals`), held together by tests like `NEVER_STORE`.
5. **Settings, Helpers** adds one line under the parts to tick when Money is offered: "Money: a helper sees names,
   dates and categories only, never an amount, a balance, who was paid or a note, and it can never add anything to
   Money." README and DESIGN section 9 say the same.
6. **Tests.** `tests/test_helper_money_0158.py`: three helpers (look only, suggest, Money with Stock) read every
   route and every Money record, and none of the invented amounts (also in cents), last digits, payee, notes, plan
   amount, layout headings or view name appears; bank file layouts answer like a missing list; every Money amount
   is private; a send to every Money list is refused with the Money words, with or without an amount, nothing waits
   and no row is added; the words match everywhere. `tests/test_api_contract.py` adds: no key written twice in the
   description; every documented operation answers (not 404 or 405, JSON, GETs 200); and no route but those
   documented answers a helper key alone, except the launcher's ping.

## Needs User 1
- **Should a helper given Money read it at all?** Without amounts it still sees on which days money went out of
  which account and for what category (for example, the vet on a certain day). 0147 allowed it. A household that
  ticks Money is told so on Settings, Helpers now. Should Money stop being offered to helpers instead?
- **Helpers suggesting Money entries from a receipt**, waiting on Review with the amount typed by the person. Not
  built: 0147, 0150 and 0154 say helpers never add to Money.
- **A private-details grant** (amounts for one helper) remains deferred, as 0067 said; nothing medical changed.
- **A view's table through the API** (a helper reading "Rex this season"): not built; a helper reads the lists.

## Why we chose it
- A layout table is machinery for a person's own Bring in page. Its headings tell which bank's file it is, and a
  helper gains nothing from it. Leaving it out is a narrowing, so it needs no new permission.
- One constant per refusal makes the words a helper reads before sending the same as the words it gets after.
- An assistant that is not told "you cannot add to Money" will try, or will work out balances from incomplete data.

## What else we considered
- **Marking the layout columns private:** the table would still be listed, with nothing in it, and the page that
  brings in a bank file would need a Show for headings that are not secret to the household.
- **Leaving all Money out of helpers:** a change to 0147's choice, so it is asked above instead.
- **New error codes for Money refusals:** helpers already handle `invalid` and `private_detail`; new words in the
  same codes are enough.

## What this costs us (the downsides)
- A helper given Money can no longer see that a bank file layout exists for an account. Nothing it does needed it.
- The published description is still edited by hand; two more tests hold it to the code.
- Two older tests that quoted the old words were updated.

## How hard it is to undo
Easy. Drop `machinery` from `allowed_registry`, the MONEY guide lines and the `NO_MONEY` sentences; the refusal
constants can stay.

## We should revisit this if
- A module adds another table that only serves a person's own screens: add it to `helpers.machinery`.
- User 1 answers one of the questions above.
