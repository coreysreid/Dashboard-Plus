# 0406. The household chooses how food is categorised

- **Status:** Accepted, not built yet
- **Date:** 2026-12-28
- **Decided by:** User 1 ("Let them choose those three seem like good recommendations", 28 December 2026); Claude for how it is done (delegated)
- **Part of:** [the connector test plan](../plans/connector-test-recommendations.md), question A (finding 21)

## In plain words
"Pantry" is the only food category today, so frozen meat is filed under Pantry. Each household will choose how it sorts
food: one Food category, three (Fresh, Frozen and Dry), or by type of food.

## Decision
- **Three ways, chosen by the household** in Household stock's settings:
  1. **One Food category.** The place says fridge, freezer or pantry. This is what a household has until it chooses.
  2. **Fresh, Frozen and Dry food.**
  3. **Types of food,** such as meat, vegetables, grains and tins.
- **One choice for the whole household,** not one for each person, so everyone sees the same categories.
- **Changing it never loses anything.** Places, amounts and history stay. Going to one Food category keeps the finer
  category underneath, so going back brings it back.
- **Nothing is guessed.** An item with no finer category yet shows as Food, not sorted yet, until a person sorts it.
- Items in Pantry today become Food. Categories that are not food (such as Water, First aid and Cleaning) do not change.
- A connection is told which way the household uses, and offered only those categories.

## Limits
- A household cannot make up its own food categories in this version.
- The list of food types is settled when this is built.

## How hard it is to undo
Easy before it is built. Afterwards, the finer categories stay in the data, so the choice could be taken away safely.
