# 0413. Needs attention is grouped by urgency, with one thing to look at first

- **Status:** Accepted
- **Date:** 2026-12-30
- **Decided by:** User 1 (finding 18 of [the connector test](../plans/connector-test-recommendations.md): group by overdue, this week and later, keep routine chores separate, and make the most important item obvious); Claude for the rule, the order and which lists count as what (delegated)
- **Builds on:** 0072 (watch rules), 0179 (This week at a glance), 0410 (late orders), 0412 (getting low)

## In plain words
Needs attention was one long list by kind. It now says what to look at first, then what is overdue, what is due this week
and what is running low. What can wait is folded, and routine chores are apart.

## Decision
- **Look at this first** is one item, by a fixed rule the page states, never a guess: an important thing overdue; anything
  else overdue, late orders included; water below its aim; an important thing due this week; anything else due this week;
  what is running low; then an overdue chore. Within each, the longest overdue or the soonest due.
- **Important** lists are home safety checks, first aid kit checks, pets' treatments, vehicle registration and insurance, and
  bills and policies. A list says so with `important = true`.
- **Chores** are Routines, Home care jobs and Garden jobs (`chore = true`). They are never folded, and the count at the top
  says how many are overdue.
- **This week** is today and the six days after, as on This week at a glance.
- **Later** is folded, with its count. Each group's count is at the top and leads to it.
- **Home's card** starts with the same first thing, and says Overdue for what has passed. Water keeps its own card there.
- **A connection** gets `when` and `chore` on each line of `expiring`.

## What this costs us (the downsides)
- The rule cannot know a household: an expired jar can come before a bill due tomorrow.
- A household always below its water aim sees water first whenever nothing is overdue.
- The first thing is also in its own group, so it is on the page twice.

## How hard it is to undo
Easy: nothing is stored for it.
