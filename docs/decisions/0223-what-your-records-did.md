# 0223. What your records did: one month on one page

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.4 (the monthly screen "What your records did for you" and "Was this useful?"), 0185 and
  0216 (Month by month and a month against the one before), 0221 (Noticed in your records), 0222 (wins the household
  writes down)

## In plain words
A new page, **What your records did**, linked from Home and Month by month, shows one month at a time, last month to
start with. It lists the wins the household wrote down that month, adds up their amounts only where the unit is the
same, gives each Month by month count with the month before beside it once both are whole and counted, and links to
Noticed in your records. It ends with **Was this page useful? Yes / No**, one answer a month, kept on this computer.

## What we chose
1. **One month, last month by default.** `?month=2026-09` moves to another month, never after this one; Earlier and
   Later step one month. A month still going on is shown, but never set against the month before.
2. **Wins as written, totals only within one unit.** Units are matched as typed, ignoring case and spaces ("AUD" and
   "aud" are one unit, "AUD" and "$" are not); an amount with no unit is never added; a total needs at least two wins.
   This loosens 0222's "no totals yet" only this far.
3. **Counts reuse Month by month.** The same "Not counted yet" words, the same rule for comparing, in counts only, and
   each count links to its section on Month by month. Wins are listed, not counted twice.
4. **Was this useful, kept locally.** One answer a month in a setting, which a later press changes. Only "yes" or "no"
   is kept: no content, nothing sent anywhere. A later Usefulness report (DESIGN 10.4) can count them.

## Why
User 1 felt the program read like a spreadsheet. DESIGN 10.4 asks for a monthly screen that answers "was it worth my
time?". Putting the household's own wins beside the counts it already keeps does that without the program claiming
anything for them.

## What else we considered
- **Metrics with a direction and baselines** ("food waste is down"). Not built yet, and DESIGN says nothing is shown
  until two full periods; counts against the month before are the honest part available now.
- **Days of cover against target and items rotated before expiry.** Need Stock measures that are not declared yet.
- **Converting units** (minutes to hours, dollars to cents). A guess about what the household meant; left out.
- **Checking every measure for Noticed on this page.** Slow over a year of records; a link is enough.

## Downsides
- A household that types "$" on one win and "AUD" on another sees two separate totals.
- Only Month by month counts appear; the richer monthly screen in DESIGN is still to come.
- Usefulness answers are kept but not yet used anywhere.

## How hard to undo
Easy. One page, one small file, one setting; nothing else stored.

## Revisit if
- Metrics with a direction or a Usefulness report are built (DESIGN 10.4).
- Households ask for units to be matched more loosely, or for a year at a glance.
