# 0270. The first questions lead to Home, with Set up my home offered as optional

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1), at User 1's request to fix the slow spots
  found in the 20-item trial
- **Builds on:** 0103 (Set up my home), docs/releases/M1.md (the 20-item trial of 16 December 2026)

## In plain words
After the first questions, the program now opens Home, where **Start here** offers the first thing to add, such as
something from the pantry. A short line at the top says setup is saved and that **Set up my home** (rooms,
cupboards and which rooms connect) is optional, with a link to it. Before, the first questions ended on Set up my
home, so someone who only wanted to record what they have met rooms and doors first and had to find the skip link.

**Decision (User 1):** the newcomer slow spots are minor and should be patched now (17 December 2026).

## What we chose
- Saving the first questions goes to `/?welcome=1` instead of `/set-up-home?welcome=1`, whichever modules were
  chosen.
- Home shows one notice when `welcome=1`: "Setup is saved. Start by adding a few things you keep." When Household
  stock is on, it adds "Your rooms and cupboards can wait: Set up my home is optional, and it stays on Home and in
  Settings", with the link. The notice is not shown on later visits or while arranging Home.
- Set up my home is unchanged and still understands `?welcome=1`, so an old link or bookmark works.

## Why we chose it
- The trial's newcomer wanted to add pantry items; Start here already offers exactly that on Home.
- Rooms and storage spots help later (places for batches, the way-out sketch) but are not needed to add the first
  item; a place can be typed while adding stock.
- One link keeps the optional step one press away, so nothing is hidden.

## What else we considered
- Keeping Set up my home next with a bigger Skip button: still puts a choice before the first useful step.
- Asking on the last question which to do next: one more question for everyone.

## What this costs us (the downsides)
- Fewer households may set up rooms early, so batches and the way-out sketch may have fewer places at first.
- Home has one more conditional line to keep in step with the Start here card.

## How hard it is to undo
Easy: point `setup_save` back at Set up my home and remove the notice from `home.html`.

## We should revisit this if
- Hands-on testing at M2 shows people looking for where to put rooms first, or most households never open Set up
  my home.
