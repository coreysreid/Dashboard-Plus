# 0246. Meter readings in the example households

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0192 (the Nguyen example), 0244 (meter readings)

## In plain words
Meter readings (0244) had no example, so a demo showed an empty chart. Now every example household has a few
readings for its one service (a few months of electricity for the Smiths and Garcias, water for Sam Taylor), and the
Nguyen household has four years of monthly electricity readings, so the service's page shows a long line, the change
since the reading before and the average a day.

## What we chose
1. **A few hand-written readings in the three small examples,** each a month or two apart, always going up, in the
   unit its meter shows (kWh or m³), the latest a few days before today.
2. **Four years in Nguyen, generated last.** `tools/make_demo_household.py` adds a Home electricity service with no
   provider, contact or meter place, and one reading every 30 days, about 11 to 17 kWh a day. It is drawn after every
   other record, so the same seed gives every earlier record exactly as before.
3. **No pattern by season.** The example dates count back from the day it is loaded, so a summer peak would land in
   a different month on every load; a steady random amount avoids pretending.

## Why
A household deciding whether to record its meters, and a person checking the chart, needs to see one with readings
in it. The Nguyen example exists for long histories (0192).

## What else we considered
- **Screenshots of the meter chart.** Left for the next screenshot run, which needs a browser not available here.
- **Seasonal amounts.** Not honest with relative dates (choice 3).

## Downsides
- Nguyen grew by about 50 records and one module, so loading it takes slightly longer.

## How hard to undo
Easy: remove the rows and the generator lines, and run the generator.

## Revisit if
Examples move to fixed dates, which would make seasonal amounts honest.
