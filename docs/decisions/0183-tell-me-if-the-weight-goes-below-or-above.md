# 0183. "Tell me if the weight goes below or above": the first household rule

- **Status:** Accepted
- **Date:** 2026-12-10
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0145 (what counts as a health list), 0165 (weights in kg or lb, never converted), 0171 ("Do you know
  why?" on Food and weight), 0140 (sharing choices), 0141 (no fraud-grade details); `docs/DESIGN.md` 5.1 (watch views)
- **Acts on:** Lane B's `workbench/drafts/rules_alerts/` (PLAN.md, NOTES.md), cut down to one checked rule

## In plain words
On a pet's page a household can now fill in "Tell me if the weight goes below" and "...above", either one or both, in
kg or lb. When the pet's latest weigh-in is outside a number they chose, Needs attention (and its card on Home) shows
one plain line with the real numbers: "Rex weighed 9.1 kg on 03/12/26, below the 9.5 kg you chose." It never says what
a weight means or what to do. One line is shown for a crossing, however many weigh-ins follow; it goes when a later
weigh-in is back inside; **Stop telling me about this one** hides it until the weight comes back inside and crosses
again, with **Undo**. There are no counts or streaks.

## What we chose
1. **The household's choice lives on the pet.** Pets migration 0003 adds `weight_below`, `weight_above`,
   `weight_watch_unit` (kg or lb, starting from the household's usual unit) and `weight_watch_stopped` (written only by
   the Stop button). They are on the pet's form; nothing is prefilled and no number is suggested.
2. **A declared rule, checked at load.** `[tables.pets.weight_watch]` names the weigh-in list, its pet link, day,
   weight and unit, and the four pet columns; `core/modules.py` refuses anything that is not a link to this table,
   a date, a decimal, a kg/lb choice or a text column, or that is private. A module cannot hand the rule a table name,
   a formula or a unit from a browser or helper.
3. **What is compared.** `core/weight_watch.py` reads only accepted, undeleted weigh-ins of that pet, ordered by day,
   and looks at the latest. Below means strictly under the lower bound, above strictly over the upper one: exactly on a
   bound is inside. No weigh-ins, no bounds, or a latest weigh-in inside gives no line.
4. **Episodes.** An episode is the run of latest weigh-ins on the same side of the same bound. One line per episode,
   named by `side:bound unit:first day`. A weigh-in back inside ends it; a later crossing is a new episode. Stop saves
   that name on the pet (with history), so a changed bound, or a new crossing, is told again. Undo clears it only if it
   is still that crossing. A stale page or made-up name stops nothing.
5. **Units.** A weigh-in in the other unit is converted exactly (one lb is exactly 0.45359237 kg; fractions, no float
   rounding), then compared. The line says both: "Rex weighed 20 lb (about 9.07 kg) on 03/12/26, below the 9.5 kg you
   chose." Only a converted figure is rounded (two places, said as "about"); the household's own numbers keep all their
   places. If the unit cannot be compared (the bounds have no unit, or a weigh-in is in something else) the line says
   so, "cannot be compared", and nothing is converted by guess; a weigh-in saved with no unit is kg, as 0165 says.
6. **Words.** One sentence of numbers: who, what they weighed, the date as the household writes dates, below or above,
   the bound they chose. A test checks the lines for advice and conclusion words. The section is called "Weights you
   asked about" and sits above Running low on Needs attention; the Home card counts it as "to look at".
7. **Privacy.** Pet weigh-ins are an ordinary list (0145 marks only treatments, treatments given and vet visits as
   health), so the bounds and the line are ordinary too: they follow the Pets list's sharing choice and add nothing
   a closed list would hide. A test asserts that neither the pets list nor weigh-ins is `health` or `private`, so if
   that ever changes the watch must be revisited. The bounds are numbers; no free text is added (0141).
8. **Helpers.** The line is not in the helper API's `/attention`; a helper can only suggest a change to the bounds
   through Review like any other pet detail.
9. **Not done, on purpose:** no notification, quiet hours, rule builder, percentage or "over a month" rule, other
   measures, or second rule type. Existing Stock minimums and due dates are untouched and not duplicated. This does not
   repeat 0171: that asks "do you know why?" about a change across complete weeks; this only says a latest number is
   outside a bound the household set, and asks nothing.

## Why we chose it
- It is the smallest rule that is honest: a household's own number, a recorded value, exact arithmetic, no inference.
- Keeping the choice on the pet means it has a form, history, Undo, export and backup with no new core table.
- A declaration checked at load keeps Lane B's rule that the engine accepts only reviewed sources and units.

## What else we considered
- **Lane B's "10% lower than a weight about a month ago".** Needs a pair-selection policy and a window; it is the
  later rule once households use this one and say what they want.
- **A general My rules screen and rule store.** Right if rules multiply; far too much for one rule.
- **Converting every weigh-in to kg before comparing.** Hides the unit the household typed; the line shows both.

## What this costs us (the downsides)
- A household that never sets a number sees nothing, so the feature is easy to miss.
- Two pets with one number each is all it can do; a pet that grows (a puppy) needs the number changed by hand.
- Dismissal is per crossing, so a weight that hovers around a bound will be told again each time it crosses.
- A weigh-in typed in the wrong unit is compared as typed; the line shows the unit so it can be spotted.
- The Home and Needs attention pages now do one more query per pet that has a bound.

## How hard it is to undo
Easy. Remove `weight_watch` from Pets' `tables.toml`, labels, `core/weight_watch.py`, its page file, the template and
app lines, the checker in `modules.py` and the test. The four columns can stay (a later migration may drop them).

## We should revisit this if
- Households find the line alarming or read it as advice, or want it to say more.
- People set a bound and forget it for a growing pet.
- A second measure (food, a vehicle's mileage) wants the same rule: then generalise the declaration.

## Open questions for User 1
1. Should a household also be able to say "tell me if it drops by X% in a month", as Lane B's draft proposed, or is a
   fixed lower and upper number enough?
2. Should the line show on Home as well as on Needs attention (it does today), or only on Needs attention?
3. When a weight crosses back and forth around a bound, should the household be told each time (today), or only once
   until they say so?
4. Should a pet's page also show the line, next to its weights, or is Needs attention enough?
5. Is the word "chose" right ("the 9.5 kg you chose"), or would "set" or "asked for" read better?
