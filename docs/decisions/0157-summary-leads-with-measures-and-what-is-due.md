# 0157. The summary leads with the latest measure and what is due

- **Status:** Accepted
- **Date:** 2026-12-04
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
A pet's, person's or car's Summary now starts with what a household checks most: the latest weight or reading,
then anything due or overdue, then what is coming up. The fixed facts, such as kind of animal, breed and vet, come
after, under "About Luna". On a phone Luna's latest weight is now on the first screen without scrolling.

## What User 1 asked
"If I want to get example pets weight I have to scroll down to the keyed values way down the page." Decisions 0148
and 0156 brought the Summary to the top, but at 320×640 the weight still ended 734px down, under Kind of animal,
Breed and Vet.

## What we chose
The Summary card (`record_page.summary`, `form.html`) is read in this order, built from the same declarations as
0148, with no module named and no new key:
1. **Latest measures**: the newest value of each dots chart that links here (`chart`), with its change.
2. **Watched dates of the record itself** (`watch.expiring`, such as Vaccinations due by or Registration due),
   saying how far off they are. `summary()` now returns them as `watched`, apart from `facts`.
3. **Coming up**: the soonest watched dates of records that link here (`watch.coming_up`), as before.
4. **The list's own facts** (`labels.toml` `list`), under a small heading "About <name>" when anything came before
   them, then an item's worked-out line total. A private fact is still only a Show button (0123, 0134).

Checked in the three example households: a pet reads Weight, Vaccinations due by, Coming up, then kind, breed, vet;
a car reads Odometer showed, Registration or vehicle tax due, Coming up (service, insurance), then who to call; a
person reads Coming up (a renewal, a job), then Lives here, relationship and phone.

## Measured (Chromium, Garcia example, Luna at 320×640)
| | Before | After |
|---|---|---|
| Bottom of the latest weight line | 734px (off the first screen) | 488px |
| Summary top | 364px | 364px |

The browser check now fails if Luna's latest weight is not fully on the first screen at 320×640, or comes after
the list's own facts.

## Why we chose it
- It answers the feedback: the weight is what was being looked for, and the facts above it rarely change.
- Due dates are what needs acting on, so they sit straight after the measures, before anything fixed.
- It stays generic: the order is by kind of line, so every module and promoted draft gets it.

## What else we considered
- A per-table `summary` order key: more control, but every module would need it; the kinds of line already say
  what changes and what does not.
- Putting Coming up before the record's own watched date: the record's own date (a car's registration) is about this
  record, so it reads as part of it; linked records follow.
- Moving the fixed facts down into Details: the kind of animal or the vet is still useful at a glance on a wide screen.

## What this costs us (the downsides)
- The kind and breed, which say which pet this is, are now further down; the name in the heading still says it.
- A record's own watched date comes before a sooner linked one (a car's registration in 100 days before its service
  in 12 days).
- The Summary has up to two lists of facts and two small headings instead of one list.

## How hard it is to undo
Easy. Put the `watched` lines back into `facts` in `record_page.summary` and move the facts list back above the
measures in `form.html`.

## We should revisit this if
- People cannot tell which pet or car a page is for at a glance on a phone.
- A record's own due date that is far off pushes a sooner, linked one below the first screen.
