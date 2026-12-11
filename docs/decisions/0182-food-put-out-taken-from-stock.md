# 0182. Food put out can be taken from Stock, by choice

- **Status:** Accepted
- **Date:** 2026-12-10
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
A household can now say, food by food, which Stock item a pet food comes from: "Example dry dog food comes from
the Example dry dog food bag in Stock". Nothing is linked at first. Once a food is linked, saving food put out as
that food stops before saving and asks: **"Take 0.12 kg off Example dry dog food in Stock? (120 g is 0.12 kg)"**,
with **Save and take 0.12 kg from Stock** and **Save without taking from Stock**. Only the same unit, or grams and kg,
or ml and litres, is ever taken; a scoop, a pouch from a bag counted in kg, or anything else is refused in plain words
and never guessed. Changing or deleting the feeding moves its own Stock out with it, once; Restore takes it again;
Undo puts it back; pressing Save twice takes it once. A feeding dated before any of that food came in says so and
takes nothing.

## What we chose

Built from Lane B's design `workbench/drafts/pet_food_stock/DESIGN.md` (batch 23 item 120), with a smaller first
slice.

**The household's choice.** Pet feeding gets a new list, **Food taken from Stock** (`stock_foods`: Food, as written
on feedings; Stock item it comes from; notes), empty at first and `suggestions = false`, so only a person adds one.
A Stock item's page offers **Take food put out from this item** and lists the foods chosen for it (`under`). A food
matches whatever capital letters are used; a second choice for the same food is refused. Pet feeding lists Stock under
`optional_requires` (decision 0115): with Stock off, the log works as before and nothing is asked.

**Asked on the same save.** Saving food put out, when its food is chosen and an amount is written, shows a question
above the form instead of saving (like the gentle checks of 0111): "Nothing is saved yet." and the words below.

| What is typed | What the question says | Buttons |
|---|---|---|
| 120 g, item counts in kg | Take 0.12 kg off Example dry dog food in Stock? (120 g is 0.12 kg) Food put out is not food eaten: what is left in the bowl is taken off too. | Save and take 0.12 kg from Stock · Save without taking from Stock · Go back |
| 1 pouch, item counts in pouches | Take 1 pouch off Example cat food pouches in Stock? | the same |
| 1 scoop, item counts in kg | Not taken from Stock: this feeding is in scoop and Example dry dog food counts in kg. These can't be converted exactly, so nothing is guessed. Record a Stock out yourself if you want to, or choose the same unit. | Save without taking from Stock · Go back |
| dated before any stock came in | Not taken from Stock: no batch of Example dry dog food had stock on 05/11/26, so nothing can be taken for that day. Check the day, or record the earlier Stock in first. | Save without taking from Stock · Go back |

The answer is bound to exactly what was asked (food, amount, unit, day, item): change the amount and it asks
again. The words say **put out**, never eaten.

**One Stock out per feeding.** "Save and take" saves the feeding and one Stock out (reason **used**, on the feeding's
own day, note "Food put out for Rex (120 g)") in one transaction. The feeding keeps a link to it (`stock_out`,
filled in only by the program: typing it, or a helper sending it, is refused). Its batch is chosen by Stock's own
rules, earliest use-by first and never a batch whose stock all came in later (0160); a dry run checks this before the
question is shown. The page then says **"Saved: 120 g put out for Rex. 0.12 kg taken off Example dry dog food (1.88 kg
left)."** with **Undo: put 0.12 kg back in Stock**. History on the feeding says "took 0.12 kg off Example dry dog food
in Stock (120 g put out)".

**No double taking.**
- The Save carries a one-use number; a second press of the same Save opens the feeding already saved and takes
  nothing more.
- Editing the feeding's amount or day changes its own Stock out (one net change, as 0053's adjusts already do); changing
  its food or unit so it no longer fits puts the amount back ("put 0.12 kg back in … : no longer taken for this
  feeding"). If Stock cannot follow (a day with no stock, too little left), nothing is saved and the form offers
  **Save, and put it back in Stock**.
- Deleting the feeding deletes its Stock out with it, so the amount goes back; **Restore it** brings both back and
  takes the amount again, or restores nothing and says why if Stock no longer holds it.
- The Stock out can't be changed or deleted on its own (only its notes), and can't be restored on its own: the
  feeding is the one place to change it.
- Undo is pressed once; a second press says "That was already put back, or the feeding changed since. Nothing was
  changed." The feeding itself stays.

**Declared, not named.** The rule is a `takes_from` section on Pet feeding's Food given (`link`, `choices`,
`choice_food`, `choice_item`, `food`, `amount`, `unit`, `when`, `reason`), checked by the loader and again once Stock
is loaded (the link points at a list with `adjusts`, the choices at the list it belongs to, the reason takes away).
The core (`core/takes_from.py`, `web/takes_from_form.py`) names no module. Pet feeding migration 0004 adds the link
column and the new list; Stock's tables are unchanged. "pouches", "scoops" and "pieces" now read singular for 1.

**A small fix found on the way.** The browser check's new step gave the Garcias' Luna feedings on two days, which
showed that a calendar's and a bars table's "See this day" links all had the same accessible name. Each now names its
day or period for a screen reader, as 0135 did for other links; the visible words are
unchanged.

## Why we chose it
- The household decides twice: once per food (off by default) and once per feeding (a press), so nothing is ever
  taken silently.
- Units are the riskiest part; exact conversions only, and plain refusals, keep 0111's "never convert on its own" and
  0163's "amounts keep their unit".
- One Stock out owned by one feeding makes edit, delete, Restore and Undo each move Stock exactly once, using the
  record service's existing transactions, cascade-with-root and restore paths (0050).
- A question on the same save is quicker than a Review row for a person at the bowl, and matches the gentle checks
  households already know.

## What else we considered
- **A checkbox on the form:** the food is typed free, so the form cannot know before Save whether it is linked,
  how much would be taken or whether the units fit; a question after pressing Save can say all three.
- **A Review row for every feeding:** safe but slow for something done twice a day; kept for helpers' suggestions,
  which still never take from Stock (see open questions).
- **The link on the Stock out (`serving`) with cascade, in Stock:** a link into an optional module may not cascade
  (0115), and it would make Stock name Pet feeding.
- **The household's own conversion ("one bag is 2,000 g") as Lane B suggested:** useful, but a second number to
  keep right; left as an open question.
- **Taking automatically once a food is linked:** refused by User 1's rule that nothing changes Stock unseen.

## What this costs us (the downsides)
- One more press on each linked feeding.
- A bag counted in bags, or a food measured in scoops, can't be linked usefully yet.
- After Change unit on the Stock item (0163), a feeding whose Stock out was saved in the old unit can't have its
  amount changed or be deleted until the household records a correction, the same limit 0163 put on any old entry.
- Food put out is not food eaten, so leftovers thrown away still count as used; a stocktake puts the count right.
- Possible-repeat questions (0110, 30 minutes) are still asked only on Review, not on the person's own form.

## How hard it is to undo
Easy. Remove `takes_from` from Pet feeding's `tables.toml` and nothing is asked or taken; Stock outs already taken
stay as ordinary "used" entries (their link column and the choices list can stay unused). Removing the code means
deleting `core/takes_from.py`, `web/takes_from_form.py` and their few calls in `records.py` and `pages.py`.

## Open questions for User 1
1. Should a household be able to state its own conversion once per food, such as "one bag is 2,000 g" or "one scoop
   is 80 g", so bags and scoops can be taken too? (Lane B's design suggests it; it is never worked out for you.)
2. When a helper suggests a feeding of a linked food, should accepting it on Review offer the same "take from Stock"
   choice? Today a helper's feeding never takes from Stock.
3. Should a manual Stock out "used" of a linked item ask "Feedings already take this off. Record this as well?"
   (Lane B's trap 1)? Not built yet.
4. Should Needs attention estimate "about 9 days left at the last 14 days' food put out", labelled as an estimate,
   once there are enough linked feedings? Not built yet.
5. After "Save and add another", the page now goes to the saved feeding (to show what was taken and its Undo) rather
   than a fresh form. Is that the right trade, or should the fresh form carry the notice?

## We should revisit this if
- Households turn the link off again because of the extra press, or ask to take without asking each time.
- Stock counts drift because people answer "Save and take" and also record the Stock out by hand.
- Many linked foods are refused for their unit: then the stated conversion (question 1) is needed.
