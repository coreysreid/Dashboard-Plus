# 0373. Four modules are planned: mapping, meal plan, paper copies and fitness

- **Status:** Accepted (direction); nothing is built. Each module gets its own decision before it is started.
- **Date:** 2026-12-24
- **Decided by:** User 1 (direction); Claude (the notes under each module)

## In plain words
User 1 asked for four new areas. They are added to the plan, in the order of work already decided (logins, then sync, then phones, decision 0371). None is started ahead of that.

## What we chose
**Decision (User 1), 24 December 2026:**

1. **Mapping.** "Pin the maps question inside a mapping module. Where exit routes, safe spaces etc can be marked and printed for households. If bushfire approaching from west, we take road B and leave before the fire crosses this line on the map."
2. **Meal plan.** "I also want a meal plan module that integrates into the kitchen, medical and shopping list modules. Prepared can use meal plan modules to ensure calories are calculated correctly for people and basic macros are met."
3. **Paper copies.** "I would also like a 'paper/hardcopy module' where things that are digital can be made into forms. Physical prints of maps, checklists etc."
4. **Fitness.** "I would also like a fitness module. An accumulation of authors and resources that cover fitness, recovery, rehab, etc to the best of general information, there would need to be the typical not medical advice disclosure but I think an incremental training plan would be really easy to make a program for. [...] I did 4 reps of pull-ups, and now when I try on my second set and can barely get out of a dead hang. Next work out regress to rows and aim for 3 sets of 6. For example. Then they rate effort and the program adjusts again for the next work out. The algorithm is open and can be tweaked."

## Notes for each module (proposals, not confirmed)
- **Mapping.** Households mark exit routes, safe spaces and trigger lines (a line on the map that means "leave before the fire crosses this") and print them. The map source is chosen per service so it can change. Research User 1 ran on 24 December, kept here as background: tiles based on OpenStreetMap (OpenFreeMap, Protomaps) are free, need no key per person and allow offline use, so they suit a first version; paid services would bill the project unless each household supplies its own key; onX has no public programme interface; Google's terms do not suit offline use. Marks are the household's own information; no live location is stored (decision 0141 still applies).
- **Meal plan.** Ties into Stock (what is on hand), Medical (allergies and diets) and the shopping list. Preparedness reads it to check calories per person and basic macros. Calories and macros come from food data the household can edit (see the unit conversion answer in 0371).
- **Paper copies.** One place that turns digital items (maps, checklists, forms) into printable sheets, building on the existing print sheets and the printing choices in 0371.
- **Fitness.** A shelf of authors and resources on fitness, recovery and rehab, general information only, with a plain "not medical advice" notice. A small open training algorithm: each workout records what was done and an effort rating, and the next workout is set from that (the pull-up example: after a drop-off on set 2, regress to rows, 3 sets of 6). The rules are written in a plain file the household can read and change. Health details stay behind the password approval.

## Still to decide before building
Which map service first; whether Paper copies replaces or wraps the current print pages; whether the training rules live per person; and where each module sits in the order after sync.
