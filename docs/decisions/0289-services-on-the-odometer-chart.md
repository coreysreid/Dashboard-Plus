# 0289. A vehicle's services marked on its odometer chart

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0111 (vehicle running), 0251 (Record it done and Services done), 0288 (entries marked on a record's charts)

## In plain words
A vehicle's odometer chart now marks each service or check done on its day, as a numbered dotted line, and lists it
under the chart as **Also on these dates**: "Service or check done", the date and an Open link. It never says which
service it was, its notes or what it cost. Seeing services beside the distance driven is easier than reading the
service list.

## What we chose
`chart_event`'s `per` may now go one step through a list of the same module, written like `"service.vehicle"`: the
first part a required link of this list, the second a required link of the list it points at. Services done
declares `per = "service.vehicle"`, `when = "done_on"` and `words = "Service or check done"`. The chart reads a
done entry only when both it and its service are confirmed and not deleted. Vehicles goes to version 1.2.0.

## Why
User 1 wants to see the data, and graphing comes first in the plan. Decision 0288 named a vehicle's services as the
next entries for charts. A service done links to its service, not straight to the vehicle, so one step through is
needed.

## What else we considered
- **A vehicle column on Services done.** It would repeat what the service already says and could disagree with it.
- **Any number of steps.** One step covers every list in the shipped modules; longer chains are harder to check and
  explain.
- **Naming the service on the chart.** Names like "Timing belt" are useful, but the words would then come from what
  was typed, and the chart's rule is the module's own words only.

## Downsides
- A busy service year adds many marks to one chart; each is numbered and listed.
- A service done with no entry written is not marked, and no mark only means none was recorded.

## How hard to undo
Easy. Remove the declaration, or the one-step form; nothing is stored.

## Revisit if
- A list needs two steps to reach its record.
- Households ask to see which service on the chart.
