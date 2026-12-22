# 0184. A medicine plan, as an option: planned times beside recorded doses, never "missed"

- **Status:** Accepted
- **Date:** 2026-12-10
- **Decided by:** Claude (technical decision delegated by User 1); the open questions below are for User 1
- **Builds on:** 0120 (medicine doses), 0121 and 0123 (Dose calendar, private lists, Show), 0140 and 0145 (sharing choices, health lists ask first), 0148 (record pages)
- **Followed by:** 0329 (Not needed this time, Mark as missed, each plan's own window: open questions 2 and 3)
- **Acts on:** Lane B's design `workbench/drafts/medication_plan/PLAN.md` (batch 23 item 119), left in place for the lead to remove

## In plain words
A household that wants to can write a **Medicine plan** for a person: which of their medicines, the times of day
(like 8:00 am, 8:00 pm), the days of the week if not every day, a start date and an optional end date, and an
optional amount. The household copies it from the pack, the label or the care plan; Dashboard Plus never suggests a
dose or gives medical advice. The **Dose calendar** then shows the planned times beside the doses that were recorded.
A planned time with no dose written down near it reads **"Not recorded yet"**, never "missed", late or overdue, and
the app keeps no streak and no count of misses. A household that writes no plan sees nothing different.

## What we chose
1. **A new optional module, `modules/medicine_plan/`** (requires People and Medicine doses). One private list,
   **Medicine plans**: For, Medicine (one of that person's own medication details, the same rule as a dose), Times of
   day, Days (blank means every day), From, Until (not before From), and an optional private amount with unit. The
   list is private and a health list: counts only until a pressed Show, kept on this computer until the household
   answers "Share them or keep them here?" (0145), never on Home, Needs attention, a sheet, the spreadsheet export,
   Review, Bring in or a helper (`suggestions = false`; a helper cannot read or suggest a plan).
2. **One small, generic core addition, `plan` in `tables.toml`**, checked when a module loads. It names the log
   (`medicine_doses.doses`, a module this one requires) and the plan's columns. Core never names the medicine module;
   the module checker refuses a plan table that is not private and health.
3. **Times are plain words the household types**, "8:00 am, 8:00 pm" or "08:00, 20:30" (one to six), and days like
   "Mon, Wed, Fri". They are read on every save: a time or day that cannot be read is refused with a plain sentence
   ("Write times of day like 8:00 am, 8:00 pm, separated by commas."), so a plan never quietly shows nothing.
4. **How a planned time meets a dose.** A dose of the same medicine for the same person within two hours of a
   planned time (the two hours the repeat question already uses) meets the nearest one; one dose meets one time. That is
   all that is worked out. A planned time shows as **recorded** (a dose met it), **planned** (its two hours are not over
   yet) or **Not recorded yet** (they are over and no dose was written down near it). Nothing guesses why. Times are the
   household's own clock (0110), so a daylight-saving day keeps 8:00 am at 8:00 am.
5. **Where it shows (Dose calendar and its day page only).**
   - Before Show: a day with planned times not yet met shows the existing ◇ Planned look and words like "1 planned
     time, not recorded yet" or "2 planned times, still to come", beside the ● doses recorded count. No medicine,
     time, amount or name appears. The legend adds "Planned in this person's medication plan" only for a person who
     has a plan. A day with only planned times links to its day page.
   - After a pressed Show: "8:00 pm · the medicine · 1.5 spoonfuls · Not recorded yet" or "... · planned", in time order
     among the doses; the dose that met a time says "for the planned 8:00 am". The day page adds a "Planned times"
     list and, when something is not recorded yet, one sentence: "Not recorded yet only means no dose was written down
     near that time. Check the pack or care instructions; Dashboard Plus does not know whether a dose was needed."
   - The calendar's existing sentence stays: "A blank day has no dose entry recorded. It does not mean anything was missed."
6. **Opt-in.** Nothing is read, drawn or worded unless the person has a plan row. A household that writes none sees
   the same calendar, legend and day page. The Garcia example switches the module on (so the check can write a plan) with
   no plan in it.

## Why we chose it
- It answers User 1's request without becoming advice: the household's own words, shown back, and a calm sentence
  where a reader might jump to a conclusion.
- A separate private list keeps the dose log exactly as decision 0120 left it ("a record, never advice or a schedule the
  app enforces"); a plan never creates or changes a dose.
- The `plan` section is declared, not named: another log and plan could use it later with no core change.

## What else we considered
- **A column on the dose log or on the medication detail.** A plan is dated and has times; it would have blurred "what was
  given" with "what was meant", the line decision 0120 draws.
- **Structured time-of-day fields** (a time column type with an "add another" button). No such field type exists; a new one
  is a bigger change. Typed words, checked on save, cost one text box.
- **Calling an old planned time "late" in gentler words.** Refused: every such word implies a judgment the app cannot make.

## What this costs us (the downsides)
- Times and days are typed words, not pickers: a household must write them in the shapes the help shows.
- It is for people, not pets. Pets' treatments are a different list that the Dose calendar does not read.
- A plan row changes when it is edited; earlier days are not frozen to the plan that applied then (Lane B's check 6). Edit the
  dates (an end date, then a new plan) to keep earlier days as they were.
- "Not needed this time" (a way to close a planned time with an Undo), the person's-page line "3 planned today", and an
  optional nameless Home count were in Lane B's design and are not built.
- The module appears in the household's list of lists (empty, labelled optional) unless switched off.

## How hard it is to undo
Easy. Switch the module off in Settings: the plans stay saved but nothing on the calendar changes. Removing it means
deleting `modules/medicine_plan/`, `core/plans.py`, `plan` in `modules.py` and the plan lines in `calendar_pages.py`,
`private_daily.py` and two templates.

## Open questions for User 1
1. **Pets.** Should a pet's treatment times (Pets' Treatments given) get the same kind of plan and calendar? It needs a
   dose-style log for pets first.
2. **The two-hour window.** Is two hours either side right for "a dose meets a planned time", or should the household set it
   per plan (some medicines are given closer to the clock)?
3. **"Not needed this time".** Do you want a button that closes a Not recorded yet time with a history line (Lane B's design)?
   It would say a dose was not needed without anyone confirming it.
4. **Earlier days.** Should changing a plan's times leave earlier days showing the old times (needs dated versions of a
   plan), or is "end this plan and write a new one" enough?
5. **Switched on by default?** The module is on for a new household but empty. Should it start switched off instead?
6. **A count on Home** ("Medicine plan: 1 planned time not recorded yet today", no name, off by default): wanted, or is a
   count on Home too much for something private?

## We should revisit this if
- A household reads "Not recorded yet" as blame, or asks for a reminder; the wording or the idea needs another look.
- Plans are wanted for pets, or with times that do not fit a typed list (every 6 hours, only with food).
