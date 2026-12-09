# 0165. The review's smaller leftovers: whole repeats, health words, kit places, pet weights in kg or lb

- **Status:** Accepted
- **Date:** 2026-12-04
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0091 and 0107 (repeats), 0109, 0111 and 0119 (charts and units), 0118 (way-out sketch floors),
  0137 (Bring in earlier entries), 0140 and 0145 (sharing choices), 0151 (food and weight), 0163 (newer actions,
  Change unit)
- **Acts on:** Lane B's all-module review, `workbench/reports/module_review_2026_12_01/` (SUMMARY.md, home_care.md,
  routines.md, medical.md, pets.md): the smaller findings 0160 to 0163 left open

## In plain words
A job's or routine's repeat is now a number and its weeks or months together, or nothing: half of one is refused
with plain words, and older jobs saved that way can still be edited. The routine form says to use general words for a
health task and to keep health details in People's Important details. A first aid kit marked "At
home" in a place the household left off its home's sketch (like the car), or a car kit in a room of the home, asks
once before saving. Pet weights can be kg or lb: each weigh-in keeps its own unit, older ones say kg, and nothing is
converted. Things to do already offers Record a check and Record it given; it is now tested. The Change unit page is
checked at phone width.

## What we chose

| # | Item | Choice |
|---|---|---|
| 1 | **Home care: half-filled repeats** (`home_care.md` 2) | A new column key, `goes_with` (in `tables.toml`), pairs two optional columns: both or neither. Home care and Routines declare `repeat_count` with `goes_with = "repeat_unit"`. A save that fills only one is refused on the blank one: "is needed with Repeat every. Fill in both, or leave both blank." It is checked when the record is new or either field changes, so an older half-filled job keeps its value, can have its name, notes and dates edited, and Mark done still works (no repeat is offered, nothing is guessed). The helper's Review and imports use the same create path, so they are refused the same way. The loader checks the pair names another optional column of the same table. |
| 2 | **Routines: health words** (`routines.md`, important) | The report's suggestion, as words only: the Task help now says routines show in lists, calendars, exports and to helpers, so use general words for a health task ("Morning tablets"), and to keep medicines and health details in People's Important details, where their sharing choice protects them (0140, 0145). The notes help says the same. Medicine doses is not named: a helper reads these words in its guide, and the guide never points a helper at that list (0138). Saving is never blocked and no words are checked. |
| 3 | **Medical: a kit's place agrees with where it is kept** (`medical.md` 2) | A gentle question before saving, as the report suggests: a new `confirm` kind, `when = "linked"`, compares this record's choice (`column`, `values`) with a choice of the record it links to (`link`, `reads`, `match`), read from that record or the nearest one it is inside. The only thing a Place says about being part of the home is its **Floor on the way-out sketch** (0118), whose help already says to leave off "a place that is not part of the home, like the car". So: **At home** in a place marked Leave off the sketch asks; **In a vehicle** or **Somewhere else** in a room on a floor of the home asks. A place with no floor says nothing. Go back, or Save as entered; the answer stands, so a confirmed At home kit still answers Home's "no kit at home" question. It asks when the choice or the place is saved or changed, not on every edit, and on Review too. |
| 4 | **Pets: weights in kg or lb** (`pets.md` 2) | Each weigh-in has a required **Unit**, kg or lb (Pets migration 0002); weigh-ins saved before say kg, which they had to be. The form starts with the household's usual unit, a new household choice `weight_unit` on Settings ("Pet scales usually show": pounds in the United States, kilograms elsewhere, until chosen). A weigh-in saved with no unit (a helper, an older file or tool) is kg, as before: `default = "kg"` beside `default_from` now means exactly that. The chart draws only the latest weigh-in's unit and lists the others as "Not drawn: recorded in kg, not lb" (0111's odometer rule); the timeline says a change only between two weigh-ins in the same unit. Food and weight (0151) compares only weigh-ins in the latest one's unit, says "Only weigh-ins in lb, the unit of the latest one, are compared. 7 in kg are left out; nothing is converted.", and lists every weigh-in in its week with its own unit. Bring in reads "21.3 kg" or "47 lb", a Unit column, or else the household's usual unit, shown as a Unit column on every row before anything is added (and part of what the page checked). The helper example sends the unit. |
| 5 | **Things to do: newer actions** | Checked first: Things to do already offers every action that adds a record from its row, so Record a check and Record it given were there since 0163 (0163's downside line was written before that was checked). A regression test now opens both from Things to do, saves with a next date, returns to Things to do with the notice and Undo, and the rows leave the list. No code change. |
| 6 | **Change unit at 320px** | `tools/browser_check.py` names Stock's Change unit page for the first item that holds some (`phone_pages`) in all three households, and the 320px sweep opens it first and fails if it did not open. |

## Why we chose it
- Every change is declared (`goes_with`, `confirm` `linked`, the Unit column, `weight_unit`), so the core names no
  module and other lists can use them.
- Nothing is guessed: no unit for a half repeat, no conversion of a weight, no verdict on where a kit is; the household
  answers, and older records keep their meaning.
- A gentle question, never a block, where the household may know better (a kit in a car parked at home).

## What else we considered
- **A keyword check on routine names for health words:** it would misfire on ordinary tasks, and the report asks for
  clear words, not a filter. A private routine needs its own design first, as the report says.
- **A "this place is in a vehicle" flag on Places, or linking a Vehicle to its places:** clearer, but a new question
  for every household and a change across Stock and Vehicles. The floor already says it for households that drew
  their sketch.
- **Converting pounds to kilograms on the way in:** rejected by 0111 and the review: a converted weight is not what
  was written down.
- **A weight with no unit takes the household's unit everywhere:** for helpers and older tools it would change what
  their kg meant; only the household's own form and Bring in, which show it, use the household's unit.

## What this costs us (the downsides)
- The kit question only works where the household chose floors on the way-out sketch; most kits will never be asked
  about. A car kit in a garage on the sketch is asked about, though it may be right.
- A household that switches from kg to lb sees its older weights left out of the chart and the comparison until it
  records enough in the new unit.
- Bring in without a unit takes the household's unit: right for most files, wrong for a file kept in the other unit
  unless the person reads the Unit column on the preview.
- An older half-filled repeat stays half-filled until someone changes it; it is not pointed out.

## How hard it is to undo
Easy to medium. Remove `goes_with` from the two tables, the two `[[tables.kits.confirm]]` blocks, or the routine help
words. For weights, remove the Unit column and `unit = "unit"`/`change_unit` from Pets and put back `unit = "kg"` on
the weight; the saved unit column can stay unused (every weight saved in lb would then read as kg, so check them
first).

## We should revisit this if
- Households ask the kit question on many right answers, or never see it (then a Place flag is worth its question).
- A household needs stones, or wants a reviewed conversion of older weights.
- Lane B finds another pair of fields that should go together.
