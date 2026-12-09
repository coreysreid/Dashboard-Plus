# 0171. "Do you know why?": the first slice of the question loop, on Food and weight

- **Status:** Accepted
- **Date:** 2026-12-09
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0140 and 0145 (sharing choices, health lists ask first), 0146 (the calm line on a notes box),
  0151 (Food and weight: complete weeks and the minimum), 0162 (a checked week changed since is not complete),
  0165 (weights in kg or lb, never converted), 0126 (timeline)
- **Acts on:** gap 5 of Lane B's `workbench/reports/2026-12-01-current-app-intent-review.md`; `docs/VISION.md`
  "Notice, Look, Ask, Remember"; `docs/DESIGN.md` 10.1 to 10.2; Lane B's `workbench/drafts/question_loop/`
  (NOTES.md, EXAMPLES.md) and `workbench/drafts/correlations/` (PLAN.md, NOTES.md)

## In plain words
When a pet's Food and weight card has enough complete weeks and weigh-ins, and the records changed clearly, the card
now says what changed, with the real numbers and dates, and asks once: **Do you know why?** The answers are **Yes**
(with a few words), **No**, **Not sure** or **That doesn't look right**, which goes to the weeks to check them. The
answer is kept as a dated note: it shows on the pet's timeline and on the card and the Food and weight page, can be
changed or deleted, and Save and Delete each have **Undo**. Once answered, those weeks are not asked about again. The
program never says why a weight changed, and with too few records it says nothing.

## What we chose
1. **Notice, only above 0151's minimum.** `core/bars_question.py` reads the half year up to today that the card
   already shows (`bars_compare.build`) and applies 0151's gate unchanged: at least 12 complete weeks and 6 weigh-ins
   12 weeks apart, with one in the first and last third. Only weeks a person checked complete count; a week changed
   since its check (0162), with an entry without an amount, waiting on Review or still going on does not. Food is in
   one unit (the latest entry's; pouches are never added to grams), weight only in the latest weigh-in's unit (0165).
   Below that, nothing is said: no question, no "not enough yet" question, only 0151's existing counts.
2. **What counts as a change.** In the complete weeks used, the average food put out a week in the newer half is
   compared with the older half (the middle week left out when the count is odd), and the last weigh-in with the
   first. A change is noticed when food moved by at least 10% or weight by at least 5%; otherwise it says nothing.
   These are thresholds for asking a question, not a verdict, and no correlation number is worked out (0151).
3. **The words** show the records and the limits, never a cause: "Noticed in the records for Rex: in 14 complete
   weeks from 10/08/26 to 15/11/26, food put out went up, from an average of 1,750 g a week in the first 7 complete
   weeks to 2,100 g a week in the last 7. Rex's recorded weight went down, from 21 kg on 10/08/26 to 19.8 kg on
   15/11/26." / "Based on 14 complete weeks and 7 weigh-ins; weeks not checked as complete are left out. This does not
   say why: food put out is not food eaten, and these records cannot tell what changed." The question says "Do you
   know why the records changed?"; Lane B's rule that questions only ask (DESIGN 10.2) holds.
4. **Ask: one question, four answers.** A form on the card (the pet's page) and on the Food and weight page:
   Yes with a note box (200 characters; Yes needs a note, as the brief asks), No, Not sure, and That doesn't look
   right "(then check the weeks)", with a See the weeks link. A pressed button with the session token
   (`POST /compare/<table>/<key>/answer`); the weeks it was asked about travel with the form, and if the records
   changed meanwhile nothing is saved and the card says so. That doesn't look right saves the answer and opens the
   Food and weight page at its weeks table, saying how to check them (take back a week, open a weigh-in).
5. **Remember: a pet record, declared.** `compare` gains `ask = { table, per, from, to, answer, note, noticed, on }`,
   checked when the module loads: a list of this module with a required link to the same subject, three required
   dates, a required choice of exactly `yes`, `no`, `not_sure`, `looks_wrong`, two text columns, `suggestions =
   false` and not private. Pet feeding's **Food and weight notes** (`pet_feeding.compare_notes`, module migration
   `pet_feeding/0003`, no core migration) keeps the pet, the day answered, the answer, the note, the first and last
   day of the weeks asked about, and the words noticed then (so an old answer keeps its meaning after records change,
   as 0162 asks). It declares a `timeline` ("Do you know why? Yes · Started a new food in August"). The card and page
   list the answers with **Change** (the note's own form, kept in history) and **Delete**; Save and Delete each show
   one **Undo** (delete, or put back). Nothing derived is stored.
6. **Not asked again.** Weeks up to the end of a run answered Yes, No or Not sure are never asked about again; a new
   question needs its own 12 complete weeks after that run. That doesn't look right stops only the same run, so once a
   week is corrected the new run can be asked about. Deleting or undoing an answer brings the question back.
7. **Privacy and helpers.** An answer to "why did the weight change?" may well be about health ("a new diet from the
   vet"), and the program cannot tell which, so the list says `health = true` like Pets' vet visits and treatments
   (0145): it stays on this computer until the household answers "Share them or keep them here?", and then has its own
   sharing choice (0140). The note box has 0146's calm line (`aria-describedby`), and its help says the note stays on
   this computer until shared. `suggestions = false`: helpers' suggestions and spreadsheet imports are refused with the
   usual words, and only the household's own pressed buttons answer. The question is not on My views.
8. **Examples.** No example data was added: the Smiths' Whiskers (60 g a day, then 50 g, weight 4.9 to 4.5 kg) is
   already noticed as "food put out went down… recorded weight went down" and is the browser check's question; Rex,
   and the Garcia and Taylor households, have too few records and are asked nothing. Tests use invented fixtures.
9. **Browser check.** The AU run now runs 0151's Food and weight check (it was declared but never passed) and then,
   at 320px, answers Yes with a note, sees it on the timeline, Undo, answers That doesn't look right, lands on the
   weeks and undoes it, with no sideways scroll.

## Why we chose it
- It is the smallest honest loop: Notice and Ask on the one comparison that already has complete periods and a
  minimum, and Remember as an ordinary record with history, sharing, export and a timeline, so no new core table.
- Lane B's notes ask for person-attributed answers, a fourth "that doesn't…" answer, no re-asking and no mining of
  free text; all four hold. Look (searching notes and events near the date) is left out, because no saved event is
  declared plausible for this pair yet, and Lane B warns against suggesting reasons from free text.
- Thresholds on halves of complete weeks are easy to show in words with the real numbers; a fitted trend would not be.

## What else we considered
- **A core annotations table (DESIGN 10.1)** with effects on averages: the right long-term home, but a core migration
  and chart drawing for one question. The declared `ask` can move into it later.
- **"That doesn't make sense" muting the pairing for good (DESIGN 10.2):** the brief asks for "That doesn't look
  right", a records check, which suits a comparison that depends on checked weeks; muting can be added later.
- **Asking whenever the gate is met, without a change:** a question about nothing is the "dumb question" VISION
  warns against.
- **A sliding window re-asked every week:** it would nag; answered runs are skipped instead.
- **An ordinary (shared) list:** simpler, but an answer often names a health reason; asking first (0145) is safer.

## What this costs us (the downsides)
- The 10% and 5% thresholds are our choice, not a measured standard; a small cat's real change can sit under 5%, and a
  scale's noise over it.
- Only the last half year is read; a household that answers rarely may never be asked about older weeks.
- One question per run: a household that answers No will not hear about the same weeks again even if more records
  for them are added later.
- The note is kept only on this computer until someone answers the sharing question, so a second computer will not
  see it until then.
- The answered weeks are dated by the household's first weekday at the time; changing it later can shift which
  weeks count as answered (as 0151 already notes for checks).
- **Not done yet, a later step:** a monthly "difference this made" result (VISION's outcomes, Lane B's
  `workbench/drafts/outcomes/`), answers drawn on the charts, answers used by later averages, Look (offering saved
  events near the date), and any other comparison.

## How hard it is to undo
Easy. Remove `ask` from Pet feeding's `compare` and the `compare_notes` table from `tables.toml` and `labels.toml`
(the table can stay; a later migration may drop it), `core/bars_question.py`, `web/bar_question_pages.py`,
`_compare_ask.html`, the include in `_compare.html`, the `ask` lines in `bar_compare_pages.py`, the blueprint in
`app.py`, the checker in `modules.py` and the question steps in `browser_check.js`. Saved answers stay in history.

## We should revisit this if
- Households read the notice as the program saying why, or as a reason to change feeding.
- Questions feel like nagging, or are never answered (then the thresholds or the run rule are wrong).
- Many answers are That doesn't look right: checking weeks needs to be easier.
- A second comparison or the outcomes screen is built: then move `ask` into core annotations (DESIGN 10.1).
