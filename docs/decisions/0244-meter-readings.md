# 0244. Meter readings in Utilities

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0099 (Utilities), 0109 and 0214 (dots charts), 0111 (odometer readings), 0130 (timelines), 0137
  (Bring in earlier entries)

## In plain words
A household could record where each meter is, but not what it showed. Now Utilities has **Meter readings**: the
day, the service (such as Home electricity), the number on the meter and its unit (kWh, m³, kL, L, MJ or units).
The service's page draws them as dots joined by a line and says in words how much the meter went up since the reading
before and since the first one, such as "up 180.25 kWh, from 12150 kWh to 12330.25 kWh", and about how much a day
that was on average. A lower reading or another
unit asks **Go back** or **Save as entered** first, and old readings from a spreadsheet can be brought in at once.

## What we chose
1. **The odometer's pattern, declared.** A `chart` of kind dots per service, the same gentle
   `confirm` checks (lower, a different unit), a `timeline` with the change between readings, and `bring_in`.
2. **Fitted scale and a line.** A meter's number is large and its change small, so a scale from 0 would show a flat
   row of dots; the axis says where it starts.
3. **Units as the meter shows them, never converted.** Only readings in the latest unit are drawn, as for odometers.
4. **An average a day, and no cost or "too much".** Under the change since the reading before, a running total says
   "That is about 11.27 kWh a day on average over those 16 days, not the amount on any one day": plain division of
   two numbers someone wrote down, only when it went up between two different days. Tariffs, estimated reads and meter swaps make anything more a guess; the caveat says these are not the
   provider's figures or a bill.
5. **Never offered to Analysis.** A meter only climbs, so it would "shift" and line up with anything over time.
   A dots chart may now say `running = true`, and Analysis and Noticed in your records leave it out, as they leave
   out an odometer marked running by its Fuel and distance compare.
6. **Not private.** A meter's number says little about a household beyond what the bill shows, and the chart needs
   a non-private column; notes stay a plain short text, as for odometer readings.

## Why
User 1 wanted the dashboard to feel less like a spreadsheet and to see changes over time. Energy and water use is
one of the few things every household can track with a photo of a meter, and decision 0099 left readings for later.

## What else we considered
- **Usage per week or month as bars.** Needs readings spread across days and a rule for gaps; a later stage if
  households ask, like Fuel and distance (0197) did for odometers.
- **A separate module.** Readings belong to a service that already lives in Utilities.
- **Linking readings to the Home layout meter.** A service is optional on a meter, and households think in services.

## Downsides
- Decimal readings are shown without a thousands separator (12330.25), as other decimals are.
- A meter swapped for a new one starts lower; the gentle check asks, and the household can add a note.

## How hard to undo
Moderate. Remove the declaration and labels; the table stays (a released migration), like any retired list.

## Revisit if
- Households ask for usage per week or month as bars, or the provider's own figures become importable.
