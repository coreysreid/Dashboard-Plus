# 0406. The household chooses how food is categorised

- **Status:** Accepted, built 30 December 2026
- **Date:** 2026-12-27
- **Decided by:** User 1 ("Let them choose those three seem like good recommendations", 27 December 2026); Claude for how it is done (delegated)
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
- The choice is kept on each computer. A household that syncs chooses the same on each; the finer categories themselves sync.

## How it was built
- Food keeps its old key (`pantry`), so nothing saved, imported or sent by a connection had to change.
- The two finer ways are two columns of Stock items, `food_group` and `food_type`. `used_when` in `tables.toml` ties each to
  the household's choice: the one not chosen is not asked, shown or offered, and keeps what was saved in it.
- The types are: fruit and vegetables; meat and fish; dairy and eggs; bread and bakery; grains, pasta and cereal; tins and
  jars; baking, herbs and spices; sauces, oils and spreads; snacks and sweets; drinks; ready meals; baby food; other food.
- Settings, How food is sorted, holds the choice. Sort food lists what is not sorted yet, to do many at once; each is an
  ordinary change with its line in History.

## How hard it is to undo
Easy before it is built. Afterwards, the finer categories stay in the data, so the choice could be taken away safely.
