# 0385. A pet's plan apart from its doses, one Go back by visit at a time, the correlation number, and region numbers on the fridge sheet

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decided by:** User 1 (the four answers below); Claude (how they are built, delegated by User 1)
- **Builds on:** 0371 (the answers), 0047, 0163, 0249, 0347 and 0349 (pets), 0350 (Go back by), 0215, 0356 and 0379 (correlation), 0193, 0200, 0363 and 0365 (country packs)

## In plain words
- **Pets:** the plan for a treatment (what, how much, how often, from when) is one thing, and each dose given is another. Changing
  the plan never changes a dose already given. A plan change may start on a day already gone, after a plain warning. Pets is
  off until a household chooses it.
- **Go back by:** each visit on Needs attention has its own Dismiss, which puts away that visit only.
- **Correlation:** the number always stands beside the words.
- **Fridge sheet:** once a household picks its state or council, that place's numbers print after the national ones. No real
  state or council has been added yet, because no official page could be opened to check one.

## What User 1 decided
- **Decision (User 1), pets:** "Think of this like budgeting, and transactions. You can't modify actions on a budget the budget is the
  plan. Transactions are actions like giving a tablet." A past start: "Yes, with a plain warning". Pets: "Off until chosen".
- **Decision (User 1), Go back by:** "One visit at a time, 3 days stays".
- **Decision (User 1), correlation:** "Show the number too".
- **Decision (User 1), fridge sheet:** "Yes, when the household chose a region".
- **Decision (User 1):** "Implement recommend decisions based on previous answer and I'll review ... on the 27th".

## What we chose
1. **The plan is Treatments and medicine; the doses are Treatments given.** A treatment gains **Plan from**. A dose gains **What was
   given** and **Dose given**, copied from the plan once, when the dose is recorded (`keeps` in tables.toml). Renaming the plan or
   changing its dose later leaves every dose as it was. What a person types wins. A dose dated before Plan from copies no amount,
   because the plan did not say it then. A new plan starts today unless another day is typed; an older plan with no first day counts from the day it was saved, so old doses brought in from a spreadsheet are not given today's amount. **Record it given** still sets Give again by, which is a reminder and not the plan.
2. **The warning** is a gentle check (`when = "past"`): on saving a change to a plan whose first day has passed, the form says that doses
   already given stay as recorded, and offers Go back or Save the plan. It is asked for a new first day, and for a new dose,
   name or number of days while the old first day is kept. A new plan is not asked about.
3. **Pet treatment plans** (times of day, 0347) allow **Change the dose or times from a day on** to start on a past day. The first press
   saves nothing and shows the warning; the second is a yes for that day only. The earlier plan still ends the day before, and Undo works.
4. **Off until chosen:** Pets, the Pet feeding log and Pet treatment plan say `starts_on = false`. The first-run questions still ask for each
   pet's name; naming one switches Pets on. A household that already has them on keeps them on.
5. **Go back by:** the count line stays, with one line and one Dismiss for each visit, soonest first. No name, clinic, reason or date is
   shown. Each line opens that visit's own page, which stays closed until Show. Undo brings back that visit.
6. **Correlation:** Scatter plot keeps "closely, somewhat, hardly at all (correlation 0.62)" at every detail level, and Compare two measures says
   "a moderate association (correlation 0.41)". Its number is the rank correlation the words come from. "No clear association"
   shows its number too. No sentence says one thing caused the other.
7. **Fridge sheet:** a picked layer prints one line: the place, its numbers, the site, the day checked, and "Check this again by" its
   review date. With no pick the sheet is as it was. A layer may carry `status = "Draft: check before relying on it"`, shown on the pack page and on
   the sheet. A layer's number may be an ordinary phone number, such as "555 0100". `tools/check_sources.py` now reads layer files; before
   this it would have missed them.

## The data file
**No core migration** (0037 is still free). Pets has its own migration, `0007_plan_apart_from_doses.sql`. Each earlier dose takes its treatment's
present name, which is what its page has always shown. Its amount stays blank: it was never written down, and today's plan may not be what
was given then. Plan from is blank on earlier plans. History is untouched.

## State and council layers: nothing real is shipped
Every official site tried on 24 December 2026 was refused by this session's network, from the command line and from the web reader. A search
engine's summary is not the page itself, so it was not used. **No number, body or guidance link was drafted, and all are unverified:** every
Australian state and territory, every council, and the layers for the other three countries. Australia's national 000 (0365) is also still waiting.
To finish: open the official pages, write one file for each place in `packs/states/` or `packs/councils/` with each page's address and the day it was read,
mark it as a draft, and have User 1 review the list before it merges. The test that keeps place names out covers only the national files.

## Decisions taken for User 1 to review (2.1)
| Taken | Not taken |
|---|---|
| Earlier doses keep a blank amount. | Fill in today's plan amount, which may be wrong for that day. |
| Give again by is a reminder and is still set when a dose is recorded. | Work it out from the doses alone. |
| One plan line for each treatment, with earlier versions in its History. For a change that starts later, add it on that day, or use Pet treatment plans. | Keep every version of a plan as its own line. |
| The warning also appears when the dose changes but Plan from is still an old day. | Warn only when the date itself is changed. |
| Only a pet's plan may start its change in the past. A person's Medicine plan still starts today or later. | Allow it for people's medicine too. |
| A dose's own details can still be corrected by a person, with History. | Lock a dose once saved. |
| Pet feeding log and Pet treatment plan start off with Pets. | Leave them on, waiting for Pets. |
| Go back by lines name nothing, so you open one to see which visit it is. | Show the date or the clinic on the line. |
| The reminder itself stays off until chosen, with 3 days suggested. | Turn it on at 3 days for everyone. |
| The number shows at every detail level; the straight line and the full table stay at Advanced. | Keep the number at Advanced, as 0379 had it. |
| "No clear association" shows its number. | Leave the number out when it could be chance. |
| Food and weight still gives no number, because it makes no claim about a link. | Work out a number there too. |
| Only numbers print on the sheet; a place's guidance links stay on the pack page. | Print the links too. |
| With a region chosen but nothing checked for it, the sheet says nothing extra. | Print a line saying there is nothing yet. |

## Why we chose it
- A copy kept on the dose is the simplest thing that makes a dose a fact on its own, like a transaction.
- The warning reuses a check households already meet on odometer readings, and never blocks.
- A wrong emergency number is worse than none, so an unchecked one never ships.

## What else we considered
- **Joining Treatments given and Pet treatment times into one list.** Lost: one keeps a day and the other a time, as 0347 explains.
- **Reading a dose's amount from the plan's History.** Lost: History says when a plan was edited, not when the pet's dose changed.
- **Naming the visit on its Dismiss line.** Lost: 0350 keeps names and dates of private visits off that page.

## What this costs us (the downsides)
- A dose keeps an old spelling after the plan's name is corrected; the dose itself has to be corrected too.
- Two more details on each dose, and a household with many visits due sees a longer list.
- A printed sheet with a region on it says roughly where the household lives. The pack page says so before it is picked.
- The region question still never appears, because there is no layer to pick.

## How hard it is to undo
Easy to medium. The warning, the lines, the number and the sheet's line are small and separate. The new columns can stay unused.

## We should revisit this if
- Households expect a plan that changes next week to be written down today.
- Somebody with access to the official sites can check the first layers.
