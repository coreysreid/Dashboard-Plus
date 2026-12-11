# 0188. Seasonal checklists under This month: by country and season, off until switched on, done for this season with Undo

- **Status:** Accepted
- **Date:** 2026-12-11
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Lane B's seasonal checklist draft is now in the program, with Routines. On **Things to do → Seasonal
checklists** a household sees the short lists written for its country: in Australia, **Before summer** and
**Before cyclone season** (September to November); in the United States, **Before hurricane season** (March to
May), **Hot weather** (June to August) and **Before winter** (September to November); in the United Kingdom,
**Before winter** (September to November). Each list is off until the household switches it on. Once on, it
shows under **This month** only in its season, each item in plain words with a link to a national source
beside it where there is one, and a **Done for this season** button. A tick says "Done for this season on
14/10/26", **Undo** takes it back, and next season every item starts fresh. Switching a list off hides it and
keeps its ticks. Nothing here is a forecast, a score or a "ready" verdict.

## What we chose
- **Built on 0107, not beside it.** The lists appear as a **Seasonal checklists** section on the existing This
  month tab, with the same row layout, button styles, "Undo straight after" notice and return-to-Things-to-do
  rule (a press only ever returns to `/to-do/month` or `/to-do/seasonal`). 0107's own revisit note expected
  this draft to land under This month. No routine record is created for a seasonal item: a checklist item has
  no date of its own, so it is not a due-date task and does not enter Today, This week or This year.
- **Content in the Routines module**, as `modules/routines/seasonal.toml` (`schema = 1`, sources with title,
  https link and checked date, checklists with key, country, season, title, about and items). It is checked
  when the module loads (`core/seasonal.py`); a mistake is a module problem in plain words, like
  `prompts.toml`. Switching Routines off takes the lists away. Another module could ship its own file later.
- **Country decides the lists and the half of the world.** The household's country (Settings) picks the
  lists; a country with none gets none, and a neighbour's list is never offered or accepted. Seasons are
  meteorological (three whole calendar months) and swap over the equator: spring is September to November in
  Australia, New Zealand and South Africa, March to May in the United States, Canada, Ireland and the United
  Kingdom. A season that starts in December keeps one name through January and February.
- **Offered, not forced.** Every list starts off (`seasonal.on`, a household setting). This month shows a
  link to the lists for the household's country, and the lists only after a person switches one on.
- **Done for this season** is one row in a new core table, `core__seasonal_ticks` (core migration 0017):
  the item, the season's first month ("2026-09"), the household's day, when it was pressed, and `undone_at`.
  Undo sets `undone_at` and keeps the row as history. A second press of Done or Undo changes nothing; a page
  left open past the season's end, or a list switched off meanwhile, saves nothing and says so.
- **National sources only.** Every name and link is national: the Bureau of Meteorology, NOAA, the National
  Weather Service, the CDC and the Met Office. The draft's state examples (a state fire service and a state
  emergency site) are dropped; where advice differs by place an item says "your state or local emergency
  service" or "your local authority". A test keeps a list of state, territory, county, city and regional agency
  words out of the shipped files.
- **Plain words, our own.** Every item is a short paraphrase of the draft's questions ("Check you know where
  the bag you would take with you is kept"), with no copied text, no medical advice, no amounts and no fear
  words (a test checks a list of them, and "safe", "ready" and "risk" too). The cyclone and hurricane lists say
  they are only for homes those storms can reach, and that a storm can still come outside the season.
- **Helpers:** as with Things to do, there is no helper address. Only a person on this program's pages
  switches a list or ticks an item (`said_by` can only be 'person'); helpers keep the ordinary record rules.

## Why we chose it
- The task asked for the lists to be chosen by country with the hemisphere from the country, offered not
  forced, and ticked for the season; a setting and one small history table do that without new record types.
- Keeping the lists in a module file keeps the core free of topic words, as with prompts and drills.
- Dropping state and regional names protects the project's rule against naming where the household lives.

## What else we considered
- **A Routines record per item** (Mark done with a yearly repeat). Rejected: it would put seasonal items in
  Today and This year as due dates, ask for a next date each time, and fill the household's own Routines list.
- **"Look at this question" with no tick** (0107's note). Rejected because the task asks for a tick per
  season with Undo; the tick is the household's own note, never a safety verdict.
- **The draft's hazard and record links** (Stock water, Home layout exits). Left for later: Home layout's
  equipment and exits are not all shipped, and the draft itself says a linked record must never look like a pass.
- **Choosing the season from the household's state or a forecast.** Rejected: it would need regional data the
  de-identification rule keeps out, and the program has no network access to forecasts.

## What this costs us (the downsides)
- A list's months are fixed by season, so a household whose local season differs (a northern cyclone area,
  an early fire season) sees it when its months come, not when its own season does. The words say to follow
  local advice, but the timing is only a cue.
- Australia's **Before summer** list has no source links: the only national Australian page in the draft is
  the Bureau of Meteorology's cyclone season page, and this session could not reach any source to re-check new
  ones. Its fire item points the household to its state or local emergency service instead.
- The source links carry Lane B's check date (17 November 2026). They were not re-checked for this promotion
  because the sources could not be reached from here; pages move, and a broken link only shows when pressed.
- Ticks are not linked to a person or to any record; they say when, not who.
- One more core table and setting. Ticks travel nowhere: the table is not in the sync change log or the export.

## How hard it is to undo
Easy. Remove `seasonal.toml`, `core/seasonal.py`, `web/seasonal_pages.py`, the two templates and the section in
`checklist.html`. The `core__seasonal_ticks` table can stay unused in old databases; nothing else reads it.

## We should revisit this if
- Households in one country ask for different months (then a list could take its own months, or the household
  could move them).
- A national Australian source for fire and heat is checked and agreed (then link it, see question 2).
- People want to know who ticked an item, or a printed version.

## Open questions for User 1
1. Should seasonal ticks travel to your other computers and be in Export my records? For now they stay on this
   computer only.
2. For Australia's Before summer list, may we link national pages such as the Bureau of Meteorology's warnings
   page and the Australian Warning System once someone re-checks them? For now those items have no link.
3. Are the months right for your household (Before summer and Before cyclone season from September to
   November; Before winter from September to November in the north)? Would you rather choose the months?
4. Should New Zealand, Canada, Ireland and South Africa get lists, or stay without any until national sources
   are checked?
5. Should This month say who ticked an item, or is the date enough?
