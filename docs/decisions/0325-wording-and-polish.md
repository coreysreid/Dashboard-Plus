# 0325. Wording and small polish

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (the four items); Claude (the build, delegated by User 1)
- **Builds on:** 0198 (one wording for every empty list), 0183 (Tell me if the weight goes below or above), 0101
  (Review keys), 0322 (a household choice in Settings)
- **Amends:** 0183's wording ("the 9.5 kg you chose" becomes "the target weight of 9.5 kg"), 0198's empty week

## In plain words
Empty places now all say "Nothing in <name> yet." An empty week says "Nothing due this week. Things to do shows
later dates." A pet's weight line reads "Rex weighed 9.1 kg on 03/12/26, below the target weight of 9.5 kg", and a
pet can have a target weight with a percent either side of it. Settings can turn Review's one-letter keys off.

## What we chose
**Decision (User 1, 20 December 2026):** "one 'Nothing in ... yet.' wording on every page"
**Decision (User 1, 20 December 2026):** "empty week 'shipped wording plus a pointer'"
**Decision (User 1, 20 December 2026):** "weight wording 'below target weight'"
**Decision (User 1, 18 December 2026):** "percent weight rule 'a good option'"
**Decision (User 1, 20 December 2026):** "Review keys 'add an off switch'"

Project decision: the examples and exact wording below come from the backlog's summary of these answers (Set up my
home, Helpers, My views and Money's pages say "Nothing in ... yet."; an empty week says "Nothing due this week. Things
to do shows later dates."; a weight reminder reads "Rex weighed 9.1 kg on 03/12/26, below the target weight of
9.5 kg").

1. **One empty wording.** Set up my home (rooms and areas, each room's storage spots and connections), Helpers, My
   views (the list, a view's panels, the add page) and the Exit sketch's rooms say "Nothing in <that list's own name>
   yet." Each keeps its own name and its follow-on sentence. Money's pages are the Money builder's and are not changed
   here. Pages that say something different on purpose (nothing due, nothing recorded for one record, a chart with no
   data) keep their words, because their meaning is not "this list is empty".
2. **The empty week** on Things to do says "Nothing due this week. Things to do shows later dates." with Things to do
   linking to its page. With one list chosen under Show, the words that name that list stay.
3. **Weight wording and the percent rule.** A weight line now says "<name> weighed <weight> on <date>, below|above
   the target weight of <number> <unit>", dates in the household's own format, nothing converted away (a weigh-in in
   the other unit still shows both). The existing "goes below" and "goes above" numbers use the same words. A pet also
   gets an optional **Target weight** and **Tell me if it is this many percent away from the target** (0 to 100): the
   line appears when the latest weigh-in is more than that percent under or over the target; exactly on the edge
   says nothing. Both must be given. It is declared as `target` and `percent` in the pets `weight_watch` rule and
   stored in two new columns (migration 0006). The words never say overweight, underweight, healthy or obese, and
   the pet's weight stays private by the existing health rules.
4. **Review keys off switch.** A household choice, `review_keys` (on or off), in Settings beside the other household
   choices; on by default. Off hides the line that lists the keys and no key does anything on Review; the buttons,
   and ticking a group or counting ticked rows, still work.

## Why we chose it
- It is what User 1 asked for in these words, and a person learns one empty wording once.
- A household that finds the keys in the way, or presses them by accident, can turn them off without losing a button.

## What else we considered
- Making the percent a change since an earlier reading: the build uses a target weight because the wording User 1
  chose names the target. Change since an earlier reading would be a separate rule.
- Dropping the script when keys are off: it also ticks a group together, so only the key handler is skipped.

## What this costs us (the downsides)
- Two pet columns more. A percent rule needs both numbers, so a half-filled form does nothing, silently.
- Some empty places keep older wording until their own pieces ship (Money's pages; the Exit sketch's printed drawing).

## How hard it is to undo
Easy. The wording is plain text, the setting is one stored value, the new columns can be left empty.

## We should revisit this if
- A household asks for a change-since-last-weigh-in rule, or finds the half-filled form confusing.
