# 0151. Compare two things: food put out per week and a pet's weight

- **Status:** Accepted
- **Date:** 2026-11-28
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0109 (charts drawn on the server), 0110 (food put out, never eaten; the household's own day), 0111 (one
  unit at a time, nothing converted), 0119 (weights from zero, lines broken across gaps), 0124 (bars over time),
  0126 (timeline), 0140 (sharing choices), 0148 (cards on a record's page), 0149 (Arrange this page); Lane B's plan in
  `workbench/drafts/correlations/` (PLAN.md, NOTES.md and the invented Rex year)

## In plain words
User 1 asked: "can we check correlation between food eaten and weight loss?" A pet's page now has a **Food and
weight** card. It puts the food put out each week beside the pet's recorded weights: two charts on the same weeks,
grams in one and kilograms in the other, never on one scale. It says plainly that food put out is not food eaten,
that records moving together do not say why a weight changed, and that this is not feeding or medical advice. A
week counts only after someone in the household presses **Check as complete** for it. A week with nothing written
down says "No entries", never zero. Until there are at least 12 checked weeks and 6 weigh-ins over 12 weeks, it
draws nothing side by side and says what is still missing. It never gives a correlation number.

## What we chose
1. **No correlation number.** Lane B's plan says the first version computes no correlation coefficient, trend
   verdict, prediction or health alert, and no scatter plot (pairing a week's food with a weight measured on another
   day needs its own rule). So the answer to User 1's question is the two records side by side with honest words,
   and the count of weeks and weigh-ins it is based on.
2. **A generic `compare` declaration** on a table in `tables.toml`, checked when the module loads and naming no
   module in the code: `key`, `title`, `bars` (this table's bars that add up an amount for one subject by week),
   `with` (another list with a dots chart of the same subject, in one fixed unit; checked once its module is loaded),
   `confirm` (this module's list of checked weeks, its link and date) and four sentences with `{name}`: `explain`,
   `caption`, `closing` and `advice`. A private table, a private amount, money, a per-reading unit or a confirm list
   that helpers could fill in are refused in plain words. Applied once: Pet feeding's Food given beside Pets'
   Weigh-ins.
3. **Lane B's words, exactly** (with the pet's name): "Food put out is what you recorded placing in a bowl or giving
   as a treat. It does not say what Rex ate." / "These records happened in the same period. Food put out is not food
   eaten. This chart cannot tell why Rex's weight changed." / "The records moved in the same period; they do not tell
   us what Rex ate or why Rex's weight changed." / "Not enough complete weeks and dated weights to compare yet. Food:
   3 of 12 complete weeks; weight: 2 of 6 dated weigh-ins. Nothing is being counted as zero." / "Partial — not
   compared" / "No weigh-in recorded" / "Food entries continue after the last weight; there is no later weight to
   compare them with." Our own addition: "This is a record of what was written down, not feeding or medical advice."
4. **A week checked complete, inside Pet feeding** (module migration `pet_feeding/0002`, no core migration): a new
   list, **Weeks checked complete** (`pet_feeding.complete_weeks`: a pet and any day of the week), with
   `suggestions = false`, so no helper or spreadsheet can say a week is complete; seven entries are not the same as a
   complete week. **Check as complete** and **Take back** are pressed buttons in the table (POST with the session
   token, never an address); taking back deletes the record, which keeps its history and can be restored like any
   other. Being a list, it has its own sharing choice (0140) and is in the export. A week with no entries or still
   going on cannot be checked.
5. **What a week is** (`core/bars_compare.py`), in this order: no entries ("No entries"); still going on; something
   waiting on Review for it; not checked ("Partial — not compared", with its recorded subtotal and "entries on N of 7
   days" beside it); an entry with no amount; nothing in the chosen unit; or complete. Only complete weeks can be
   compared. Entries are placed on the household's own day as in 0110 and weeks start on the household's first
   weekday, as Things to do and the bars do. Nothing is stored, so an edit, delete, restore or take-back shows at once.
6. **The minimum, from Lane B, worked out from actual dates**: within the dates both the complete weeks and the
   weigh-ins cover, at least 12 complete weeks and 6 distinct weigh-in dates at least 12 weeks apart from first to
   last, with a weigh-in in the first and in the last third. Below it the card says the counts and what else is
   missing ("The weigh-ins need to cover at least 12 weeks from first to last; these cover 2 weeks."), and links to the
   food bars and the weights chart on their own. A deleted, rejected or waiting record never helps.
7. **The two charts** (`web/charts.py`: `WeekAxis`, `week_columns_chart`, `week_dots_chart`), drawn on the server
   with the same pieces as 0109 and 0124 (the SVG frame with its title and description, round axis steps from zero,
   the bar, dot, line, stripe and dashed-box styles already in `base.html`). Both share one week axis (same margins,
   same first and last day). Food: one column per week from zero, in the food's own unit; a partial week is striped,
   a week with no entries has only a dashed box. Weight: dots on their actual dates from zero, in kg, a thin line
   broken across more than six weeks. Each column and dot is a link to its table row. Other units (a treat counted
   in pieces) are said in the table, never added; **In g** / **In piece** links change the unit.
8. **The equal table** on the full page (`/compare/<table>/<key>?subject=&weeks=26|52&end=&unit=`): one row per week,
   headed Week starting, Feedings, Food put out (g), Food log complete?, Weigh-in date and weight (kg), Used in
   comparison?; half a year or a year, Earlier, Later, Up to today. On a phone each row becomes a card, as 0124's.
9. **Where it shows.** A "Food and weight" card on each pet's page after the bars (two columns wide once there is
   enough to draw), with its Skip to link; the table is on the full page. It is an ordinary card of 0149's arranged
   read view, with the stable key `compare:<list>:<measure>` (`compare:pet_feeding__servings:weight`), so a household
   can move it, hide it or change its width like any other card. Switched off, there is no card and no page
   (404); the records are kept.
10. **Privacy.** Neither compared list is private and the checker refuses a private one, so nothing here needs a Show;
    notes are never read. The card is worked out on this computer from its own records and nothing derived is
    stored or sent, so a list kept on this computer (0140) cannot reach another computer through it.
11. **Example data.** The Smith household's Whiskers now has 18 weeks of invented daily feedings (60 g, then 50 g),
    a few treats in pieces, a fortnight away with nothing written down, 15 weeks checked complete and 8 weigh-ins,
    written one entry per line. Rex is unchanged and stays below the minimum.

## Why we chose it
- It answers what a household can honestly learn from these records: the two side by side, with the gaps, and
  nothing more. A correlation number on weekly food put out and occasional weigh-ins would look precise and say
  nothing about what the pet ate, and Lane B advised against it.
- A person's check of a week is the only way to know a log is complete; seven rows are not proof, and a missing week
  is not a zero.
- Keeping the check inside Pet feeding avoided a core migration (another builder owns core 0012 this session) and
  gave history, sharing and export without new code.
- Reusing the chart pieces keeps one look and one set of print, dark and high-contrast rules.

## What else we considered
- **"Weeks with entries on N of 7 days" instead of a check:** smaller, but it would quietly treat seven entries as a
  complete week, which Lane B rules out. It is shown beside each week as information only.
- **One chart with two axes:** refused by Lane B and by the request; two scales on one picture suggest a link.
- **Reusing the horizontal bars of 0124 for the food:** their time runs down the page, so the weights could not share
  the axis.
- **A Pearson coefficient with its caveat:** left out, as Lane B's plan says.

## What this costs us (the downsides)
- A household has to press Check as complete for every week before anything is compared; a busy household may
  never reach 12.
- A check names "the week that includes" a day: if the household later changes its first weekday, an old check can
  cover a different week than the one checked.
- The card on a pet's page reads half a year of entries each time the page opens.
- One more declaration with nine settings to learn and keep checked; only one pair uses it.
- At 320px a year of weekly columns is thin; the table carries the detail.
- The "checked on" date is the day the record was made, by the computer's date.

## How hard it is to undo
Easy. Remove `[tables.servings.compare]` and `[tables.complete_weeks]` from Pet feeding's `tables.toml` and
`labels.toml` (the table can stay; a later migration may drop it), `core/bars_compare.py`, `web/bar_compare_pages.py`,
`_compare.html` and `compare.html`, the three chart functions in `charts.py`, the card in `pages.py` and `form.html`,
the blueprint line in `app.py`, the checker in `modules.py`, and Whiskers' rows in `examples/households/smith.toml`.

## We should revisit this if
- A household reads the two charts as one causing the other, or as a reason to change feeding, despite the words.
- Households never check weeks: a gentler way to confirm several at once may be needed.
- Another pair is wanted (doses and a reading, spending and a month): Lane B's table lists what each needs first.
- A household wants a scatter or a number: it needs an agreed rule for pairing a week with a weight first.
