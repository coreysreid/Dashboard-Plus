# 0256. A slow drift noticed

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0221 (Noticed in your records), 0225 (its Home card), 0254 (Going up or down), 0255 (the direction
  under a chart)

## In plain words
Noticed in your records looked only for a shift: a day the level stepped up or down and stayed. A pet losing a
little weight every week never steps, so it was never noticed. Now each reading, such as a pet's weight, is also
checked for a steady rise or fall over the last 3 months. When one is clear, the page and the Home card list it
("Pepper: Weight · tended to go down over the last 3 months"), with the rate in words, "Do you know why?" and a link
to add a note, never a reason. **Not now** sets it aside until it turns the other way. If the same weights also show a
clear shift, the shift is asked about as before and the rise or fall is said under it, so nothing is asked twice.

## What we chose
1. **Readings only** (a dots chart Analysis offers, such as weigh-ins). Counts and totals such as food put out
   change with routines and with who writes things down, and their shifts are already noticed.
2. **The last 3 months**, the same window as Noticed's recent shifts and Going up or down's "The last 3 months",
   with 0254's test and guardrails: at least 20 days with a reading covering at least 28.
3. **Holm's correction over every reading checked for a drift**, a family of its own beside the shifts.
4. **One question per reading**: a clear shift in the same readings wins, and the drift is a sentence under it.
5. **Not now is kept by reading and direction** (`…@drift-down`), so a drift set aside is asked about again only
   if it turns the other way. Ask again undoes it.
6. The page and the Home card say "changes" instead of "shifts" when a drift is among them.

## Why
A slow weight loss is the change households most want caught early and the one a shift test misses. Using
Noticed's own place, budget of 3, Not now and Home card keeps one way of asking.

## What else we considered
- **"Could they be related?" about notes in the 3 months.** A drift has no day to be near, so any note would qualify.
- **Food put out and other counts too.** Many more checks, mostly routine changes, and more chance results.
- **One Holm family with the shifts.** It would make every existing shift harder to notice because readings were
  added.

## Downsides
- Two families of tests are checked, so slightly more chance results overall than one family would allow.
- A drift set aside stays aside while it keeps going the same way, even for months.
- Days next to each other are often alike, so the test is more confident than it should be (0254).

## How hard to undo
Easy. Remove the drift part of `found()` and its words in the two templates; nothing is stored but Not now keys.

## Revisit if
- Households set most drifts aside, or ask for food put out to be checked the same way.
