# 0179. This week at a glance

- **Status:** Accepted
- **Date:** 2026-12-10
- **Decided by:** Claude (technical decision delegated by User 1); three wordings and choices are left to User 1 (see the open questions)

## In plain words
Home has a new card, **This week at a glance**: today and the six days after, one short block per day, with each
thing that is due on that day as a link to its own record. A day with nothing says "Nothing due" in small quiet
words. Under the card, "This week in words" says the same in sentences, and it opens by itself when Home is printed.
The card only repeats dates the household already recorded (Things to do, Needs attention): it adds no reminder and
works nothing out. It can be moved, made wider or hidden with Arrange Home, like every other card.

## What User 1 asked
Batch 23 item 121 (Lane B's draft `workbench/drafts/week_at_a_glance/DESIGN.md`): see the coming week visually, built
only from what the app already knows. This build follows that draft's rules (existing sources only, a late date shown
once, nothing called missed, a text version, print) but not its drawing of seven columns of marks; see "What else we
considered".

## What we chose
1. **Where it comes from.** Only facts the app already keeps: every open due date Things to do reads (Routines, Home
   care, Garden, Vehicles, Documents, Pets' treatments and vaccinations, things lent out, Bills, kit and alarm checks,
   Site plans follow-ups), through the same `checklist.tasks` call, and the dates Needs attention watches that are
   not tasks (a use-by date) through `watch.expiring`. A record that is in both is listed once. `checklist.tasks`
   gained one optional `until` day so the window can end six days from today; nothing else changed in it.
2. **Which days.** Today and the next six, in order. The household's week start (Settings) decides the grouping: days
   up to the end of the household's current week sit under **This week**, the rest under **Next week**. When today is
   the first day of the week there is one group and no group heading. A late date is shown once, on today, as "Due
   since 17/11/26", never on every day (as Things to do does).
3. **Dates and words.** Day names and dates follow the household's order (`Fri 20 Nov`, or `Fri Nov 20` for a US
   household; the words version spells the whole date). Every line is "Module · name" and a short phrase ("Registration
   due", "Due since 17/11/26"), as a link to `/t/<list>/<record>`. The heading links to Things to do's This week for
   the full picture. No "missed", "overdue" or score anywhere.
4. **Private things.** A private list (Medicine doses, Money) or a date held as a private detail is never read by
   the card. No name, person, amount or time of a private item can reach it, so nothing is "closed until Show": it
   is simply not there, and the card says one fixed sentence (shown only when a private list is switched on):
   "Private lists, such as medicine doses, are not listed here. Open them from their own page." Today no private list
   has a future date, and the card follows the rule Home already uses for daily logs (decision 0120) and the "coming
   up" lines on record pages (0148). A test pins both the rule and a dose saved today.
5. **A quiet card.** If nothing at all falls in the seven days, the card is left out of Home, as any card with
   nothing to say is (0153). Within the card, an empty day is one small muted "Nothing due" beside its date, and each
   day shows at most three lines and then "and N more" (the link goes to Things to do's This week; the words under
   the card list every line).
6. **Text equivalent and print.** The "This week in words" fold lists every day in one sentence and is
   `data-print-open`, so paper has it even though the screen has it closed. The card is plain text and links, so
   it needs no colour or symbol to be understood, and it wraps long names (`overflow-wrap: anywhere`).
7. **Arrange Home (0153).** A new card key, `week-glance`, with the id `week-glance`; it follows the same move, hide,
   show, width and Put back as it was buttons, and a layout saved for it stays when the card is away (nothing due).
8. **Where it sits by default.** Straight after Needs attention and before the area cards, so a phone meets Things to
   do, the logs of the day and Needs attention exactly where they were, and only the areas move down by one card.
   A household that wants it near the top can move it with Arrange Home. The card is about seven short lines and
   a closed fold, and all of it is plain text, so it stays within a phone screen's width at 320px (the browser check
   looks at Home at that width with it present).
9. **No new storage.** No table, migration, setting or sync rule. Everything is read fresh each time Home opens.

## Why we chose it
- It does what the brief asked with no new source of truth: every line is a date the household typed, shown where
  they would look for it, and it can never disagree with Things to do.
- Leaving private lists out entirely is the safest reading of "closed until Show" for a page that must never put a
  private name before Show, and it needs no second route into private data.
- Placing it after Needs attention protects what 0159 protected: today's facts stay on the first screen.

## What else we considered
- **Lane B's seven columns of Done, Due and Recorded marks.** It also shows done and recorded things, which are not
  in "the next 7 days", and a seven-column grid does not fit a 320px phone without shrinking text. A list of days is
  readable at any width and by a screen reader. The marks could return as a second view later.
- **The calendar week only (past days included).** It matches Things to do's This week exactly, but on a Sunday
  it would show six days that are over. Seven days ahead is more useful at a glance, so the week start is used for
  the grouping instead.
- **A neutral count of private items** ("2 doses recorded"). No private list has a future date, so a count would only
  report today's history, which Home keeps off (0120). Not built.
- **A separate page.** Things to do's This week and Calendar already are that page; the card links to them.
- **Putting it first on Home.** Tempting, but it would push Needs attention down on a phone.

## What this costs us (the downsides)
- Home does a little more reading each time it opens (one more pass over the due dates, the same work as the Things to
  do card plus Needs attention). The card is computed again for each Arrange Home press, as the other cards are.
- A due date that is more than a week away, or a use-by date outside Needs attention's warning, is not shown; the card
  is not a calendar.
- A late date shows "Due since" on today, so a week with several late tasks starts with a longer first day.
- Only dates that are open appear. What was done earlier this week is not on the card (it is on Things to do and the
  calendars), so a finished job disappears from it rather than turning into a tick.

## How hard it is to undo
Easy. Remove the `week` argument and card from `home_cards`, the call in `home_context`, the `week` branch in
`home.html` and `web/home_week.py`; `checklist.tasks`'s `until` can stay unused. Nothing is stored, and a saved
Arrange Home layout row for `week-glance` is ignored if the card never appears.

## Open questions for User 1
1. **Which seven days?** Built: today and the six days after, grouped "This week" and "Next week" by your week start.
   The other choice is the calendar week that holds today (Monday to Sunday), which also shows days that are over.
2. **Should done things show too?** Built: only what is still due. A "Done this week" line (from the Mark done history
   Things to do already keeps) could be added if you want a sense of what has been done, but it would be about the
   past and is not part of "the next 7 days".
3. **Should private lists show a number?** Built: not at all, with one sentence saying they are left out. If you want
   a count (for example the medicine doses recorded today) it would sit behind the list's own Show, not on Home.
4. **Where should it sit?** Built: after Needs attention. It can be moved with Arrange Home; say if you want it first
   or want a one-line version at the top of Home.

## We should revisit this if
- Households hide the card or never open it (it may be worth less than the room it takes).
- Households ask for what was done as well as what is due.
- A private list gains future dates and wants to be counted.
