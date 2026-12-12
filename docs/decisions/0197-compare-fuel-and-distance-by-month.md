# 0197. Compare two things, second pair: a vehicle's fuel put in and distance between readings, by month

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0151 (compare two things, first pair: the `compare` declaration, a period counted only once a person
  checks it complete, no cause and no advice), 0162 (a checked period that changed needs checking again), 0111
  (vehicle running log: odometer readings in km or mi), 0165 (a unit per reading), 0124 (bars over time), 0140 and
  0145 (sharing choices, private and health lists), 0166 (what was paid for fuel lives in Money); Lane B's
  `workbench/drafts/correlations/` (PLAN.md "Other pairs, later", NOTES.md)
- **Amends:** 0111's "nothing here works out a distance travelled": only Fuel and distance puts the distance between
  two readings beside the fuel put in, inside a month a person checked as complete

## In plain words
A vehicle's page now has a **Fuel and distance** card, and the running log has a new list, **Fuel put in**: each time
fuel went into the tank, how much, and whether it was litres, US gallons or UK gallons. For each month someone in the
household has checked as complete, and that has two odometer readings, the card shows the fuel put in between the
first and last reading beside the distance between them, as **litres per 100 km** (or **miles per US gallon**, and so
on, in the household's own units). Any other month says why it is not compared, and with nothing to compare yet the
card says **"Not enough to compare yet"** with the real counts. It never says why the figures went up or down, never
gives advice, and never shows a missing month as zero.

## What we chose
1. **The vehicle pair only.** Lane B's plan lists other pairs (doses and a reading, spending and a month); the brief
   asked for one more non-health pair *if* a shipped list made it honest. None does today: Garden has no watering
   list, and Utilities keeps services, not usage or meter readings. Comparing utility usage with the season, or
   watering with jobs done, would need lists we do not have, so nothing else is declared.
2. **A new list, Fuel put in** (`vehicle_running.fuel`, module migration `vehicle_running/0002`): vehicle, when
   (date and time), amount, unit (L, US gal or UK gal, required, starting from the household's usual unit) and a
   short note. No price: what was paid stays in Money with its vehicle (0166), so this list has nothing private. It
   has month bars (Fuel put in per month, one unit at a time, nothing converted, like any bars) and a line on the
   vehicle's timeline. A helper may suggest a fill; it waits on Review and is never counted until accepted.
3. **The same `compare` declaration, extended, not a builder.** `[tables.fuel.compare]` uses 0151's keys (`key`,
   `title`, `bars`, `with`, `confirm`, `explain`, `caption`, `closing`, `advice`) plus `by = "month"` and
   `running = true` (the compared readings are a running total, like an odometer, so a distance is the difference
   between two of them). The check at load refuses: a private table, a private amount (bars with a hidden amount), a
   unit column whose choices are not of a known exact size, a `with` list without a dots chart of the same subject
   whose unit choices are km or mi, a private number on it, a confirm list helpers could fill or that is private,
   `ask` (only weekly comparisons ask "Do you know why?"), and — new for every comparison, weekly too — any of the
   four sentences with a cause word ("because", "caused", "due to", "leads to", "results in", "thanks to"). The
   weekly code ignores a monthly rule and the monthly code ignores a weekly one (`bars_compare.parts`,
   `compare_months.parts`), so Food and weight is unchanged.
4. **A month checked complete, inside Vehicle running log**: the list **Fuel months checked complete**
   (`vehicle_running.complete_months`: a vehicle and any day of the month), `suggestions = false`, pressed as **Check
   as complete** and **Take back** (POST with the session token), exactly like 0151's weeks. A month with no fuel
   entries or still going on cannot be checked; one whose fills were added, changed or deleted after its check reads
   "Needs checking again" (0162's rule, read from history).
5. **What a month is** (`core/compare_months.py`), in this order: no fuel entries ("No entries", never zero); still
   going on; a fill waiting on Review; not checked ("Partial — not compared"); changed since checked; a fill with no
   amount; fewer than two odometer readings in the month; the last reading not higher than the first; no fuel put in
   between them ("Not enough to compare yet: …" for the last three); or compared. Fills and readings are placed on the
   household's own day and clock (0110).
6. **The honest measure.** Within one month, the fuel counted is every accepted fill **after** the first reading, up
   to and **including** the last one, and the distance is the last reading minus the first. When the household writes
   the odometer down at each fill, this is the familiar fill-to-fill method. Distance driven between the month's last
   reading and the next month's first is in neither month: nothing is spread, guessed or carried across a gap. The
   card says plainly that fuel put in is not fuel used ("the tank may hold more or less at each reading").
7. **Units converted exactly, into the household's.** Distance in km or mi (Settings, "Odometers usually show"), fuel
   in litres, US gallons or UK gallons (Settings, new "Fuel is usually put in", following the country until chosen:
   US gallons in the United States, litres elsewhere). Every reading and fill is converted with exact definitions
   held in one place (`settings.EXACT_SIZES`: 1 mi = 1.609344 km, 1 US gal = 3.785411784 L, 1 UK gal = 4.54609 L)
   in decimal arithmetic, so a reading in miles and a fill in UK gallons in the same month are converted, not dropped.
   Values are rounded only when shown (one decimal, half up). Metric households see **L per 100 km**; any other
   pairing is distance per one volume unit ("miles per US gallon", "km per UK gallon"). The page says the factors.
8. **Two charts and an equal table.** Once a month is compared, two charts on one month axis (0151's chart pieces,
   with a month's width): fuel put in per month (plain when checked, striped when not, a dashed box with no entries)
   and the distance between each month's first and last reading (a dashed box without two readings). The table on the
   full page (`/compare-months/<table>/<key>?subject=&months=6|12&end=`) has Month, Fills, Fuel put in, Fuel log
   complete?, Odometer readings (both, as written, with dates), Fuel put in between them and the rate, with Earlier,
   Later and Up to today; on a phone each row is a card. Below the minimum the card links to the fuel bars and the
   readings chart on their own.
9. **The words** (declared, with the vehicle's name): "Fuel put in is what you recorded putting into Family car's
   tank. It is not the fuel Family car used: the tank may hold more or less at each reading." / "These records
   happened in the same month. They cannot tell why Family car used more or less fuel." / "The records are shown side
   by side; they do not say why Family car's figures went up or down." / "This is a record of what was written down,
   not driving or servicing advice." Ours: "Not enough to compare yet. Of the last 6 months, 0 have a fuel log
   checked as complete and 0 have two odometer readings. A month is compared only when it has both. Nothing is being
   counted as zero." No score, no "better" or "worse", no average across months, no trend.
10. **Where it shows.** An ordinary card of 0149's arranged read view on each vehicle's page, key
    `compare:vehicle_running__fuel:distance`, two columns wide once a month is compared. Switched off, no card and no
    page (404); the records are kept.
11. **Privacy and helpers.** Neither list is private and the check refuses a private one, so nothing needs Show;
    notes are never read. Nothing derived is stored or sent. Helpers cannot check a month (`suggestions = false`) and
    have no page or API for it; the pages need the household's session.
12. **Bars say a unit's own label.** A bars unit choice with its own short label (L, US gal, UK gal) is said in that
    label instead of its key (`unit_words` on the bars rule); "gal" joins the short units that read the same for any
    amount. Units whose label is just the key (g, kg, pouch) read as before.
13. **Example and checks.** The Smiths' Family car has 14 readings and 14 invented fills ten days apart (the two
    earlier readings unchanged), and three months checked complete, so the card compares about three months. The
    browser check opens the card at 320px, then takes a month back and checks it again on the full page.

## Why we chose it
- It is the next pair with a real, shipped half (odometer readings) and a measure households already use, and it can
  be made honest with the rules 0151 set: a person says a period is complete, gaps stay gaps, nothing says why.
- Counting only the fuel between two readings in the same month avoids guessing distance across months; a household
  that writes the odometer down at each fill gets the usual figure.
- Exact conversion lets a household with a car in miles and a pump in litres see one figure in its own units, and the
  factors are definitions, not estimates.
- Reusing the declaration and the chart pieces keeps one way to declare a comparison and one look.

## What else we considered
- **Spreading distance across month boundaries** (the share of the drive from 28 Oct to 3 Nov that fell in each month).
  It guesses when the driving happened; refused.
- **A month's total fuel against a month's total distance.** The fuel put in on 1 November mostly replaces fuel used
  in October; it would be wrong both months.
- **Fuel from Money's fuel category.** Money is a private list kept on this computer, and money is not litres.
- **A third chart of the rate.** It would look like a trend line; the rate is in the words and the table only.
- **Utilities usage against the season, or garden watering against jobs done.** No shipped list records usage or
  watering; left for when one does.
- **Never converting, as 0111 and 0165 do.** The brief asked for the household's units converted exactly; the
  readings and fills themselves still keep the unit they were saved in.

## What this costs us (the downsides)
- The household writes fuel down and checks each month; with one reading a month nothing is ever compared.
- Distance between a month's last reading and the next month's first is never counted; a household reading the
  odometer rarely sees a smaller distance than it drove (the figure is still fuel for that distance).
- Unless the tank is filled to full at each reading, a month's figure can be higher or lower than what was used; the
  card says so but cannot know.
- One more household setting, two more lists and one more declaration shape (`by`, `running`) to keep checked.
- A check names "the month that includes" a day; the "checked on" date is the computer's date that day.
- A vehicle's page reads a few more statements (the fuel bars and the Fuel and distance card, a fixed number, not
  one per record): the speed test's ceiling for it goes from 50 to 70. The decisions index limit goes from 200 to
  300 lines, since it is a catalogue that grows by one row per decision.
- The cause-word check now applies to Food and weight's sentences too; a future sentence must avoid those words.

## How hard it is to undo
Easy. Remove `[tables.fuel.compare]`, `[tables.complete_months]` (and `[tables.fuel]` if wanted) from Vehicle running
log's `tables.toml` and `labels.toml` (the tables can stay; a later migration may drop them), `core/compare_months.py`,
`web/compare_month_pages.py`, `_compare_month.html` and `compare_month.html`, the card line in `pages.py` and
`form.html`, the blueprint in `app.py`, the `by`/`running` branch and `CAUSE_WORDS` in `modules.py`, the `fuel_unit`
setting, `EXACT_SIZES`, `unit_words`, the browser step and the Smith rows.

## We should revisit this if
- A household reads the figure as a verdict on the car or its driving, despite the words.
- Households never check months, or rarely have two readings in one month (a fill-to-fill view across months may then
  be wanted, with its own decision).
- A usage or watering list ships, making a utilities or garden pair possible.

## Open questions for User 1
1. Is **litres per 100 km** right for you, or would you rather see **km per litre**? (US households see miles per
   US gallon.)
2. Should a fill be able to carry its own odometer reading on the same form, instead of adding a reading separately?
3. Is counting only the fuel between two readings **in the same month** right, or would you rather see each stretch
   from one reading to the next, whatever the month?
4. Should Fuel and distance also show what the fuel cost (from Money, after Show), or keep money out of it?
5. Would you want a garden watering list, or meter readings for Utilities, so those can be compared next?
