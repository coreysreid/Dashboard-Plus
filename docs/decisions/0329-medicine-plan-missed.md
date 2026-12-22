# 0329. Medicine plan: Not needed this time, Mark as missed, and a dose window per plan

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (what a person may mark, and a window per plan); Claude (how it is built, delegated by User 1)
- **Builds on:** 0184 (the medicine plan; answers its open questions 2 and 3), 0120 (private lists, Show), 0145 (health lists ask first), 0301 (health lists and helpers)

**Decision (User 1):** "there should be an option to note medication was missed if it was" (18 December 2026).

**Decision (User 1):** the dose window is "a good idea but should be configurable" (18 December 2026).

## In plain words
On a day's dose page, after **Show details**, a planned time with no dose recorded near it now has two buttons: **Not
needed this time** and **Mark as missed**. Each can be taken back with **Undo**. Dashboard Plus never marks a dose
missed by itself. Each plan can also say how close to the planned time a dose must be to count for it; it starts at two hours.

## What we chose
1. **A person's own press, only.** The buttons are on the day page after Show (`POST /daily/<list>/plan`). No page,
   timer, helper, import or start-up writes a mark. Left alone, a time still says "Not recorded yet".
2. **Not needed this time** may be pressed before the time comes (a doctor said to skip tonight's). **Mark as missed**
   is offered only once the planned time has come.
3. **Undo** sits beside a marked time for as long as it is marked, not only straight after. Changing one mark to the
   other is Undo, then the other button. Pressing the same button twice saves one mark.
4. **A recorded dose always comes first.** If a dose is written down near a marked time later, the time reads as
   recorded. The mark stays saved underneath, and shows again if that dose is deleted.
5. **Where marks are kept:** a new private health list in the module, **Planned times marked** (`plan`, `planned_for`,
   `mark`), named by `marks` in the `plan` section and checked at load. A mark typed on that list's own form must be one of
   its plan's own days and times. Deleting a plan deletes its marks with it.
6. **The window:** a new optional field on a plan, **Hours either side a dose counts**, from 0.25 to 12, filled in as 2.
   A blank, as on every plan written before this, means 2. "Still to come" lasts as long as the plan's own window.
   The separate question about a possible repeat dose stays at two hours.
7. **Privacy as before.** Before Show a marked time says only "1 planned time, marked", never which way. Marks are kept
   on this computer until the household answers the sharing question, and are never on Home, exported or given to a helper.
8. **Words.** "Marked as missed" and "Not needed this time", with no reason asked, no count of misses, no streak and no
   colour of their own. The dose page's note now reads "It never says by itself that a dose was missed".

## Why we chose it
- A household caring for someone needs an honest record to show a doctor; "Not recorded yet" could not say what happened.
- Only a person knows whether a dose was missed or simply not written down, so only a person says so.
- Some medicines are given close to the clock and some are not, so one window for all was wrong for both.

## What else we considered
- **Marking a time missed when its window ends.** Refused by User 1: a missing record is not a missed dose.
- **A mark saved as a kind of dose.** Lost: it would count in dose totals, bars and the timeline as if something was given.
- **Buttons on the month calendar too.** Left out: a month of buttons is easy to press by mistake. The day page is one link away.
- **A list of windows to pick from.** Lost: a number suits any label, and the help gives an example.

## What this costs us (the downsides)
- The word "missed" now appears on a private page, on a button and on a time someone marked.
- Changing a plan's window changes how its earlier days read too, as editing its times already did (0184).
- Changing a plan's times leaves a mark for an old time saved but shown only in its own list.
- One more list in the household's lists and on the sharing page.
- The list's own form can mark a later time as missed; only the day page's button waits for the time to come.

## How hard it is to undo
Easy. Remove `marks` and `window` from the plan section and the buttons go; every plan is back to two hours. The saved marks and
hours stay in the database until a later migration removes them.

## Not built here
The optional Home count, the Go back by nudge, plans for pets' treatments, and ending a plan to write a new one.

## We should revisit this if
- A household reads the button or the mark as blame, or marks times by mistake.
- People want to mark several days at once, or to write down why.
